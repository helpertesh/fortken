# T-shirt print files (KF 4Fortken)

Brand colours, flat (no gradients): gold `#D4AF5A`, purple `#462461`, white `#FFFFFF`.
Small accents in the shield: blue drop `#3BB4F0`, green leaf `#35B57A`.

| File | Use | Print size |
|---|---|---|
| `back-badge-dark-shirt.svg` / `-300dpi.png` | Back, on purple or other dark shirts | about 30 cm (12 in) wide |
| `back-badge-light-shirt.svg` / `-300dpi.png` | Back, on white or light shirts | about 30 cm (12 in) wide |
| `back-badge-text-only-*` | Same badge without the shield in the middle | as above |
| `front-logo-dark-shirt.svg` / `-300dpi.png` | Front left chest, dark shirts | about 10 cm (4 in) wide |
| `front-logo-light-shirt.svg` / `-300dpi.png` | Front left chest, light shirts | about 10 cm (4 in) wide |
| `mockup.png` | Preview only, not for printing | |

- The SVG files are vector: all lettering is converted to outlines, so they scale to any size and need no fonts.
  Printers who need PDF or AI can open the SVG in Illustrator/Inkscape and save it in that format.
- The PNGs are 300 dpi with transparent backgrounds.
- To change the wording, edit `TOP_TEXT` / `BOTTOM_TEXT` in `tools/make_tshirt.py` and run
  `python tools/make_tshirt.py brand/tshirt` (needs `fonttools`).
