import pytest

from services.recommendation_service import RecommendationService


def test_random_games():
    s = RecommendationService()
    p = s.generate_random("威力彩")
    assert len(p["main_numbers"]) == 6 and 1 <= p["special_number"] <= 8
    l = s.generate_random("大樂透")
    assert len(l["main_numbers"]) == 6 and 1 <= l["special_number"] <= 49
    d = s.generate_random("今彩539")
    assert len(d["main_numbers"]) == 5
    assert len(set(d["main_numbers"])) == 5
    assert all(1 <= x <= 39 for x in d["main_numbers"])


def test_manual_completion_and_errors():
    s = RecommendationService()
    r = s.complete_user_numbers("威力彩", [3, 8], "mixed")
    assert len(r["final_numbers"]) == 6
    assert 3 in r["final_numbers"] and 8 in r["final_numbers"]
    with pytest.raises(ValueError):
        s.complete_user_numbers("威力彩", [99], "mixed")
    with pytest.raises(ValueError):
        s.complete_user_numbers("大樂透", [1, 1], "mixed")
    with pytest.raises(ValueError):
        s.complete_user_numbers("大樂透", [1, 2, 3, 4, 5, 6], "mixed")


def test_history_fallback_or_history():
    r = RecommendationService().generate_by_history("今彩539", "hot")
    assert len(r["main_numbers"]) == 5
    assert all(1 <= x <= 39 for x in r["main_numbers"])


def test_legacy_alias_still_generates_daily539_rules():
    r = RecommendationService().generate_random("五星彩")
    assert len(r["main_numbers"]) == 5
    assert len(set(r["main_numbers"])) == 5
    assert all(1 <= x <= 39 for x in r["main_numbers"])
    assert "今彩539" in r["rule_summary"]
    r2 = RecommendationService().generate_by_history("威力彩", "mixed")
    assert len(r2["main_numbers"]) == 6
