from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class LotterySpec:
    key: str
    display_name: str
    main_min: int
    main_max: int
    main_count: int
    cost: int
    jackpot_odds: int
    has_special: bool = False
    special_name: str = ""
    special_min: int = 0
    special_max: int = 0
    digit_game: bool = False
    digit_count: int = 0
    allow_repeat: bool = False
    crawler_method: str | None = None
    data_note: str = ""


GAME_ALIASES = {
    "五星彩": "今彩539",
    "五星彩（今彩539）": "今彩539",
    "今彩539": "今彩539",
}


LOTTERY_SPECS: Dict[str, LotterySpec] = {
    "威力彩": LotterySpec(
        key="power_lotto",
        display_name="威力彩",
        main_min=1,
        main_max=38,
        main_count=6,
        has_special=True,
        special_name="第二區",
        special_min=1,
        special_max=8,
        cost=100,
        jackpot_odds=22_085_448,
        crawler_method="super_lotto",
    ),
    "大樂透": LotterySpec(
        key="lotto649",
        display_name="大樂透",
        main_min=1,
        main_max=49,
        main_count=6,
        has_special=True,
        special_name="特別號",
        special_min=1,
        special_max=49,
        cost=50,
        jackpot_odds=13_983_816,
        crawler_method="lotto649",
    ),
    "今彩539": LotterySpec(
        key="daily539",
        display_name="今彩539",
        main_min=1,
        main_max=39,
        main_count=5,
        digit_game=False,
        digit_count=0,
        allow_repeat=False,
        has_special=False,
        cost=50,
        jackpot_odds=575_757,
        crawler_method="daily_cash",
        data_note="今彩539 規則：1-39 選 5，不可重複。",
    ),
    "四星彩": LotterySpec(
        key="lotto4d",
        display_name="四星彩",
        main_min=0,
        main_max=9,
        main_count=4,
        digit_game=True,
        digit_count=4,
        allow_repeat=True,
        has_special=False,
        cost=50,
        jackpot_odds=10_000,
        crawler_method="lotto4d",
        data_note="四星彩為獨立星彩資料，不作為今彩539資料來源。",
    ),
}


def normalize_game(game: str) -> str:
    game = str(game or "").strip()
    return GAME_ALIASES.get(game, game)


def get_spec(game: str) -> LotterySpec:
    game = normalize_game(game)
    if game not in LOTTERY_SPECS:
        raise ValueError(f"不支援的彩種：{game}")
    return LOTTERY_SPECS[game]


def valid_range(game: str) -> Tuple[int, int]:
    spec = get_spec(game)
    return spec.main_min, spec.main_max
