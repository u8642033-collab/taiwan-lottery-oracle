from math import comb

from .lottery_config import get_spec


def jackpot_threshold(game: str):
    spec = get_spec(game)
    return {
        "game": game,
        "ticket_cost": spec.cost,
        "jackpot_odds": spec.jackpot_odds,
        "rough_break_even_jackpot": spec.cost * spec.jackpot_odds,
        "note": "MVP 保留 EV 架構；完整 anti-split 與人氣模型可由 produce_number_2.py 後續遷入。",
    }


def combination_count(game: str):
    spec = get_spec(game)
    if spec.digit_game:
        return 10 ** spec.digit_count
    total = comb(spec.main_max - spec.main_min + 1, spec.main_count)
    if spec.has_special:
        total *= spec.special_max - spec.special_min + 1
    return total

