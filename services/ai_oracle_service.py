from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except Exception:
    pass


AI_ORACLE_FIELDS = {
    "slogan",
    "judgment",
    "plain_explanation",
    "action_advice",
    "risk_notice",
    "lottery_timing",
}

ALLOWED_JUDGMENTS = {"成", "不成", "條件成立才成", "不建議"}
DISABLED_VALUES = {"0", "false", "no", "off"}


def ai_oracle_provider() -> str:
    return os.getenv("AI_ORACLE_PROVIDER", "gemini").strip().lower()


def ai_oracle_enabled() -> bool:
    if os.getenv("AI_ORACLE_ENABLED", "1").strip().lower() in DISABLED_VALUES:
        return False
    provider = ai_oracle_provider()
    if provider == "openai":
        return bool(os.getenv("OPENAI_API_KEY"))
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def _system_prompt() -> str:
    return (
        "你是一位理性、克制的易經占卜解讀助手。"
        "你會根據已計算好的本卦、變卦、動爻、問題與背景產生白話報告。"
        "彩票屬高度隨機事件，你不得聲稱能提高中獎率、預測中獎或保證中獎。"
        "若卦象或問題顯示風險偏高，要直接說不建議或條件成立才成。"
        "回答必須是繁體中文，語氣清醒、有判斷力，不討好。"
    )


def _user_prompt(rule_result: Dict[str, Any]) -> str:
    return json.dumps(
        {
            "task": "請依照本機已算出的卦象，產生固定 JSON 欄位的易經解讀。",
            "question": rule_result.get("question", ""),
            "background": rule_result.get("background", ""),
            "visual_style": rule_result.get("visual_style", ""),
            "base_hexagram": rule_result.get("base_hexagram"),
            "changed_hexagram": rule_result.get("changed_hexagram"),
            "moving_line": rule_result.get("moving_line"),
            "casting_method": rule_result.get("casting_method"),
            "rule_judgment_hint": rule_result.get("judgment"),
            "required_fields": sorted(AI_ORACLE_FIELDS),
            "judgment_options": sorted(ALLOWED_JUDGMENTS),
            "constraints": [
                "不得聲稱保證中獎",
                "不得聲稱提高中獎率",
                "必須提醒小額、節制、不可追號",
                "plain_explanation 需說明卦象狀態、成或不成的原因、關鍵卡點",
                "action_advice 需具體說明可做什麼、避免什麼",
                "lottery_timing 需根據本卦判定，給出今日或本期彩券購買時機的具體建議（例如：是否適合本期出手、建議等待下期、或以何種心態與金額參與），20-60 字",
                "只輸出 JSON，不要 markdown code fence",
            ],
        },
        ensure_ascii=False,
    )


def _json_schema() -> Dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "slogan": {"type": "string"},
            "judgment": {"type": "string", "enum": sorted(ALLOWED_JUDGMENTS)},
            "plain_explanation": {"type": "string"},
            "action_advice": {"type": "string"},
            "risk_notice": {"type": "string"},
            "lottery_timing": {"type": "string"},
        },
        "required": sorted(AI_ORACLE_FIELDS),
    }


def _gemini_json_schema() -> Dict[str, Any]:
    schema = _json_schema().copy()
    schema.pop("additionalProperties", None)
    return schema


def _parse_json_text(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json").strip()
    return json.loads(text)


def _validate_ai_payload(payload: Dict[str, Any]) -> Dict[str, str]:
    cleaned: Dict[str, str] = {}
    for field in AI_ORACLE_FIELDS:
        value = str(payload.get(field, "")).strip()
        if not value:
            raise ValueError(f"AI oracle response missing field: {field}")
        cleaned[field] = value
    if cleaned["judgment"] not in ALLOWED_JUDGMENTS:
        cleaned["judgment"] = "條件成立才成"
    return cleaned


class AIOracleService:
    """Generate the narrative part of an oracle report with Gemini by default."""

    def __init__(self, model: str | None = None, provider: str | None = None):
        self.provider = (provider or ai_oracle_provider()).lower()
        if self.provider == "openai":
            self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        else:
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    def interpret(self, rule_result: Dict[str, Any]) -> Dict[str, str]:
        if self.provider == "openai":
            return self._interpret_openai(rule_result)
        return self._interpret_gemini(rule_result)

    def _interpret_gemini(self, rule_result: Dict[str, Any]) -> Dict[str, str]:
        try:
            from google import genai
            from google.genai import types
        except Exception as exc:
            raise RuntimeError("google-genai package is not installed") from exc

        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")

        client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            system_instruction=_system_prompt(),
            response_mime_type="application/json",
            response_schema=_gemini_json_schema(),
            temperature=0.45,
        )
        response = client.models.generate_content(
            model=self.model,
            contents=_user_prompt(rule_result),
            config=config,
        )
        return _validate_ai_payload(_parse_json_text(response.text or ""))

    def _interpret_openai(self, rule_result: Dict[str, Any]) -> Dict[str, str]:
        try:
            from openai import OpenAI
        except Exception as exc:
            raise RuntimeError("openai package is not installed") from exc

        client = OpenAI()
        try:
            response = client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": _system_prompt()},
                    {"role": "user", "content": _user_prompt(rule_result)},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "oracle_interpretation",
                        "schema": _json_schema(),
                        "strict": True,
                    }
                },
            )
            payload = _parse_json_text(response.output_text)
        except Exception:
            completion = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": _system_prompt()},
                    {"role": "user", "content": _user_prompt(rule_result)},
                ],
                response_format={"type": "json_object"},
            )
            payload = _parse_json_text(completion.choices[0].message.content or "")

        return _validate_ai_payload(payload)
