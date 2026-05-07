from services.lottery_config import get_spec, normalize_game


def test_specs():
    assert get_spec("威力彩").main_max == 38
    assert get_spec("威力彩").special_max == 8
    assert get_spec("大樂透").main_max == 49
    assert get_spec("今彩539").main_min == 1
    assert get_spec("今彩539").main_max == 39
    assert get_spec("今彩539").main_count == 5
    assert get_spec("今彩539").allow_repeat is False


def test_legacy_alias_normalizes_to_daily539():
    assert normalize_game("五星彩") == "今彩539"
    assert get_spec("五星彩").display_name == "今彩539"
