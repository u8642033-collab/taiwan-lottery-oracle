from pathlib import Path

from services.character_asset_service import load_manifest, select_character


def test_manifest_and_fallback():
    items = load_manifest()
    assert len(items) == 15
    assert all(item["available"] is True for item in items)
    assert all(Path(item["image_path"]).exists() for item in items)
    assert all(item["asset_type"] == "character_poster" for item in items)
    assert all(item["has_character_figure"] is True for item in items)
    assert all(item["is_formal_asset"] is True for item in items)
    c = select_character("energetic")
    assert c["character_name"]
    assert "image_url" in c
    assert c["image_url"].endswith(".png")
    assert c["is_placeholder_visual"] is False
    assert select_character("unknown")["character_name"]
