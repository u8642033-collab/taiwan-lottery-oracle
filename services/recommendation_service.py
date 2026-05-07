from __future__ import annotations

import random
from collections import Counter
from typing import Dict, List, Optional

from .data_loader import load_game_dataframe, load_status
from .data_validator import validate_dataframe
from .lottery_config import get_spec, normalize_game
from .oracle_service import OracleService
from .visualizer_service import build_visualization

DISCLAIMER = "僅供娛樂與研究參考，不保證中獎；歷史資料、隨機、占卜與日期時間皆不能保證提高中獎率。"


def rule_note(game: str) -> str:
    game = normalize_game(game)
    spec = get_spec(game)
    if spec.digit_game:
        repeat = "可重複" if spec.allow_repeat else "不可重複"
        return f"{spec.display_name} 規則：每位 {spec.main_min}-{spec.main_max}，共 {spec.digit_count} 位，{repeat}。"
    note = f"{spec.display_name} 規則：{spec.main_min}-{spec.main_max} 選 {spec.main_count}，不可重複。"
    if spec.has_special:
        note += f" {spec.special_name} {spec.special_min}-{spec.special_max} 選 1。"
    return note


class RecommendationService:
    def generate_random(self, game: str, rng: Optional[random.Random] = None) -> Dict:
        game = normalize_game(game)
        rng = rng or random
        spec = get_spec(game)
        if spec.digit_game:
            numbers = [rng.randint(0, 9) for _ in range(spec.digit_count)]
            return {"main_numbers": numbers, "digits": numbers, "warnings": [], "rule_summary": rule_note(game), "explanation": f"依{rule_note(game)}隨機產生。", "disclaimer": DISCLAIMER}
        main = sorted(rng.sample(range(spec.main_min, spec.main_max + 1), spec.main_count))
        result = {"main_numbers": main, "warnings": [], "rule_summary": rule_note(game), "explanation": f"依{rule_note(game)}純隨機產生。", "disclaimer": DISCLAIMER}
        if spec.has_special:
            result["special_number"] = rng.randint(spec.special_min, spec.special_max)
            result["special_name"] = spec.special_name
        return result

    def _frequency(self, game: str, lookback: Optional[int]):
        game = normalize_game(game)
        df = load_game_dataframe(game)
        report = validate_dataframe(game, df)
        if df.empty:
            return None, None, report
        if lookback:
            df = df.head(int(lookback))
        spec = get_spec(game)
        cols = [f"d{i}" for i in range(1, spec.digit_count + 1)] if spec.digit_game else [f"n{i}" for i in range(1, spec.main_count + 1)]
        counts = Counter()
        for c in cols:
            if c in df.columns:
                for v in df[c].dropna():
                    try:
                        counts[int(v)] += 1
                    except Exception:
                        pass
        special_counts = Counter()
        if spec.has_special and "special" in df.columns:
            for v in df["special"].dropna():
                try:
                    special_counts[int(v)] += 1
                except Exception:
                    pass
        return counts, special_counts, report

    def generate_by_history(self, game: str, strategy: str = "mixed", lookback: Optional[int] = None) -> Dict:
        game = normalize_game(game)
        spec = get_spec(game)
        counts, special_counts, report = self._frequency(game, lookback)
        if not counts:
            res = self.generate_random(game)
            res["warnings"].extend(report["warnings"])
            res["explanation"] = "找不到可用歷史資料，改用純隨機 fallback。"
            return res
        if spec.digit_game:
            digits = list(range(0, 10))
            ranked_hot = [n for n, _ in counts.most_common()] or digits
            ranked_cold = sorted(digits, key=lambda n: (counts.get(n, 0), n))
            if strategy == "hot":
                source = ranked_hot
                basis = "熱門位數：使用星彩 fallback 歷史資料中出現頻率較高的數字。"
            elif strategy == "cold":
                source = ranked_cold
                basis = "冷門位數：使用星彩 fallback 歷史資料中出現頻率較低的數字。"
            elif strategy == "mixed":
                source = ranked_hot[:5] + ranked_cold[:5]
                basis = "混合位數：使用星彩 fallback 歷史資料的冷熱數字混合，並允許重複。"
            else:
                return self.generate_random(game)
            picked = [random.choice(source) for _ in range(spec.digit_count)]
            warnings = list(report["warnings"])
            warnings.append(spec.data_note)
            return {
                "main_numbers": picked,
                "digits": picked,
                "warnings": warnings,
                "rule_summary": rule_note(game),
                "history_basis": {
                    "strategy": strategy,
                    "used_rows": report["row_count"] if not lookback else min(report["row_count"], int(lookback)),
                    "latest_draw_date": report["latest_draw_date"],
                    "summary": basis,
                    "hot_numbers": ranked_hot[:10],
                    "cold_numbers": ranked_cold[:10],
                    "fallback_source": "四星彩",
                },
                "explanation": basis,
                "disclaimer": DISCLAIMER,
            }
        all_nums = list(range(spec.main_min, spec.main_max + 1))
        ranked_hot = [n for n, _ in counts.most_common()]
        ranked_cold = sorted(all_nums, key=lambda n: (counts.get(n, 0), n))
        if strategy == "hot":
            picked = ranked_hot[: spec.main_count]
            basis = "熱門號：取歷史資料出現頻率較高的號碼。"
        elif strategy == "cold":
            picked = ranked_cold[: spec.main_count]
            basis = "冷門號：取歷史資料出現頻率較低的號碼。"
        elif strategy == "mixed":
            picked = ranked_hot[:3] + [n for n in ranked_cold if n not in ranked_hot[:3]][:3]
            basis = "混合策略：前三碼取熱門，後三碼取冷門。"
        else:
            return self.generate_random(game)
        while len(set(picked)) < spec.main_count:
            cand = random.choice(all_nums)
            if cand not in picked:
                picked.append(cand)
        result = {
            "main_numbers": sorted(picked[: spec.main_count]),
            "warnings": report["warnings"],
            "history_basis": {
                "strategy": strategy,
                "used_rows": report["row_count"] if not lookback else min(report["row_count"], int(lookback)),
                "latest_draw_date": report["latest_draw_date"],
                "summary": basis,
                "hot_numbers": ranked_hot[:10],
                "cold_numbers": ranked_cold[:10],
            },
            "rule_summary": rule_note(game),
            "explanation": f"{basis} 產生時遵守：{rule_note(game)}",
            "disclaimer": DISCLAIMER,
        }
        if spec.has_special:
            pool = range(spec.special_min, spec.special_max + 1)
            result["special_number"] = (special_counts.most_common(1)[0][0] if special_counts and strategy != "cold" else min(pool, key=lambda n: special_counts.get(n, 0)))
            result["special_name"] = spec.special_name
        return result

    def complete_user_numbers(self, game: str, user_numbers: List[int], strategy: str = "mixed") -> Dict:
        game = normalize_game(game)
        spec = get_spec(game)
        nums = [int(x) for x in user_numbers if str(x).strip() != ""]
        max_input = min(5, spec.main_count)
        if len(nums) > max_input:
            raise ValueError(f"自選號碼最多輸入 {max_input} 個。")
        if any(n < spec.main_min or n > spec.main_max for n in nums):
            raise ValueError(f"自選號碼超出 {spec.main_min}-{spec.main_max} 範圍。")
        if not spec.allow_repeat and len(set(nums)) != len(nums):
            raise ValueError("此彩種自選號碼不可重複。")
        base = self.generate_by_history(game, strategy) if strategy in {"hot", "cold", "mixed"} else self.generate_random(game)
        final = list(nums)
        for n in base["main_numbers"]:
            if len(final) >= spec.main_count:
                break
            if spec.allow_repeat or n not in final:
                final.append(n)
        while len(final) < spec.main_count:
            n = random.randint(spec.main_min, spec.main_max)
            if spec.allow_repeat or n not in final:
                final.append(n)
        return {
            "user_numbers": nums,
            "generated_numbers": final[len(nums):],
            "final_numbers": final if spec.digit_game else sorted(final),
            "main_numbers": final if spec.digit_game else sorted(final),
            "special_number": base.get("special_number"),
            "special_name": base.get("special_name"),
            "warnings": base.get("warnings", []),
            "rule_summary": rule_note(game),
            "explanation": f"保留使用者輸入 {nums}，並以 {strategy} 策略補齊。產生時遵守：{rule_note(game)}",
            "disclaimer": DISCLAIMER,
        }

    def generate_oracle_numbers(self, game: str, oracle_numbers: List[int], question: str, background: str = "", visual_style: str = "") -> Dict:
        game = normalize_game(game)
        lottery_result = self.generate_random(game)
        oracle_result = OracleService().cast(question=question, oracle_numbers=oracle_numbers, background=background, visual_style=visual_style)
        return {
            "lottery_result": lottery_result,
            "oracle_result": oracle_result,
            "visualization": build_visualization(oracle_result),
            "disclaimer": DISCLAIMER,
        }
