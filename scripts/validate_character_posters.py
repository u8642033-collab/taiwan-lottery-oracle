import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "static" / "generated" / "onepiece_posters"
MANIFEST = BASE / "manifest.json"


def main():
    errors = []
    warnings = []
    if not MANIFEST.exists():
        print(f"ERROR: manifest not found: {MANIFEST}")
        return 1
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = data.get("characters", [])
    if len(items) != 15:
        errors.append(f"manifest should contain 15 characters, got {len(items)}")

    formal_count = 0
    placeholder_count = 0
    prompt_count = 0
    for i, item in enumerate(items, start=1):
        name = item.get("character_name") or f"#{i}"
        prompt_file = item.get("prompt_file")
        output_file = item.get("output_file")
        asset_type = item.get("asset_type")
        has_figure = item.get("has_character_figure")
        is_formal = item.get("is_formal_asset")
        available = item.get("available")

        if not prompt_file:
            errors.append(f"{name}: missing prompt_file")
        else:
            prompt_path = BASE / prompt_file
            if not prompt_path.exists():
                errors.append(f"{name}: prompt_file does not exist: {prompt_file}")
            else:
                prompt_count += 1

        if not output_file:
            errors.append(f"{name}: missing output_file")
        else:
            image_path = BASE / "images" / output_file
            if available and not image_path.exists():
                errors.append(f"{name}: available=true but png missing: {image_path}")

        if asset_type not in {"character_poster", "placeholder"}:
            errors.append(f"{name}: asset_type must be character_poster or placeholder")

        if is_formal is True:
            formal_count += 1
            if asset_type != "character_poster":
                errors.append(f"{name}: formal asset must have asset_type=character_poster")
            if has_figure is not True:
                errors.append(f"{name}: formal asset must have has_character_figure=true")
        else:
            if asset_type == "placeholder":
                placeholder_count += 1
            if has_figure is True:
                errors.append(f"{name}: non-formal placeholder cannot claim has_character_figure=true")

    if formal_count == 0:
        warnings.append("No formal character posters are available. Result page should use placeholder fallback.")
    if placeholder_count == len(items):
        warnings.append("All available visuals are placeholders; do not report formal poster completion.")

    print(json.dumps({
        "manifest_count": len(items),
        "prompt_count": prompt_count,
        "formal_character_poster_count": formal_count,
        "placeholder_count": placeholder_count,
        "errors": errors,
        "warnings": warnings,
    }, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
