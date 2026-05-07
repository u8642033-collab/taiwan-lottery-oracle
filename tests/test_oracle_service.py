import pytest

from services.ai_oracle_service import AIOracleService
from services.oracle_service import OracleService


def test_oracle_3_and_6_numbers():
    s = OracleService(ai_enabled=False)
    for nums in ([7, 18, 29], [1, 2, 3, 4, 5, 6]):
        r = s.cast("這次適合嗎", nums)
        assert r["base_hexagram"]
        assert r["changed_hexagram"]
        assert 1 <= r["moving_line"] <= 6
        assert r["judgment"] in {"成", "不成", "條件成立才成", "不建議"}
        assert r["action_advice"]
        assert r["ai_meta"]["used_ai"] is False


def test_oracle_invalid_count():
    with pytest.raises(ValueError):
        OracleService(ai_enabled=False).cast("x", [1, 2])


class FakeAIOracleService:
    model = "fake-model"

    def interpret(self, rule_result):
        return {
            "slogan": "AI 已接手解讀，但仍要節制",
            "judgment": "條件成立才成",
            "plain_explanation": f"AI 根據 {rule_result['base_hexagram']} 與 {rule_result['changed_hexagram']} 產生白話解釋。",
            "action_advice": "只可小額參與，避免追號與情緒下注。",
            "risk_notice": "僅供娛樂與研究參考，不保證中獎。",
            "lottery_timing": "本期可考慮單注小額試手，不宜加碼，下期視情況再評估。",
        }


def test_oracle_can_use_ai_interpretation_without_network():
    r = OracleService(ai_enabled=True, ai_service=FakeAIOracleService()).cast("今天適合買嗎", [7, 18, 29])
    assert r["slogan"] == "AI 已接手解讀，但仍要節制"
    assert r["plain_explanation"].startswith("AI 根據")
    assert r["ai_meta"]["used_ai"] is True
    assert r["ai_meta"]["model"] == "fake-model"


def test_ai_oracle_defaults_to_gemini(monkeypatch):
    monkeypatch.delenv("AI_ORACLE_PROVIDER", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    service = AIOracleService()
    assert service.provider == "gemini"
    assert service.model == "gemini-3.1-flash-lite"
