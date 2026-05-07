import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "static" / "generated" / "onepiece_posters"
IMAGES = BASE / "images"
MANIFEST = BASE / "manifest.json"

CHARACTERS = [
    ("Monkey D. Luffy", "luffy_poster.png", "#d8232a", "energetic", "BOLD WIND"),
    ("Roronoa Zoro", "zoro_poster.png", "#2f8f45", "calm", "FOCUSED EDGE"),
    ("Nami", "nami_poster.png", "#f28c28", "elegant", "CLEAR ROUTE"),
    ("Usopp", "usopp_poster.png", "#d6a23a", "cute", "BRAVE SIGNAL"),
    ("Sanji", "sanji_poster.png", "#f2d36b", "elegant", "GOLDEN STEP"),
    ("Tony Tony Chopper", "chopper_poster.png", "#f3a7bf", "cute", "SOFT LUCK"),
    ("Nico Robin", "robin_poster.png", "#6b4bb8", "mysterious", "QUIET OMEN"),
    ("Franky", "franky_poster.png", "#37a9e5", "energetic", "SUPER VOLT"),
    ("Brook", "brook_poster.png", "#111111", "elegant", "SOUL RHYTHM"),
    ("Jinbe", "jinbe_poster.png", "#1f79b9", "calm", "DEEP CURRENT"),
    ("Portgas D. Ace", "ace_poster.png", "#f05a28", "energetic", "FIRE MARK"),
    ("Sabo", "sabo_poster.png", "#2457a6", "energetic", "BLUE FLAME"),
    ("Trafalgar Law", "law_poster.png", "#f0cf4a", "tactical", "TACTICAL ROOM"),
    ("Shanks", "shanks_poster.png", "#b21f2d", "regal", "RED HORIZON"),
    ("Boa Hancock", "hancock_poster.png", "#c03a8b", "regal", "REGAL CHARM"),
]


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def blend(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def make_poster(name, output_file, accent_hex, mood, tagline, index):
    w, h = 1080, 1350
    accent = hex_to_rgb(accent_hex)
    rng = random.Random(name)
    img = Image.new("RGB", (w, h), "#f7f4ea")
    px = img.load()
    dark = blend(accent, (8, 13, 25), 0.65)
    pale = blend(accent, (255, 255, 255), 0.82)
    for y in range(h):
        for x in range(w):
            t = (x / w * 0.42) + (y / h * 0.58)
            wave = (math.sin((x + index * 37) / 75) + math.cos((y + index * 19) / 92)) * 0.035
            px[x, y] = blend(pale, dark, min(max(t + wave, 0), 1))

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(9):
        cx = rng.randint(-120, w + 120)
        cy = rng.randint(80, h - 80)
        r = rng.randint(170, 380)
        color = (*blend(accent, (255, 255, 255), rng.random() * 0.25), rng.randint(28, 56))
        gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    glow = glow.filter(ImageFilter.GaussianBlur(38))
    img = Image.alpha_composite(img.convert("RGBA"), glow)

    draw = ImageDraw.Draw(img)
    for i in range(18):
        x0 = rng.randint(-180, w)
        y0 = rng.randint(0, h)
        length = rng.randint(340, 760)
        width = rng.randint(3, 11)
        color = (*blend(accent, (255, 255, 255), rng.random() * 0.35), rng.randint(70, 145))
        draw.line((x0, y0, x0 + length, y0 - rng.randint(120, 360)), fill=color, width=width)

    silhouette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(silhouette)
    body_x = w // 2 + rng.randint(-40, 40)
    sd.polygon(
        [
            (body_x, 245),
            (body_x - 190, 1040),
            (body_x + 205, 1040),
        ],
        fill=(*blend(accent, (12, 17, 28), 0.35), 178),
    )
    sd.ellipse((body_x - 165, 170, body_x + 165, 500), fill=(*blend(accent, (255, 255, 255), 0.12), 205))
    for i in range(4):
        off = i * 22
        sd.arc((body_x - 260 - off, 350 - off, body_x + 260 + off, 870 + off), 205, 335, fill=(*accent, 155 - i * 24), width=14)
    silhouette = silhouette.filter(ImageFilter.GaussianBlur(0.4))
    img = Image.alpha_composite(img, silhouette)
    draw = ImageDraw.Draw(img)

    margin = 58
    draw.rounded_rectangle((margin, margin, w - margin, h - margin), radius=24, outline=(*accent, 210), width=4)
    draw.rectangle((margin + 22, margin + 22, w - margin - 22, h - margin - 22), outline=(255, 255, 255, 90), width=2)
    draw.text((78, 78), "ONE PIECE ORACLE POSTER", font=font(28, True), fill=(255, 255, 255, 218))
    draw.text((78, 118), mood.upper(), font=font(22, False), fill=(*accent, 240))

    title_font = font(78 if len(name) < 14 else 62, True)
    subtitle_font = font(34, True)
    title_box = draw.textbbox((0, 0), name, font=title_font)
    tx = (w - (title_box[2] - title_box[0])) // 2
    draw.text((tx + 4, 1024 + 4), name, font=title_font, fill=(0, 0, 0, 120))
    draw.text((tx, 1024), name, font=title_font, fill=(255, 248, 214, 255))
    tag_box = draw.textbbox((0, 0), tagline, font=subtitle_font)
    draw.rounded_rectangle((w // 2 - 250, 1130, w // 2 + 250, 1192), radius=31, fill=(10, 15, 26, 180), outline=(*accent, 220), width=2)
    draw.text(((w - (tag_box[2] - tag_box[0])) // 2, 1144), tagline, font=subtitle_font, fill=(255, 255, 255, 240))
    draw.text((78, h - 126), "small stakes / clear mind / no guarantee", font=font(26, False), fill=(255, 255, 255, 195))

    out = IMAGES / output_file
    img.convert("RGB").save(out, "PNG", optimize=True)


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    existing = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    prompt_by_output = {c.get("output_file"): c.get("prompt_used", "") for c in existing.get("characters", [])}
    prompt_file_by_output = {c.get("output_file"): c.get("prompt_file", "") for c in existing.get("characters", [])}
    manifest = {"franchise": "One Piece", "generated_by": "generate_local_character_posters.py", "characters": []}
    for index, (name, output_file, accent, mood, tagline) in enumerate(CHARACTERS, start=1):
        make_poster(name, output_file, accent, mood, tagline, index)
        image_path = f"static/generated/onepiece_posters/images/{output_file}"
        slug = output_file.replace("_poster.png", "")
        manifest["characters"].append(
            {
                "character_name": name,
                "franchise": "One Piece",
                "prompt_file": prompt_file_by_output.get(output_file) or f"prompts/onepiece_{slug}.txt",
                "output_file": output_file,
                "image_path": image_path,
                "accent_color": accent,
                "mood_tag": mood,
                "prompt_used": prompt_by_output.get(output_file, ""),
                "asset_type": "placeholder",
                "has_character_figure": False,
                "is_formal_asset": False,
                "available": True,
                "short_tagline": tagline,
            }
        )
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(CHARACTERS)} PNG posters in {IMAGES}")


if __name__ == "__main__":
    main()
