def render_hexagram(lines, moving_line=None):
    parts = ['<div class="hex-lines">']
    for idx, line in list(enumerate(lines, start=1))[::-1]:
        moving = " moving" if moving_line == idx else ""
        if line:
            parts.append(f'<div class="hex-line yang-line{moving}"><span></span></div>')
        else:
            parts.append(f'<div class="hex-line yin-line{moving}"><span></span><span></span></div>')
    parts.append("</div>")
    return "".join(parts)


def build_visualization(oracle_result):
    return {
        "base_hexagram_html": render_hexagram(oracle_result["base_lines"], oracle_result["moving_line"]),
        "changed_hexagram_html": render_hexagram(oracle_result["changed_lines"]),
        "image_prompt": build_oracle_image_prompt(oracle_result),
    }


def build_oracle_image_prompt(oracle_result):
    return (
        f"Create a high detail shareable fortune report poster. Left side shows original hexagram "
        f"{oracle_result['base_hexagram']} and changed hexagram {oracle_result['changed_hexagram']} with six yao lines, "
        f"mark moving line {oracle_result['moving_line']}. Right side shows the question context in symbolic imagery. "
        f"Headline: {oracle_result['slogan']}. Style: {oracle_result.get('visual_style') or 'ink wash with gold foil, deep blue astrology lines, parchment report layout'}. "
        "Mood must match the judgment, premium commercial design, clean readable composition."
    )

