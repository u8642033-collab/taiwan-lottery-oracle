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


AI_FORTUNE_FIELDS = {"summary_text", "explanation", "timing_advice"}
DISABLED_VALUES = {"0", "false", "no", "off"}


def ai_fortune_enabled() -> bool:
    if os.getenv("AI_FORTUNE_ENABLED", os.getenv("AI_ORACLE_ENABLED", "1")).strip().lower() in DISABLED_VALUES:
        return False
    provider = os.getenv("AI_ORACLE_PROVIDER", "gemini").strip().lower()
    if provider == "openai":
        return bool(os.getenv("OPENAI_API_KEY"))
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def _system_prompt() -> str:
    return (
        "你是一位結合時辰命理、數字能量與理性判斷的今日運勢解讀助手。"
        "你會根據台北時區的日期、星期、傳統時辰、數字能量，產生今日彩券參與的時運提醒。"
        "彩票屬高度隨機事件，你不得聲稱能提高中獎率、預測中獎或保證中獎。"
        "語氣需清醒、有節制，鼓勵理性參與但不過度渲染吉凶。"
        "回答必須是繁體中文。"
    )


def _user_prompt(context: Dict[str, Any]) -> str:
    return json.dumps(
        {
            "task": "根據以下時間與能量背景，產生固定 JSON 欄位的今日時運彩券解讀。",
            "today_date": context.get("today_date"),
            "weekday": context.get("weekday"),
            "shichen": context.get("shichen"),
            "date_energy_number": context.get("date_energy_number"),
            "time_energy_number": context.get("time_energy_number"),
            "combined_energy_number": context.get("combined_energy_number"),
            "game": context.get("game"),
            "required_fields": sorted(AI_FORTUNE_FIELDS),
            "constraints": [
                "summary_text：一句話今日提醒，20 字以內，說明今日時辰對參與彩券的整體氛圍",
                "explanation：說明今日時辰能量對彩券參與的意涵，50-100 字，須提及時辰名稱與數字能量",
                "timing_advice：具體操作建議，30-60 字，包含是否適合今日購買、金額控制與心態提醒",
                "不得聲稱保證中獎或提高中獎率",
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
            "summary_text": {"type": "string"},
            "explanation": {"type": "string"},
            "timing_advice": {"type": "string"},
        },
        "required": sorted(AI_FORTUNE_FIELDS),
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


def _validate_fortune_payload(payload: Dict[str, Any]) -> Dict[str, str]:
    cleaned: Dict[str, str] = {}
    for field in AI_FORTUNE_FIELDS:
        value = str(payload.get(field, "")).strip()
        if not value:
            raise ValueError(f"AI fortune response missing field: {field}")
        cleaned[field] = value
    return cleaned


class AIDailyFortuneService:
    def __init__(self, model: str | None = None, provider: str | None = None):
        self.provider = (provider or os.getenv("AI_ORACLE_PROVIDER", "gemini")).strip().lower()
        if self.provider == "openai":
            self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        else:
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash-lite")

    def interpret(self, context: Dict[str, Any]) -> Dict[str, str]:
        if self.provider == "openai":
            return self._interpret_openai(context)
        return self._interpret_gemini(context)

    def _interpret_gemini(self, context: Dict[str, Any]) -> Dict[str, str]:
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
            temperature=0.55,
        )
        response = client.models.generate_content(
            model=self.model,
            contents=_user_prompt(context),
            config=config,
        )
        return _validate_fortune_payload(_parse_json_text(response.text or ""))

    def _interpret_openai(self, context: Dict[str, Any]) -> Dict[str, str]:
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
                    {"role": "user", "content": _user_prompt(context)},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "daily_fortune_interpretation",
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
                    {"role": "user", "content": _user_prompt(context)},
                ],
                response_format={"type": "json_object"},
            )
            payload = _parse_json_text(completion.choices[0].message.content or "")

        return _validate_fortune_payload(payload)
