from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "static" / "generated" / "onepiece_posters"
MANIFEST = ASSET_DIR / "manifest.json"


def load_manifest():
    if not MANIFEST.exists():
        return []
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        return data.get("characters", data if isinstance(data, list) else [])
    except Exception:
        return []


def select_character(mood_tag: str | None = None):
    items = load_manifest()
    formal = []
    placeholders = []
    for item in items:
        manifest_path = item.get("image_path", "")
        image_path = ROOT / manifest_path if manifest_path else ASSET_DIR / "images" / item.get("output_file", "")
        if item.get("available") and image_path.exists():
            x = dict(item)
            x["image_url"] = f"/static/generated/onepiece_posters/images/{item['output_file']}"
            if (
                item.get("asset_type") == "character_poster"
                and item.get("has_character_figure") is True
                and item.get("is_formal_asset") is True
            ):
                x["is_placeholder_visual"] = False
                formal.append(x)
            elif item.get("asset_type") == "placeholder":
                x["is_placeholder_visual"] = True
                x["fallback_notice"] = "角色正式圖尚未生成，目前為暫代視覺。"
                placeholders.append(x)
    mood_pool = [x for x in formal if x.get("mood_tag") == mood_tag]
    pool = mood_pool if len(mood_pool) >= 2 else formal
    if pool:
        return random.choice(pool)
    placeholder_pool = [x for x in placeholders if x.get("mood_tag") == mood_tag] or placeholders
    if placeholder_pool:
        return random.choice(placeholder_pool)
    fallback = random.choice(items) if items else {"character_name": "Oracle Poster", "mood_tag": "fallback", "accent_color": "#d8b66b"}
    fallback = dict(fallback)
    fallback["available"] = False
    fallback["image_url"] = ""
    fallback["placeholder"] = True
    fallback["is_placeholder_visual"] = True
    fallback["fallback_notice"] = "角色正式圖尚未生成，目前為暫代視覺。"
    fallback["short_tagline"] = "命運未必可預測，節制才是主角。"
    return fallback
