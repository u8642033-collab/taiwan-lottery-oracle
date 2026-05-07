from __future__ import annotations

import json
import re
import shutil
import time
import zipfile
from io import BytesIO
import warnings
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pandas as pd
from pandas.errors import ParserWarning
import requests
import urllib3

from .data_validator import validate_dataframe
from .lottery_config import LOTTERY_SPECS, get_spec, normalize_game

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "data" / "logs" / "fetch_log.jsonl"
LATEST_XLSX = ROOT / "data" / "latest" / "lottery_latest.xlsx"
LATEST_JSON = ROOT / "data" / "latest" / "lottery_latest.json"
STATUS_JSON = ROOT / "status" / "latest_data_status.json"
VALIDATION_JSON = ROOT / "status" / "latest_validation_report.json"
SEED_EXCEL = ROOT.parent / "tw_lottery_20110209_20260209.xlsx"
OFFICIAL_DOWNLOAD_API = "https://api.taiwanlottery.com/TLCAPIWeB/Lottery/ResultDownload"
OFFICIAL_CSV_NAMES = {
    "威力彩": "威力彩_{year}.csv",
    "大樂透": "大樂透_{year}.csv",
    "今彩539": "今彩539_{year}.csv",
}


def iter_months(start_dt: date, end_dt: date) -> Iterable[Tuple[int, int]]:
    y, m = start_dt.year, start_dt.month
    while (y, m) <= (end_dt.year, end_dt.month):
        yield y, m
        m += 1
        if m == 13:
            y += 1
            m = 1


def parse_date_maybe(x: Any) -> Optional[date]:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    s = str(x).strip()
    for fmt in ("%Y/%m/%d", "%Y-%m-%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    m = re.search(r"民國\s*(\d{2,3})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", s)
    if m:
        yy, mm, dd = map(int, m.groups())
        return date(yy + 1911, mm, dd)
    return None


def pick_key(d: Dict[str, Any], names: List[str]):
    for name in names:
        for k in d.keys():
            if name.lower() in str(k).lower():
                return k
    return None


def to_records(result: Any) -> List[Dict[str, Any]]:
    if isinstance(result, list):
        return [r for r in result if isinstance(r, dict)]
    if isinstance(result, dict):
        for key in ("data", "result", "results", "items"):
            if isinstance(result.get(key), list):
                return [r for r in result[key] if isinstance(r, dict)]
        return [result]
    return []


def nums_from_val(v: Any) -> List[str]:
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        out = []
        for item in v:
            out += nums_from_val(item)
        return out
    return re.findall(r"\d+", str(v))


def normalize(records: List[Dict[str, Any]], game: str) -> pd.DataFrame:
    game = normalize_game(game)
    spec = get_spec(game)
    rows = []
    for r in records:
        date_key = pick_key(r, ["開獎日期", "日期", "draw_date", "date"])
        period_key = pick_key(r, ["期別", "期號", "期次", "draw_term", "period", "issue"])
        primary_key = pick_key(r, ["獎號", "中獎號碼", "號碼", "大小順序", "第一區"])
        special_key = pick_key(r, ["特別", "第二區", "special"])
        nums = nums_from_val(r.get(primary_key)) if primary_key else []
        row = {"game": game, "draw_date": parse_date_maybe(r.get(date_key)) if date_key else None, "period": r.get(period_key) if period_key else None}
        if spec.digit_game:
            for i in range(spec.digit_count):
                row[f"d{i+1}"] = int(nums[i]) if i < len(nums) else None
        else:
            for i in range(spec.main_count):
                row[f"n{i+1}"] = int(nums[i]) if i < len(nums) else None
            sp = nums_from_val(r.get(special_key)) if special_key else []
            row["special"] = int(sp[0]) if sp else None
        rows.append(row)
    df = pd.DataFrame(rows)
    if not df.empty and "draw_date" in df.columns:
        df = df.sort_values(["draw_date", "period"], ascending=[False, False], na_position="last")
    if not df.empty and "period" in df.columns:
        df = df.drop_duplicates("period")
    return df


def normalize_official_csv(df: pd.DataFrame, game: str) -> pd.DataFrame:
    game = normalize_game(game)
    spec = get_spec(game)
    rows = []
    for _, r in df.iterrows():
        row = {
            "game": game,
            "draw_date": parse_date_maybe(r.get("開獎日期")),
            "period": r.get("期別"),
        }
        for i in range(spec.main_count):
            row[f"n{i+1}"] = int(r.get(f"獎號{i+1}")) if pd.notna(r.get(f"獎號{i+1}")) else None
        if spec.has_special:
            special_col = "第二區" if game == "威力彩" else "特別號"
            row["special"] = int(r.get(special_col)) if pd.notna(r.get(special_col)) else None
        rows.append(row)
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["draw_date", "period"], ascending=[False, False], na_position="last")
        out = out.drop_duplicates("period")
    return out


def _log(game: str, year: int, month: int, status: str, rows: int = 0, error: str = ""):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.open("a", encoding="utf-8").write(json.dumps({
        "game": game, "year": year, "month": month, "status": status, "rows": rows, "error": error,
        "fetched_at": datetime.now().isoformat(timespec="seconds")
    }, ensure_ascii=False) + "\n")


class DataUpdater:
    def fetch(self, games: List[str], start: date, end: date) -> Dict:
        games = [normalize_game(g) for g in games]
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        official = self.fetch_from_official_download(games, start, end)
        if official:
            return self._write(official, "updated", message="使用台灣彩券官方年度下載資料更新完成。")
        return self.fetch_from_monthly_api(games, start, end)

    def fetch_from_official_download(self, games: List[str], start: date, end: date) -> Dict[str, pd.DataFrame]:
        games = [normalize_game(g) for g in games]
        frames: Dict[str, List[pd.DataFrame]] = {g: [] for g in games if g in OFFICIAL_CSV_NAMES}
        for year in range(start.year, end.year + 1):
            try:
                meta = requests.get(OFFICIAL_DOWNLOAD_API, params={"year": year}, timeout=30, verify=False).json()
                path = meta.get("content", {}).get("path")
                if not path:
                    for g in frames:
                        _log(g, year, 0, "failed", 0, "official download path missing")
                    continue
                raw = requests.get(path, timeout=60, verify=False).content
                raw_path = ROOT / "data" / "raw" / f"official_lottery_{year}.zip"
                raw_path.write_bytes(raw)
                zf = zipfile.ZipFile(BytesIO(raw))
                names = set(zf.namelist())
                for game in frames:
                    csv_name = OFFICIAL_CSV_NAMES[game].format(year=year)
                    zip_member = next((name for name in names if name.endswith(csv_name)), None)
                    if not zip_member:
                        _log(game, year, 0, "skipped", 0, f"{csv_name} not in official zip")
                        continue
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", ParserWarning)
                        df = pd.read_csv(BytesIO(zf.read(zip_member)), encoding="utf-8-sig", index_col=False)
                    norm = normalize_official_csv(df, game)
                    if not norm.empty:
                        norm = norm[(norm["draw_date"].isna()) | ((norm["draw_date"] >= start) & (norm["draw_date"] <= end))]
                    frames[game].append(norm)
                    _log(game, year, 0, "succeeded", len(norm), "official yearly download")
            except Exception as e:
                for g in frames:
                    _log(g, year, 0, "failed", 0, f"official yearly download failed: {e}")
        merged: Dict[str, pd.DataFrame] = {}
        for game, parts in frames.items():
            parts = [p for p in parts if p is not None and not p.empty]
            if parts:
                df = pd.concat(parts, ignore_index=True).sort_values(["draw_date", "period"], ascending=[False, False], na_position="last")
                merged[game] = df.drop_duplicates("period")
        return merged

    def fetch_from_monthly_api(self, games: List[str], start: date, end: date) -> Dict:
        games = [normalize_game(g) for g in games]
        frames: Dict[str, pd.DataFrame] = {}
        any_success = False
        try:
            from TaiwanLottery import TaiwanLotteryCrawler
            crawler = TaiwanLotteryCrawler()
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            crawler.get_lottery_result = lambda url: requests.get(url, timeout=20, verify=False).json()
        except Exception as e:
            for g in games:
                _log(g, start.year, start.month, "failed", 0, f"TaiwanLottery unavailable: {e}")
            return self._fallback("TaiwanLottery 套件不可用，使用上次成功資料或種子 Excel。", games)
        for game in games:
            spec = get_spec(game)
            fetch_game = game
            method = getattr(crawler, spec.crawler_method or "", None)
            if not method:
                _log(game, end.year, end.month, "failed", 0, "crawler method not found")
                continue
            records = []
            for y, m in iter_months(start, end):
                try:
                    recs = to_records(method([str(y), f"{m:02d}"]))
                    records.extend(recs)
                    _log(game, y, m, "succeeded", len(recs), "")
                    any_success = True
                except Exception as e:
                    _log(game, y, m, "failed", 0, str(e))
                time.sleep(0.05)
            df = normalize(records, fetch_game)
            if not df.empty:
                frames[fetch_game] = df
        if not any_success or not frames:
            return self._fallback("資料更新失敗，使用上次成功資料。", games)
        return self._write(frames, "updated", message="官方年度下載不可用，改用台彩月資料 API 更新完成。")

    def _fallback(self, message: str, games: List[str]) -> Dict:
        games = [normalize_game(g) for g in games]
        frames = {}
        source = None
        if LATEST_XLSX.exists():
            source = LATEST_XLSX
        elif SEED_EXCEL.exists():
            source = SEED_EXCEL
        if source:
            for g in games:
                for sheet in ([g, "五星彩"] if g == "今彩539" else [g]):
                    try:
                        frames[g] = pd.read_excel(source, sheet_name=sheet)
                        if "game" in frames[g].columns:
                            frames[g]["game"] = g
                        break
                    except Exception:
                        pass
        return self._write(frames, "warning", message=message, overwrite_excel=False)

    def _write(self, frames: Dict[str, pd.DataFrame], overall: str, message: str = "", overwrite_excel: bool = True) -> Dict:
        LATEST_XLSX.parent.mkdir(parents=True, exist_ok=True)
        source = LATEST_XLSX if LATEST_XLSX.exists() else SEED_EXCEL
        if overwrite_excel and frames and source.exists():
            for game in ("威力彩", "大樂透", "今彩539"):
                if game not in frames:
                    for sheet in ([game, "五星彩"] if game == "今彩539" else [game]):
                        try:
                            frames[game] = pd.read_excel(source, sheet_name=sheet)
                            if "game" in frames[game].columns:
                                frames[game]["game"] = game
                            break
                        except Exception:
                            pass
        reports = {g: validate_dataframe(g, df) for g, df in frames.items()}
        if "今彩539" not in reports:
            reports["今彩539"] = validate_dataframe("今彩539", pd.DataFrame())
        if overwrite_excel and frames:
            tmp = LATEST_XLSX.with_suffix(".tmp.xlsx")
            with pd.ExcelWriter(tmp, engine="openpyxl") as writer:
                for g, df in frames.items():
                    df.to_excel(writer, sheet_name=g, index=False)
            tmp.replace(LATEST_XLSX)
        elif not LATEST_XLSX.exists() and SEED_EXCEL.exists():
            shutil.copy2(SEED_EXCEL, LATEST_XLSX)
        json_data = {g: df.head(500).to_dict("records") for g, df in frames.items()}
        LATEST_JSON.write_text(json.dumps(json_data, ensure_ascii=False, default=str, indent=2), encoding="utf-8")
        status = {"overall_status": overall, "message": message, "updated_at": datetime.now().isoformat(timespec="seconds"), "games": reports}
        STATUS_JSON.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        VALIDATION_JSON.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
        return status
