from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import pandas as pd

from .lottery_config import normalize_game


ROOT = Path(__file__).resolve().parents[1]
LATEST_DIR = ROOT / "data" / "latest"
STATUS_DIR = ROOT / "status"
SEED_EXCEL = ROOT / "data" / "seed_lottery.xlsx"


def latest_excel_path() -> Path:
    p = LATEST_DIR / "lottery_latest.xlsx"
    return p if p.exists() else SEED_EXCEL


def load_game_dataframe(game: str) -> pd.DataFrame:
    game = normalize_game(game)
    path = latest_excel_path()
    if not path.exists():
        return pd.DataFrame()
    sheet_candidates = [game]
    if game == "今彩539":
        sheet_candidates.append("五星彩")
    for sheet in sheet_candidates:
        try:
            df = pd.read_excel(path, sheet_name=sheet)
            break
        except Exception:
            df = pd.DataFrame()
    if df.empty:
        return pd.DataFrame()
    df.columns = [str(c).strip() for c in df.columns]
    if "game" in df.columns:
        df["game"] = game
    return df


def load_status() -> Dict:
    p = STATUS_DIR / "latest_data_status.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "overall_status": "warning",
        "message": "尚未成功更新資料，使用內建或既有資料 fallback。",
        "games": {},
    }
