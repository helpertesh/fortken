"""White T-shirt artwork for purple shirts: the same badge on both sides, phone number on the back.

usage: python tools/make_tshirt_white.py <output dir>      (needs fonttools; shares helpers with make_tshirt.py)
KF styles: "gold" letters, or "cutout" letters (holes, so the shirt colour shows through).
"""
import re
import sys
from pathlib import Path

from make_tshirt import BOTTOM_TEXT, GOLD, LOGOS, TOP_TEXT, UPM, arc_text, glyph, star

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "brand/tshirt-white")
PHONE, WHITE = "0100106340", "#FFFFFF"


def shield_parts():
    """Outer edge, centre, KF, drop and leaf outlines from the website logo."""
    body = (LOGOS / "logo-mark.svg").read_text(encoding="utf-8").split("</defs>")[1]
    paths = re.findall(r'<path fill="([^"]+)" d="([^"]+)"', body)
    assert len(paths) == 5, len(paths)
    return paths


def shield(kf):
    (_, outer), (_, inner), (_, letters), (drop_c, drop), (leaf_c, leaf) = shield_parts()
    gold_edge = f'<path fill="{GOLD}" fill-rule="evenodd" d="{outer} {inner}"/>'  # a ring, so nothing lies under the centre
    if kf == "cutout":
        centre = f'<path fill="{WHITE}" fill-rule="evenodd" d="{inner} {letters}"/>'
    else:
        centre = f'<path fill="{WHITE}" d="{inner}"/><path fill="{GOLD}" d="{letters}"/>'
    return gold_edge + centre + f'<path fill="{drop_c}" d="{drop}"/><path fill="{leaf_c}" d="{leaf}"/>'


def placed_shield(kf, k, dy=0):
    return f'<g transform="translate({-60 * k:.1f} {-66 * k + dy:.1f}) scale({k})">{shield(kf)}</g>'


def line(text, y, size, spacing, color=WHITE):
    scale = size / UPM
    glyphs = [glyph(c) for c in text]
    x = -(sum(w for _, w in glyphs) * scale + spacing * (len(text) - 1)) / 2
    out = []
    for path, w in glyphs:
        out.append(f'<path fill="{color}" transform="translate({x:.2f} {y}) scale({scale:.5f} {-scale:.5f})" d="{path}"/>')
        x += w * scale + spacing
    return "\n".join(out)


def badge(middle):
    return "\n".join([
        f'<circle r="470" fill="none" stroke="{WHITE}" stroke-width="16"/>',
        f'<circle r="446" fill="none" stroke="{WHITE}" stroke-width="4"/>',
        f'<circle r="318" fill="none" stroke="{WHITE}" stroke-width="4"/>',
        f'<circle r="296" fill="none" stroke="{WHITE}" stroke-width="12"/>',
        arc_text(TOP_TEXT, 382, 82, 9, False, WHITE), arc_text(BOTTOM_TEXT, 382, 70, 6, True, WHITE),
        star(-382, 0, 22, WHITE), star(382, 0, 22, WHITE), middle])


def svg(inner, box="-500 -500 1000 1000"):
    w, h = box.split()[2:]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" width="{w}" height="{h}">\n{inner}\n</svg>\n'


def designs():
    d = {}
    for kf in ("gold", "cutout"):
        full = badge(placed_shield(kf, 3.0))
        d[f"front-badge-{kf}"] = svg(full)
        d[f"back-number-inside-{kf}"] = svg(badge(placed_shield(kf, 2.45, -50) + line(PHONE, 190, 76, 4)))
        d[f"back-number-below-{kf}"] = svg(full + line(PHONE, 640, 150, 14), "-500 -500 1000 1170")
        d[f"back-number-curved-{kf}"] = svg(full + arc_text(PHONE, 580, 120, 18, True, WHITE), "-660 -500 1320 1170")
    d["front-text-only"] = svg(badge(""))
    d["back-text-only-number"] = svg(badge(line(PHONE, 30, 92, 5)))
    logo = re.sub(r"<defs>.*?</defs>", "", (LOGOS / "logo-light.svg").read_text(encoding="utf-8"), flags=re.S)
    paths = re.findall(r'<path fill="[^"]+" d="[^"]+"/>', logo)
    words = [re.sub(r'fill="[^"]+"', f'fill="{WHITE}"', p) for p in paths[5:]]  # after the five shield shapes
    for kf in ("gold", "cutout"):
        d[f"front-logo-{kf}"] = svg(shield(kf) + "".join(words), "0 0 468 132")
    return d


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, content in designs().items():
        (OUT / f"{name}.svg").write_text(content, encoding="utf-8")
    print(len(designs()), "designs written to", OUT)
