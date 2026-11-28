"""T-shirt print artwork: circular back badge ("FORTKEN LIMITED" over "SOFT FACILITIES HUB") and the front logo.

usage: python tools/make_tshirt.py <output dir>
Writes SVGs with all lettering as outlines (no fonts needed by the printer) in flat brand colours,
one version for dark shirts and one for light shirts.
"""
import math
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
LOGOS = HERE.parent / "static" / "assets" / "logo"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "tshirt")

TOP_TEXT, BOTTOM_TEXT = "FORTKEN LIMITED", "SOFT FACILITIES HUB"
GOLD, PURPLE, CREAM = "#D4AF5A", "#462461", "#FCF8EF"
SCHEMES = {
    # ring/text colour, badge centre fill, shield inner colour
    "dark-shirt": {"ink": GOLD, "accent": "#FFFFFF", "shield_inner": PURPLE},
    "light-shirt": {"ink": PURPLE, "accent": GOLD, "shield_inner": PURPLE},
}

FONT = TTFont(str(HERE / "DMSerif.ttf"))
GLYPHS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()
UPM = FONT["head"].unitsPerEm
CAP = FONT["OS/2"].sCapHeight or 0.7 * UPM


def glyph(ch):
    name = CMAP[ord(ch)]
    pen = SVGPathPen(GLYPHS)
    GLYPHS[name].draw(pen)
    return pen.getCommands(), GLYPHS[name].width


def arc_text(text, radius, size, spacing, bottom, color):
    """Text centred on the top (reading clockwise) or bottom (reading left to right, upright) of a circle."""
    scale = size / UPM
    cap = CAP * scale
    items = [(glyph(ch) if ch != " " else (None, GLYPHS[CMAP[32]].width)) for ch in text]
    widths = [w * scale + spacing for _, w in items]
    total = sum(widths) - spacing
    # baseline radius: top text sits inside the band, bottom text hangs from it, so both share a centre line
    r = radius - cap / 2 if not bottom else radius + cap / 2
    sweep = total / r
    out = []
    pos = 0.0
    for (path, w), adv in zip(items, widths):
        centre = pos + (w * scale) / 2
        pos += adv
        if path is None:
            continue
        if not bottom:
            theta = -math.pi / 2 - sweep / 2 + centre / r
            rot = math.degrees(theta) + 90
        else:
            theta = math.pi / 2 + sweep / 2 - centre / r
            rot = math.degrees(theta) - 90
        x, y = r * math.cos(theta), r * math.sin(theta)
        out.append(f'<path fill="{color}" transform="translate({x:.2f} {y:.2f}) rotate({rot:.3f}) '
                   f'scale({scale:.5f} {-scale:.5f}) translate({-w / 2:.1f} 0)" d="{path}"/>')
    return "\n".join(out)


def shield(color_gold, color_inner):
    """The KF shield from the website logo, in flat print colours."""
    src = (LOGOS / "logo-mark.svg").read_text(encoding="utf-8")
    body = re.search(r"</defs>(.*)</svg>", src, re.S).group(1)
    body = body.replace('fill="url(#g)"', f'fill="{color_gold}"').replace('fill="#462461"', f'fill="{color_inner}"')
    return body


def star(cx, cy, r, color):
    pts = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.38
        pts.append(f"{cx + rr * math.cos(a):.2f},{cy + rr * math.sin(a):.2f}")
    return f'<polygon fill="{color}" points="{" ".join(pts)}"/>'


def back_badge(scheme, emblem=True):
    s = SCHEMES[scheme]
    ink = s["ink"]
    parts = [
        f'<circle r="470" fill="none" stroke="{ink}" stroke-width="16"/>',
        f'<circle r="446" fill="none" stroke="{ink}" stroke-width="4"/>',
        f'<circle r="318" fill="none" stroke="{ink}" stroke-width="4"/>',
        f'<circle r="296" fill="none" stroke="{ink}" stroke-width="12"/>',
        arc_text(TOP_TEXT, 382, 82, 9, False, ink),
        arc_text(BOTTOM_TEXT, 382, 70, 6, True, ink),
        star(-382, 0, 22, s["accent"]),
        star(382, 0, 22, s["accent"]),
    ]
    if emblem:
        # shield (120x132 artwork) centred inside the inner ring
        k = 3.0
        parts.append(f'<g transform="translate({-60 * k:.1f} {-66 * k:.1f}) scale({k})">{shield(GOLD, s["shield_inner"])}</g>')
    inner = "\n".join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-500 -500 1000 1000" width="1000" height="1000">\n'
            f'<title>KF 4Fortken T-shirt back: {TOP_TEXT} / {BOTTOM_TEXT}</title>\n{inner}\n</svg>\n')


def front_logo(scheme):
    """Full logo (shield + wordmark) in flat colours for the chest."""
    name = "logo-light.svg" if scheme == "dark-shirt" else "logo.svg"
    src = (LOGOS / name).read_text(encoding="utf-8")
    src = re.sub(r"<defs>.*?</defs>", "", src, flags=re.S).replace('fill="url(#g)"', f'fill="{GOLD}"')
    return src


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for scheme in SCHEMES:
        (OUT / f"back-badge-{scheme}.svg").write_text(back_badge(scheme), encoding="utf-8")
        (OUT / f"back-badge-text-only-{scheme}.svg").write_text(back_badge(scheme, emblem=False), encoding="utf-8")
        (OUT / f"front-logo-{scheme}.svg").write_text(front_logo(scheme), encoding="utf-8")
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))
