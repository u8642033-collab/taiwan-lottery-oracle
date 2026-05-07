from datetime import datetime

from services.datetime_fortune_service import generate_datetime_fortune_numbers, get_shichen


def test_datetime_seed_reproducible():
    now = datetime(2026, 5, 7, 10, 30)
    a = generate_datetime_fortune_numbers("威力彩", now)
    b = generate_datetime_fortune_numbers("威力彩", now)
    assert a["recommendation_numbers"] == b["recommendation_numbers"]
    assert a["shichen"] == "巳"


def test_datetime_games_legal():
    now = datetime(2026, 5, 7, 23, 30)
    assert get_shichen(now) == ("子", 1)
    assert len(generate_datetime_fortune_numbers("大樂透", now)["recommendation_numbers"]["main_numbers"]) == 6
    nums = generate_datetime_fortune_numbers("今彩539", now)["recommendation_numbers"]["main_numbers"]
    assert len(nums) == 5 and len(set(nums)) == 5 and all(1 <= x <= 39 for x in nums)


class FakeAIDailyFortuneService:
    model = "fake-fortune-model"

    def interpret(self, context):
        return {
            "summary_text": f"AI 今日時運：{context['shichen']}時宜靜不宜動。",
            "explanation": f"今日 {context['weekday']} {context['shichen']} 時，綜合能量 {context['combined_energy_number']}，建議小額參與。",
            "timing_advice": "可單注試手，設好預算後即停；不適合加碼追號。",
        }


def test_datetime_fortune_uses_ai_service():
    now = datetime(2026, 5, 7, 10, 30)
    result = generate_datetime_fortune_numbers("威力彩", now, ai_service=FakeAIDailyFortuneService())
    assert result["ai_meta"]["used_ai"] is True
    assert result["ai_meta"]["model"] == "fake-fortune-model"
    assert result["summary_text"].startswith("AI 今日時運")
    assert "timing_advice" in result
    assert result["recommendation_numbers"]


def test_datetime_fortune_fallback_on_ai_error():
    class BrokenAIService:
        model = "broken"

        def interpret(self, context):
            raise RuntimeError("network error")

    now = datetime(2026, 5, 7, 14, 0)
    result = generate_datetime_fortune_numbers("威力彩", now, ai_service=BrokenAIService())
    assert result["ai_meta"]["used_ai"] is False
    assert "network error" in result["ai_meta"]["fallback_reason"]
    assert result["summary_text"]
    assert result["recommendation_numbers"]
