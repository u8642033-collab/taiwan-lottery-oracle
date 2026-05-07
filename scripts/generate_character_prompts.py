import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "static" / "generated" / "onepiece_posters"
PROMPTS = BASE / "prompts"

CHARACTERS = [
    ("Monkey D. Luffy", "luffy", "#d8232a", "energetic"),
    ("Roronoa Zoro", "zoro", "#2f8f45", "calm"),
    ("Nami", "nami", "#f28c28", "elegant"),
    ("Usopp", "usopp", "#d6a23a", "cute"),
    ("Sanji", "sanji", "#f2d36b", "elegant"),
    ("Tony Tony Chopper", "chopper", "#f3a7bf", "cute"),
    ("Nico Robin", "robin", "#6b4bb8", "mysterious"),
    ("Franky", "franky", "#37a9e5", "energetic"),
    ("Brook", "brook", "#111111", "elegant"),
    ("Jinbe", "jinbe", "#1f79b9", "calm"),
    ("Portgas D. Ace", "ace", "#f05a28", "energetic"),
    ("Sabo", "sabo", "#2457a6", "energetic"),
    ("Trafalgar Law", "law", "#f0cf4a", "tactical"),
    ("Shanks", "shanks", "#b21f2d", "regal"),
    ("Boa Hancock", "hancock", "#c03a8b", "regal"),
]

TEMPLATE = """/generate_image
/subject {character_name: CHARACTER_NAME} from {franchise: One Piece}

/analyze_character derive personality archetype and signature color from canon design

/pose generate iconic pose based on personality archetype
- if energetic heroic use explosive movement wide stance dynamic action
- if calm confident use relaxed balanced pose minimal motion controlled posture
- if dark mysterious use low stance subtle movement sharp gaze hidden angle
- if aggressive intense use forward leaning attack stance body tension clenched fists

/expression match facial expression with personality

/style anime streetwear graphic poster hybrid clean lineart semi flat shading high contrast

/composition vertical 4:5 off center subject strong diagonal flow layered depth

/outfit adapt original character outfit into modern streetwear techwear while preserving identity

/color_palette
- base color clean white dominant background
- extract character signature color as primary accent
- generate secondary accent from complementary or analogous tone
- keep palette minimal high contrast and character driven

/background abstract geometric poster layout using white space with character color accents

/effects energy strokes paint lines and motion accents using character color theme

/lighting sharp directional lighting crisp shadows subtle glow based on character energy color

/render ultra clean vector style poster quality 4k high detail
"""


def main():
    PROMPTS.mkdir(parents=True, exist_ok=True)
    (BASE / "images").mkdir(parents=True, exist_ok=True)
    manifest = {"franchise": "One Piece", "generated_by": "generate_character_prompts.py", "characters": []}
    for name, slug, color, mood in CHARACTERS:
        prompt = TEMPLATE.replace("CHARACTER_NAME", name)
        prompt_file = f"onepiece_{slug}.txt"
        (PROMPTS / prompt_file).write_text(prompt, encoding="utf-8")
        manifest["characters"].append({
            "character_name": name,
            "franchise": "One Piece",
            "prompt_file": f"prompts/{prompt_file}",
            "output_file": f"{slug}_poster.png",
            "accent_color": color,
            "mood_tag": mood,
            "prompt_used": prompt,
            "asset_type": "placeholder",
            "has_character_figure": False,
            "is_formal_asset": False,
            "available": False,
            "short_tagline": "清醒下注，小額娛樂。",
        })
    (BASE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(CHARACTERS)} prompts and manifest at {BASE}")


if __name__ == "__main__":
    main()
