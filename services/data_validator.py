from __future__ import annotations

from typing import Dict, List
from datetime import date

import pandas as pd

from .lottery_config import get_spec
from .lottery_config import normalize_game


def _num(v):
    try:
        if pd.isna(v):
            return None
        return int(v)
    except Exception:
        return None


def validate_dataframe(game: str, df: pd.DataFrame) -> Dict:
    game = normalize_game(game)
    spec = get_spec(game)
    warnings: List[str] = []
    if df is None or df.empty:
        return {
            "game": game,
            "row_count": 0,
            "min_date": None,
            "max_date": None,
            "latest_draw_date": None,
            "duplicate_period_count": 0,
            "null_count": 0,
            "number_out_of_range_count": 0,
            "status": "warning",
            "warnings": ["無可用歷史資料，將使用隨機 fallback。"],
        }

    out_of_range = 0
    if spec.digit_game:
        cols = [f"d{i}" for i in range(1, spec.digit_count + 1)]
    else:
        cols = [f"n{i}" for i in range(1, spec.main_count + 1)]
        if spec.has_special:
            cols.append("special")
    present = [c for c in cols if c in df.columns]
    null_count = int(df[present].isna().sum().sum()) if present else 0
    for c in present:
        low, high = (spec.special_min, spec.special_max) if c == "special" else (spec.main_min, spec.main_max)
        for v in df[c].tolist():
            n = _num(v)
            if n is not None and not (low <= n <= high):
                out_of_range += 1

    dup = int(df.duplicated("period").sum()) if "period" in df.columns else 0
    dates = pd.to_datetime(df["draw_date"], errors="coerce") if "draw_date" in df.columns else pd.Series(dtype="datetime64[ns]")
    min_date = dates.min()
    max_date = dates.max()
    if dup:
        warnings.append(f"偵測到 {dup} 筆重複期別。")
    if null_count:
        warnings.append(f"偵測到 {null_count} 個空值。")
    if out_of_range:
        warnings.append(f"偵測到 {out_of_range} 個超出彩種範圍的號碼。")
    if not pd.isna(max_date) and (date.today() - max_date.date()).days > 10:
        warnings.append(f"資料最新日期為 {max_date.date()}，可能不是最新開獎資料。")
    status = "pass" if not warnings else "warning"
    if out_of_range > 0:
        status = "failed"
    return {
        "game": game,
        "row_count": int(len(df)),
        "min_date": None if pd.isna(min_date) else str(min_date.date()),
        "max_date": None if pd.isna(max_date) else str(max_date.date()),
        "latest_draw_date": None if pd.isna(max_date) else str(max_date.date()),
        "duplicate_period_count": dup,
        "null_count": null_count,
        "number_out_of_range_count": out_of_range,
        "status": status,
        "warnings": warnings,
    }
