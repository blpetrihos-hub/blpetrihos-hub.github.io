"""Draw the picture shown when the link is shared (1200 x 630), in the site's colours.

    python site/make_card.py     # needs Pillow; writes site/card.png, which build.py copies into assets/

The two curves are the starting values of Figure 2: an illustration, not data.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BG, NAVY, OCHRE, INK, MUTED, RULE = "#fbfaf7", "#1f3a5f", "#a5741a", "#1c2430", "#5b6573", "#e2dfd6"
BLUE, ORANGE = "#257de0", "#f47230"


def font(names, size):
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


SERIF_B = ["/usr/share/fonts/X11/Type1/c0632bt_.pfb", "C:/Windows/Fonts/sitkab.ttc",
           "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"]  # Charter Bold first
SANS = ["/usr/share/fonts/opentype/inter/Inter-Medium.otf", "/usr/share/fonts/truetype/macos/Inter-Medium.ttf",
        "C:/Windows/Fonts/segoeui.ttf", "DejaVuSans.ttf"]
SANS_B = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/macos/Inter-Bold.ttf",
          "C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf"]


def adoption(t, start, span):
    """Logistic adoption curve: 10 percent at `start`, 90 percent `span` years later."""
    return 1 / (1 + math.exp(-(math.log(81) / span) * (t - start - span / 2)))


S = 2  # draw at twice the size, then scale down, for clean edges
im = Image.new("RGB", (1200 * S, 630 * S), BG)
d = ImageDraw.Draw(im)
title = font(SERIF_B, 72 * S)
d.text((72 * S, 60 * S), "RESEARCH GUIDE", font=font(SANS_B, 19 * S), fill=OCHRE)
d.text((72 * S, 96 * S), "Techno Economic", font=title, fill=NAVY)
d.text((72 * S, 180 * S), "Diffusion", font=title, fill=NAVY)
d.text((72 * S, 290 * S), "How technology spreads through an economy and becomes national power",
       font=font(SANS, 25 * S), fill=INK)

# The two curves of Figure 2 at their starting values, without axes
x0, x1, y0, y1 = 72 * S, 1128 * S, 560 * S, 372 * S
YEARS, STEPS = 60, 240
d.line([(x0, y0), (x1, y0)], fill=RULE, width=1 * S)
small = font(SANS, 17 * S)
for colour, start, span in ((BLUE, 0, 50), (ORANGE, 10, 20)):
    pts = [(x0 + (x1 - x0) * i / STEPS, y0 - (y0 - y1) * adoption(YEARS * i / STEPS, start, span)) for i in range(STEPS + 1)]
    d.line(pts, fill=colour, width=3 * S, joint="curve")
    ex, ey = pts[-1]
    d.ellipse([ex - 7 * S, ey - 7 * S, ex + 7 * S, ey + 7 * S], fill=colour, outline=BG, width=2 * S)
d.text((x1 - 18 * S, y1 - 12 * S), "Starts late, adopts fast", font=small, fill=ORANGE, anchor="rs")
d.text((x1 - 18 * S, y1 + 88 * S), "Starts first, adopts slowly", font=small, fill=BLUE, anchor="rs")
d.text((x0, y0 + 12 * S), "Share of the economy using a new technology, over time. An illustration, not data.", font=small, fill=MUTED)
im.resize((1200, 630), Image.LANCZOS).save(ROOT / "site" / "card.png")
print("wrote site/card.png")
