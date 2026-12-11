"""Draw the picture shown when the link is shared (1200 x 630), in the site's colours.

    python site/make_card.py     # needs Pillow; writes site/card.png, which build.py copies into docs/
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
BG, NAVY, OCHRE, INK, MUTED, RULE, BLUE = "#fbfaf7", "#1f3a5f", "#a5741a", "#1c2430", "#5b6573", "#e2dfd6", "#257de0"


def font(names, size):
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


SERIF_B = ["/usr/share/fonts/X11/Type1/c0632bt_.pfb", "C:/Windows/Fonts/sitkab.ttc", "DejaVuSerif-Bold.ttf"]  # Charter Bold first
SANS = ["/usr/share/fonts/opentype/inter/Inter-Medium.otf", "C:/Windows/Fonts/segoeui.ttf", "DejaVuSans.ttf"]
SANS_B = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf"]

S = 2  # draw at twice the size, then scale down, for clean edges
im = Image.new("RGB", (1200 * S, 630 * S), BG)
d = ImageDraw.Draw(im)
title = font(SERIF_B, 78 * S)
d.text((72 * S, 64 * S), "RESEARCH BRIEF", font=font(SANS_B, 19 * S), fill=OCHRE)
d.text((72 * S, 104 * S), "Aid and Investment", font=title, fill=NAVY)
d.text((72 * S, 190 * S), "as Statecraft", font=title, fill=NAVY)
d.text((72 * S, 296 * S), "US foreign assistance and foreign direct investment, 1946–2026", font=font(SANS, 25 * S), fill=INK)

# The trend line from Figure 2, without axes
ys = [D["obl"][str(y)][1] for y in range(1946, 2026)]
x0, x1, y0, y1 = 72 * S, 1128 * S, 560 * S, 372 * S
top = 110000
pts = [(x0 + (x1 - x0) * i / (len(ys) - 1), y0 - (y0 - y1) * v / top) for i, v in enumerate(ys)]
d.polygon(pts + [(x1, y0), (x0, y0)], fill="#e6effa")
d.line(pts, fill=BLUE, width=3 * S, joint="curve")
d.line([(x0, y0), (x1, y0)], fill=RULE, width=1 * S)
ex, ey = pts[-1]
d.ellipse([ex - 7 * S, ey - 7 * S, ex + 7 * S, ey + 7 * S], fill=BLUE, outline=BG, width=2 * S)
small = font(SANS, 17 * S)
d.text((x0, y0 + 12 * S), "1946", font=small, fill=MUTED)
d.text((x1, y0 + 12 * S), "2025", font=small, fill=MUTED, anchor="ra")
d.text((x1 / 2 + x0 / 2, y0 + 12 * S), "Foreign assistance obligations, constant dollars", font=small, fill=MUTED, anchor="ma")
im.resize((1200, 630), Image.LANCZOS).save(ROOT / "site" / "card.png")
print("wrote site/card.png")
