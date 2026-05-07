from __future__ import annotations

from typing import List

from .ai_oracle_service import AIOracleService, ai_oracle_enabled

HEXAGRAMS = [
    ("乾為天", [1, 1, 1, 1, 1, 1]), ("坤為地", [0, 0, 0, 0, 0, 0]), ("水雷屯", [1, 0, 0, 0, 1, 0]),
    ("山水蒙", [0, 1, 0, 0, 0, 1]), ("水天需", [1, 1, 1, 0, 1, 0]), ("天水訟", [0, 1, 0, 1, 1, 1]),
    ("地水師", [0, 1, 0, 0, 0, 0]), ("水地比", [0, 0, 0, 0, 1, 0]), ("風天小畜", [1, 1, 1, 0, 1, 1]),
    ("天澤履", [1, 1, 0, 1, 1, 1]), ("地天泰", [1, 1, 1, 0, 0, 0]), ("天地否", [0, 0, 0, 1, 1, 1]),
    ("火天大有", [1, 1, 1, 1, 0, 1]), ("地山謙", [0, 0, 1, 0, 0, 0]), ("雷地豫", [0, 0, 0, 1, 0, 0]),
    ("澤雷隨", [1, 0, 0, 1, 1, 0]), ("山風蠱", [0, 1, 1, 0, 0, 1]), ("地澤臨", [1, 1, 0, 0, 0, 0]),
    ("風地觀", [0, 0, 0, 0, 1, 1]), ("火雷噬嗑", [1, 0, 0, 1, 0, 1]), ("山火賁", [1, 0, 1, 0, 0, 1]),
    ("山雷頤", [1, 0, 0, 0, 0, 1]), ("澤風大過", [0, 1, 1, 1, 1, 0]), ("坎為水", [0, 1, 0, 0, 1, 0]),
    ("離為火", [1, 0, 1, 1, 0, 1]), ("澤山咸", [0, 0, 1, 1, 1, 0]), ("雷風恆", [0, 1, 1, 1, 0, 0]),
    ("天山遯", [0, 0, 1, 1, 1, 1]), ("雷天大壯", [1, 1, 1, 1, 0, 0]), ("火地晉", [0, 0, 0, 1, 0, 1]),
    ("地火明夷", [1, 0, 1, 0, 0, 0]), ("風火家人", [1, 0, 1, 0, 1, 1]), ("火澤睽", [1, 1, 0, 1, 0, 1]),
    ("水山蹇", [0, 0, 1, 0, 1, 0]), ("雷水解", [0, 1, 0, 1, 0, 0]), ("山澤損", [1, 1, 0, 0, 0, 1]),
    ("風雷益", [1, 0, 0, 0, 1, 1]), ("澤天夬", [1, 1, 1, 1, 1, 0]), ("天風姤", [0, 1, 1, 1, 1, 1]),
    ("澤地萃", [0, 0, 0, 1, 1, 0]), ("地風升", [0, 1, 1, 0, 0, 0]), ("澤水困", [0, 1, 0, 1, 1, 0]),
    ("水風井", [0, 1, 1, 0, 1, 0]), ("澤火革", [1, 0, 1, 1, 1, 0]), ("火風鼎", [0, 1, 1, 1, 0, 1]),
    ("震為雷", [1, 0, 0, 1, 0, 0]), ("艮為山", [0, 0, 1, 0, 0, 1]), ("風山漸", [0, 0, 1, 0, 1, 1]),
    ("雷澤歸妹", [1, 1, 0, 1, 0, 0]), ("雷火豐", [1, 0, 1, 1, 0, 0]), ("火山旅", [0, 0, 1, 1, 0, 1]),
    ("巽為風", [0, 1, 1, 0, 1, 1]), ("兌為澤", [1, 1, 0, 1, 1, 0]), ("風澤中孚", [1, 1, 0, 0, 1, 1]),
    ("雷山小過", [0, 0, 1, 1, 0, 0]), ("水火既濟", [1, 0, 1, 0, 1, 0]), ("火水未濟", [0, 1, 0, 1, 0, 1]),
]


class OracleService:
    def __init__(self, ai_enabled: bool | None = None, ai_service: AIOracleService | None = None):
        self.ai_enabled = ai_oracle_enabled() if ai_enabled is None else ai_enabled
        self.ai_service = ai_service or AIOracleService()

    def cast(self, question: str, oracle_numbers: List[int], background: str = "", visual_style: str = ""):
        nums = [int(n) for n in oracle_numbers]
        if len(nums) not in (3, 6):
            raise ValueError("數字起卦需輸入 3 個或 6 個數字。")
        seed = sum((i + 1) * n for i, n in enumerate(nums)) + len(question or "") + len(background or "")
        base_index = seed % len(HEXAGRAMS)
        moving_line = seed % 6 + 1
        base_name, base_lines = HEXAGRAMS[base_index]
        changed_lines = list(base_lines)
        changed_lines[moving_line - 1] = 1 - changed_lines[moving_line - 1]
        changed_name = next((name for name, lines in HEXAGRAMS if lines == changed_lines), HEXAGRAMS[(base_index + moving_line) % len(HEXAGRAMS)][0])
        score = (seed + sum(base_lines) * 3) % 4
        judgments = ["不建議", "條件成立才成", "不成", "成"]
        judgment = judgments[score]
        if "中獎" in (question or "") or "彩票" in (question or "") or "樂透" in (question or ""):
            if judgment == "成":
                judgment = "條件成立才成"
        slogans = {
            "成": "可行但仍要守住風險邊界",
            "不成": "此局不宜執著，退一步比硬追更清醒",
            "條件成立才成": "小額試手可以，貪多則失準",
            "不建議": "卦勢偏阻，今日不宜追號加碼",
        }
        result = {
            "question": question,
            "background": background,
            "visual_style": visual_style or "水墨金箔命理海報風",
            "base_hexagram": base_name,
            "changed_hexagram": changed_name,
            "moving_line": moving_line,
            "base_lines": base_lines,
            "changed_lines": changed_lines,
            "casting_method": f"數字起卦：{len(nums)} 數法",
            "slogan": slogans[judgment],
            "judgment": judgment,
            "plain_explanation": f"本卦 {base_name} 顯示事情仍受不確定因素牽動，變卦 {changed_name} 表示結果會隨行動節奏改變。彩票屬高隨機事件，卦象只能作為情緒與決策提醒，不能當作勝率依據。關鍵卡點在於是否因期待而加碼、追號或忽略成本。",
            "action_advice": "具體建議是只用可承受的小額預算參與，設定上限後停止。避免追號、借錢下注、用占卜結果取代機率判斷；若心情焦躁，今天更適合暫停。",
            "risk_notice": "僅供娛樂與研究參考，不保證中獎，也不提高中獎率。",
            "ai_meta": {
                "used_ai": False,
                "mode": "rule_fallback",
                "model": None,
                "fallback_reason": "AI oracle disabled or GEMINI_API_KEY not set.",
            },
        }

        if not self.ai_enabled:
            return result

        try:
            ai_fields = self.ai_service.interpret(result)
            result.update(ai_fields)
            result["ai_meta"] = {
                "used_ai": True,
                "mode": "ai_interpretation_with_rule_hexagram",
                "model": self.ai_service.model,
                "fallback_reason": "",
            }
        except Exception as exc:
            result["ai_meta"] = {
                "used_ai": False,
                "mode": "rule_fallback",
                "model": self.ai_service.model,
                "fallback_reason": str(exc),
            }
        return result
