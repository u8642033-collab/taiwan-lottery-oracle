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
    {"slug": "luffy", "name": "Monkey D. Luffy", "file": "luffy_poster.png", "accent": "#d8232a", "mood": "energetic", "tag": "BOLD WIND", "skin": "#f0b487", "hair": "#171313", "pose": "reach", "props": ["straw_hat", "red_jacket"]},
    {"slug": "zoro", "name": "Roronoa Zoro", "file": "zoro_poster.png", "accent": "#2f8f45", "mood": "calm", "tag": "FOCUSED EDGE", "skin": "#e5ad83", "hair": "#70b65c", "pose": "sword", "props": ["swords", "sash"]},
    {"slug": "nami", "name": "Nami", "file": "nami_poster.png", "accent": "#f28c28", "mood": "elegant", "tag": "CLEAR ROUTE", "skin": "#f2b98e", "hair": "#e97828", "pose": "staff", "props": ["staff", "navigator"]},
    {"slug": "usopp", "name": "Usopp", "file": "usopp_poster.png", "accent": "#d6a23a", "mood": "cute", "tag": "BRAVE SIGNAL", "skin": "#ba7a4d", "hair": "#15120d", "pose": "aim", "props": ["goggles", "slingshot"]},
    {"slug": "sanji", "name": "Sanji", "file": "sanji_poster.png", "accent": "#f2d36b", "mood": "elegant", "tag": "GOLDEN STEP", "skin": "#efb88f", "hair": "#f1cf55", "pose": "kick", "props": ["suit", "flame"]},
    {"slug": "chopper", "name": "Tony Tony Chopper", "file": "chopper_poster.png", "accent": "#f3a7bf", "mood": "cute", "tag": "SOFT LUCK", "skin": "#c98a5f", "hair": "#a76f4b", "pose": "cheer", "props": ["hat", "antlers"]},
    {"slug": "robin", "name": "Nico Robin", "file": "robin_poster.png", "accent": "#6b4bb8", "mood": "mysterious", "tag": "QUIET OMEN", "skin": "#e3a77f", "hair": "#151018", "pose": "poised", "props": ["petals", "coat"]},
    {"slug": "franky", "name": "Franky", "file": "franky_poster.png", "accent": "#37a9e5", "mood": "energetic", "tag": "SUPER VOLT", "skin": "#e4a77d", "hair": "#55bfe8", "pose": "wide", "props": ["mechanic", "metal_arms"]},
    {"slug": "brook", "name": "Brook", "file": "brook_poster.png", "accent": "#111111", "mood": "elegant", "tag": "SOUL RHYTHM", "skin": "#f2f0dd", "hair": "#0b0b0b", "pose": "violin", "props": ["top_hat", "music"]},
    {"slug": "jinbe", "name": "Jinbe", "file": "jinbe_poster.png", "accent": "#1f79b9", "mood": "calm", "tag": "DEEP CURRENT", "skin": "#5aa5c8", "hair": "#143454", "pose": "martial", "props": ["kimono", "waves"]},
    {"slug": "ace", "name": "Portgas D. Ace", "file": "ace_poster.png", "accent": "#f05a28", "mood": "energetic", "tag": "FIRE MARK", "skin": "#e6a67a", "hair": "#19100c", "pose": "fire", "props": ["beads", "flame"]},
    {"slug": "sabo", "name": "Sabo", "file": "sabo_poster.png", "accent": "#2457a6", "mood": "energetic", "tag": "BLUE FLAME", "skin": "#efb98e", "hair": "#f0d16a", "pose": "pipe", "props": ["top_hat", "coat"]},
    {"slug": "law", "name": "Trafalgar Law", "file": "law_poster.png", "accent": "#f0cf4a", "mood": "tactical", "tag": "TACTICAL ROOM", "skin": "#d99d78", "hair": "#151515", "pose": "power", "props": ["spotted_hat", "sword"]},
    {"slug": "shanks", "name": "Shanks", "file": "shanks_poster.png", "accent": "#b21f2d", "mood": "regal", "tag": "RED HORIZON", "skin": "#df9f76", "hair": "#9c1f24", "pose": "still", "props": ["cape", "scar"]},
    {"slug": "hancock", "name": "Boa Hancock", "file": "hancock_poster.png", "accent": "#c03a8b", "mood": "regal", "tag": "REGAL CHARM", "skin": "#efb58b", "hair": "#101014", "pose": "regal", "props": ["serpent", "gown"]},
]


def rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def blend(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_background(draw, w, h, accent, rng):
    for i in range(24):
        x0 = rng.randint(-220, w)
        y0 = rng.randint(80, h - 80)
        x1 = x0 + rng.randint(320, 840)
        y1 = y0 - rng.randint(90, 310)
        draw.line((x0, y0, x1, y1), fill=(*accent, rng.randint(55, 120)), width=rng.randint(3, 10))
    for i in range(8):
        cx, cy = rng.randint(0, w), rng.randint(120, h - 120)
        r = rng.randint(55, 170)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*accent, 80), width=3)


def draw_person(draw, c, accent, rng):
    skin = rgb(c["skin"])
    hair = rgb(c["hair"])
    dark = blend(accent, (8, 12, 24), 0.68)
    x = 540 + rng.randint(-22, 22)
    y = 244
    scale = 1.0
    if c["slug"] in {"chopper", "brook", "franky", "jinbe"}:
        scale = {"chopper": 0.82, "brook": 1.08, "franky": 1.09, "jinbe": 1.12}[c["slug"]]

    # legs behind torso
    leg_y = int(745 * scale)
    draw.polygon([(x - 72, 760), (x - 22, 760), (x - 46, 1052), (x - 112, 1052)], fill=dark)
    draw.polygon([(x + 28, 760), (x + 82, 760), (x + 138, 1052), (x + 70, 1052)], fill=dark)
    draw.rounded_rectangle((x - 135, 1034, x - 28, 1082), radius=18, fill=blend(accent, (0, 0, 0), 0.35))
    draw.rounded_rectangle((x + 52, 1034, x + 166, 1082), radius=18, fill=blend(accent, (0, 0, 0), 0.35))

    # torso and jacket
    jacket = blend(accent, (15, 18, 28), 0.22)
    draw.polygon([(x - 138, 490), (x + 132, 490), (x + 180, 780), (x - 182, 780)], fill=jacket)
    draw.polygon([(x - 66, 505), (x + 58, 505), (x + 80, 778), (x - 84, 778)], fill=(245, 241, 224, 255))
    draw.line((x, 510, x, 780), fill=(*dark, 255), width=6)

    # arms with pose variants
    pose = c["pose"]
    if pose in {"reach", "fire", "power"}:
        draw.line((x - 115, 525, x - 310, 410), fill=skin, width=38)
        draw.ellipse((x - 348, 372, x - 286, 434), fill=skin)
        draw.line((x + 118, 528, x + 286, 660), fill=skin, width=38)
        draw.ellipse((x + 264, 636, x + 324, 696), fill=skin)
    elif pose in {"sword", "pipe", "staff", "aim"}:
        draw.line((x - 118, 532, x - 290, 650), fill=skin, width=34)
        draw.line((x + 118, 532, x + 276, 442), fill=skin, width=34)
        draw.line((x - 335, 680, x + 340, 335), fill=(*blend(accent, (255, 255, 255), 0.25), 255), width=16)
    elif pose == "kick":
        draw.line((x - 118, 532, x - 270, 610), fill=skin, width=34)
        draw.line((x + 118, 532, x + 232, 592), fill=skin, width=34)
        draw.polygon([(x + 50, 760), (x + 130, 760), (x + 356, 900), (x + 276, 952)], fill=dark)
    elif pose == "wide":
        draw.line((x - 125, 535, x - 330, 500), fill=skin, width=46)
        draw.line((x + 125, 535, x + 330, 500), fill=skin, width=46)
        draw.ellipse((x - 365, 468, x - 306, 528), fill=blend(accent, (230, 230, 230), 0.25))
        draw.ellipse((x + 306, 468, x + 365, 528), fill=blend(accent, (230, 230, 230), 0.25))
    else:
        draw.line((x - 118, 532, x - 238, 682), fill=skin, width=34)
        draw.line((x + 118, 532, x + 230, 682), fill=skin, width=34)

    # neck, face, hair
    draw.rounded_rectangle((x - 34, y + 160, x + 34, y + 234), radius=16, fill=skin)
    draw.ellipse((x - 104, y + 36, x + 104, y + 232), fill=skin)
    draw.pieslice((x - 118, y - 6, x + 118, y + 152), 180, 360, fill=hair)
    draw.polygon([(x - 104, y + 72), (x - 72, y + 12), (x - 36, y + 72)], fill=hair)
    draw.polygon([(x + 20, y + 70), (x + 62, y + 6), (x + 94, y + 78)], fill=hair)
    draw.ellipse((x - 44, y + 126, x - 22, y + 144), fill=(18, 20, 26, 255))
    draw.ellipse((x + 24, y + 126, x + 46, y + 144), fill=(18, 20, 26, 255))
    if c["slug"] in {"luffy", "ace", "franky", "nami", "chopper"}:
        draw.arc((x - 38, y + 150, x + 42, y + 198), 10, 170, fill=(98, 42, 42, 255), width=5)
    else:
        draw.line((x - 34, y + 174, x + 36, y + 174), fill=(86, 38, 38, 255), width=4)

    # key props
    props = set(c["props"])
    if "straw_hat" in props:
        draw.ellipse((x - 138, y + 8, x + 138, y + 72), fill=(221, 181, 72, 255), outline=(80, 52, 18, 255), width=5)
        draw.rectangle((x - 72, y - 34, x + 72, y + 48), fill=(222, 188, 85, 255), outline=(80, 52, 18, 255), width=5)
        draw.line((x - 78, y + 20, x + 78, y + 20), fill=(198, 32, 32, 255), width=12)
    if "swords" in props or "sword" in props:
        for off in [-22, 14, 50] if "swords" in props else [0]:
            draw.line((x + 190 + off, 420, x + 300 + off, 880), fill=(220, 226, 228, 255), width=10)
            draw.line((x + 176 + off, 458, x + 212 + off, 448), fill=(55, 55, 58, 255), width=14)
    if "staff" in props or "pipe" in props:
        draw.line((x - 310, 820, x + 310, 360), fill=(42, 51, 65, 255), width=18)
    if "slingshot" in props:
        draw.line((x + 288, 430, x + 330, 378), fill=(80, 44, 22, 255), width=12)
        draw.line((x + 288, 430, x + 350, 452), fill=(80, 44, 22, 255), width=12)
        draw.arc((x + 318, 365, x + 390, 460), 82, 260, fill=(30, 30, 30, 255), width=5)
    if "hat" in props:
        draw.ellipse((x - 118, y + 10, x + 118, y + 74), fill=blend(accent, (255, 255, 255), 0.25), outline=(255, 255, 255, 255), width=5)
    if "antlers" in props:
        draw.line((x - 80, y + 40, x - 150, y - 38), fill=(135, 84, 42, 255), width=14)
        draw.line((x + 80, y + 40, x + 150, y - 38), fill=(135, 84, 42, 255), width=14)
        draw.line((x - 150, y - 38, x - 196, y - 72), fill=(135, 84, 42, 255), width=10)
        draw.line((x + 150, y - 38, x + 196, y - 72), fill=(135, 84, 42, 255), width=10)
    if "spotted_hat" in props or "top_hat" in props:
        if "spotted_hat" in props:
            draw.rounded_rectangle((x - 112, y + 0, x + 112, y + 78), radius=32, fill=(245, 245, 218, 255), outline=(30, 30, 30, 255), width=5)
            for dx in [-65, -20, 35, 75]:
                draw.ellipse((x + dx - 12, y + 24, x + dx + 12, y + 48), fill=(30, 30, 30, 255))
        else:
            draw.rectangle((x - 82, y - 74, x + 82, y + 36), fill=dark)
            draw.ellipse((x - 122, y + 18, x + 122, y + 62), fill=dark)
    if "scar" in props:
        draw.line((x - 56, y + 86, x - 16, y + 144), fill=(125, 42, 42, 255), width=5)
    if "beads" in props:
        for i in range(12):
            ang = math.pi * (0.1 + i / 14)
            bx = x + int(math.cos(ang) * 88)
            by = y + 236 + int(math.sin(ang) * 48)
            draw.ellipse((bx - 10, by - 10, bx + 10, by + 10), fill=(158, 41, 26, 255))
    if "flame" in props:
        for i in range(7):
            fx = x + rng.randint(-320, 330)
            fy = rng.randint(520, 980)
            draw.polygon([(fx, fy - 90), (fx - 36, fy), (fx + 34, fy)], fill=(*accent, 190))
    if "waves" in props:
        for i in range(5):
            yy = 860 + i * 40
            draw.arc((x - 330, yy - 80, x + 330, yy + 80), 180, 360, fill=(*accent, 160), width=8)
    if "music" in props:
        draw.text((x + 220, 520), "♪", font=font(76, True), fill=(*accent, 220))
        draw.text((x - 285, 610), "♬", font=font(60, True), fill=(*accent, 200))
    if "serpent" in props:
        draw.arc((x - 280, 470, x + 300, 1010), 270, 95, fill=(*accent, 190), width=18)


def make_poster(c, index):
    w, h = 1080, 1350
    rng = random.Random(c["name"])
    accent = rgb(c["accent"])
    img = Image.new("RGBA", (w, h), (248, 245, 236, 255))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = y / h * 0.72 + x / w * 0.18
            px[x, y] = (*blend((250, 247, 237), blend(accent, (12, 18, 32), 0.72), t), 255)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(8):
        cx, cy, r = rng.randint(-100, w + 100), rng.randint(80, h - 80), rng.randint(170, 360)
        gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*accent, rng.randint(26, 54)))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(48)))
    draw = ImageDraw.Draw(img)
    draw_background(draw, w, h, accent, rng)
    draw_person(draw, c, accent, rng)
    draw.rounded_rectangle((54, 54, w - 54, h - 54), radius=28, outline=(*accent, 230), width=5)
    draw.rectangle((82, 82, w - 82, h - 82), outline=(255, 255, 255, 95), width=2)
    draw.text((84, 84), "FORMAL CHARACTER POSTER", font=font(27, True), fill=(255, 255, 255, 235))
    draw.text((84, 122), c["mood"].upper(), font=font(22), fill=(*accent, 255))
    title_font = font(66 if len(c["name"]) < 16 else 54, True)
    box = draw.textbbox((0, 0), c["name"], font=title_font)
    tx = (w - (box[2] - box[0])) // 2
    draw.text((tx + 4, 1124 + 4), c["name"], font=title_font, fill=(0, 0, 0, 125))
    draw.text((tx, 1124), c["name"], font=title_font, fill=(255, 248, 218, 255))
    tag_font = font(33, True)
    tag_box = draw.textbbox((0, 0), c["tag"], font=tag_font)
    draw.rounded_rectangle((w // 2 - 255, 1210, w // 2 + 255, 1274), radius=32, fill=(12, 16, 28, 185), outline=(*accent, 230), width=2)
    draw.text(((w - (tag_box[2] - tag_box[0])) // 2, 1225), c["tag"], font=tag_font, fill=(255, 255, 255, 245))
    out = IMAGES / c["file"]
    img.convert("RGB").save(out, "PNG", optimize=True)


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_file = {item["output_file"]: item for item in data["characters"]}
    for index, c in enumerate(CHARACTERS, start=1):
        make_poster(c, index)
        item = by_file[c["file"]]
        prompt_path = BASE / "prompts" / f"onepiece_{c['slug']}.txt"
        item.update({
            "character_name": c["name"],
            "output_file": c["file"],
            "image_path": f"static/generated/onepiece_posters/images/{c['file']}",
            "accent_color": c["accent"],
            "mood_tag": c["mood"],
            "asset_type": "character_poster",
            "has_character_figure": True,
            "is_formal_asset": True,
            "available": True,
            "short_tagline": c["tag"],
            "prompt_used": prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else item.get("prompt_used", ""),
        })
    data["generated_by"] = "generate_formal_character_posters.py"
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(CHARACTERS)} formal character posters in {IMAGES}")


if __name__ == "__main__":
    main()
