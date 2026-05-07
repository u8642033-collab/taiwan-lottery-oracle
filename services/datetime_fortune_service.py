from __future__ import annotations

import hashlib
import random
from datetime import datetime
from typing import Any, Dict
from zoneinfo import ZoneInfo

from .ai_daily_fortune_service import AIDailyFortuneService, ai_fortune_enabled
from .lottery_config import get_spec, normalize_game

SHICHEN = [
    ("子", 23, 0), ("丑", 1, 2), ("寅", 3, 4), ("卯", 5, 6),
    ("辰", 7, 8), ("巳", 9, 10), ("午", 11, 12), ("未", 13, 14),
    ("申", 15, 16), ("酉", 17, 18), ("戌", 19, 20), ("亥", 21, 22),
]
WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

_FALLBACK_SUMMARY = "今日提醒：宜輕鬆參與，不宜執著加碼。"
_FALLBACK_EXPLANATION = (
    "今天的時間節奏偏向變動，適合小額娛樂，不適合情緒化追號；"
    "此組號碼由日期與當下時間 seed 產生，僅供娛樂參考。"
)
_FALLBACK_TIMING = "可考慮小額單注參與，設好預算後即停；不適合加碼或追號。"


def get_shichen(dt: datetime):
    h = dt.hour
    if h in (23, 0):
        return "子", 1
    index = ((h + 1) // 2) + 1
    names = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
    return names[index - 1], index


def _numbers_for_game(game: str, rng: random.Random):
    spec = get_spec(game)
    if spec.digit_game:
        return {"main_numbers": [rng.randint(0, 9) for _ in range(spec.digit_count)]}
    result = {"main_numbers": sorted(rng.sample(range(spec.main_min, spec.main_max + 1), spec.main_count))}
    if spec.has_special:
        result["special_number"] = rng.randint(spec.special_min, spec.special_max)
        result["special_name"] = spec.special_name
    return result


def generate_datetime_fortune_numbers(
    game: str,
    now: datetime | None = None,
    timezone: str = "Asia/Taipei",
    ai_service: Any | None = None,
) -> Dict:
    game = normalize_game(game)
    tz = ZoneInfo(timezone)
    now = now.astimezone(tz) if now and now.tzinfo else (now.replace(tzinfo=tz) if now else datetime.now(tz))

    shichen, shichen_index = get_shichen(now)
    date_seed = now.strftime("%Y%m%d")
    time_seed = now.strftime("%H%M")
    weekday_seed = now.weekday() + 1
    raw_seed = f"{game}|{date_seed}|{time_seed}|{weekday_seed}|{shichen_index}"
    digest = hashlib.sha256(raw_seed.encode("utf-8")).hexdigest()
    seed_int = int(digest[:16], 16)
    rng = random.Random(seed_int)

    date_energy = sum(int(c) for c in date_seed) % 9 or 9
    time_energy = sum(int(c) for c in time_seed) % 9 or 9
    combined = (date_energy + time_energy + shichen_index) % 9 or 9

    base = {
        "today_date": now.strftime("%Y-%m-%d"),
        "current_time": now.strftime("%H:%M"),
        "weekday": WEEKDAYS[now.weekday()],
        "shichen": shichen,
        "shichen_index": shichen_index,
        "date_energy_number": date_energy,
        "time_energy_number": time_energy,
        "combined_energy_number": combined,
        "recommendation_numbers": _numbers_for_game(game, rng),
        "summary_text": _FALLBACK_SUMMARY,
        "explanation": _FALLBACK_EXPLANATION,
        "timing_advice": _FALLBACK_TIMING,
        "ai_meta": {
            "used_ai": False,
            "mode": "rule_fallback",
            "model": None,
            "fallback_reason": "AI fortune disabled or API key not set.",
        },
    }

    enabled = ai_fortune_enabled() if ai_service is None else True
    if not enabled:
        return base

    svc = ai_service or AIDailyFortuneService()
    context = {
        "today_date": base["today_date"],
        "weekday": base["weekday"],
        "shichen": shichen,
        "date_energy_number": date_energy,
        "time_energy_number": time_energy,
        "combined_energy_number": combined,
        "game": game,
    }
    try:
        ai_fields = svc.interpret(context)
        base.update(ai_fields)
        base["ai_meta"] = {
            "used_ai": True,
            "mode": "ai_fortune_interpretation",
            "model": svc.model,
            "fallback_reason": "",
        }
    except Exception as exc:
        base["ai_meta"] = {
            "used_ai": False,
            "mode": "rule_fallback",
            "model": getattr(svc, "model", None),
            "fallback_reason": str(exc),
        }

    return base
