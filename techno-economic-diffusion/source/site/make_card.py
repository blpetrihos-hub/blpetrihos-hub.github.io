"""Draw the picture shown when the link is shared (1200 x 630), in the site's colours.

    python site/make_card.py     # needs Pillow; writes site/card.png, which build.py copies into assets/

The panel on the right is the hero illustration. The two curves are the starting values of
Figure 2: an illustration with invented numbers.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BG, NAVY, OCHRE, INK, MUTED, RULE = "#fbfaf7", "#1f3a5f", "#a5741a", "#1c2430", "#5b6573", "#e2dfd6"
BLUE, ORANGE = "#257de0", "#f47230"
CREAM, CARD_EDGE = "#f6f1e6", "#e4dccb"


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

emblem_path = ROOT / "site" / "img" / "emblem-ted.jpg"
if emblem_path.exists():
    emblem = Image.open(emblem_path).convert("RGB").resize((112 * S, 112 * S), Image.LANCZOS)
    mask = Image.new("L", emblem.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, emblem.size[0] - 1, emblem.size[1] - 1), radius=18 * S, fill=255)
    im.paste(emblem, (64 * S, 46 * S), mask)
    d.rounded_rectangle((64 * S, 46 * S, 176 * S, 158 * S), radius=18 * S, outline=CARD_EDGE, width=2 * S)

# Keep the title clear of the illustration, whatever serif the machine has.
title_x, art_left, gap = 196, 708, 22
title_size = 52
title = font(SERIF_B, title_size * S)
while title_size > 36 and title_x + title.getlength("Techno Economic") / S > art_left - gap:
    title_size -= 1
    title = font(SERIF_B, title_size * S)
d.text((title_x * S, 52 * S), "RESEARCH GUIDE  ·  T-ED", font=font(SANS_B, 18 * S), fill=OCHRE)
d.text((title_x * S, 82 * S), "Techno Economic", font=title, fill=NAVY)
d.text((title_x * S, 82 * S + title_size * S + 8 * S), "Diffusion", font=title, fill=NAVY)
d.text((64 * S, 246 * S), "How technology spreads through an economy", font=font(SANS, 23 * S), fill=INK)
d.text((64 * S, 278 * S), "and becomes national power", font=font(SANS, 23 * S), fill=INK)

# Hero illustration, kept at its own proportions on the warm card used by the page.
hero_path = ROOT / "site" / "img" / "hero-diffusion.jpg"
art_w, art_h = 412, 232
card = (art_left * S, 86 * S, (art_left + art_w + 24) * S, 392 * S)
d.rounded_rectangle(card, radius=16 * S, fill=CREAM, outline=CARD_EDGE, width=2 * S)
if hero_path.exists():
    art = Image.open(hero_path).convert("RGB").resize((art_w * S, art_h * S), Image.LANCZOS)
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, art.size[0] - 1, art.size[1] - 1), radius=10 * S, fill=255)
    im.paste(art, ((art_left + 12) * S, 98 * S), mask)
d.text(((art_left + 12 + art_w / 2) * S, 364 * S), "Illustration", font=font(SANS, 16 * S), fill=MUTED, anchor="mm")

# The two curves of Figure 2 at their starting values, without axes.
x0, x1, y0, y1 = 64 * S, 1144 * S, 548 * S, 456 * S
YEARS, STEPS = 60, 240
d.line([(x0, y0), (x1, y0)], fill=RULE, width=1 * S)
small = font(SANS, 16 * S)
ends = []
for colour, start, span in ((BLUE, 0, 50), (ORANGE, 10, 20)):
    pts = [(x0 + (x1 - x0) * i / STEPS, y0 - (y0 - y1) * adoption(YEARS * i / STEPS, start, span)) for i in range(STEPS + 1)]
    d.line(pts, fill=colour, width=3 * S, joint="curve")
    ends.append(pts[-1])
    ex, ey = pts[-1]
    d.ellipse([ex - 6 * S, ey - 6 * S, ex + 6 * S, ey + 6 * S], fill=colour, outline=BG, width=2 * S)
# Labels sit in a legend under the axis, so they never cross the curves.
legend_y = y0 + 22 * S
d.line([(x0, legend_y), (x0 + 22 * S, legend_y)], fill=BLUE, width=3 * S)
d.text((x0 + 30 * S, legend_y), "Starts first, adopts slowly", font=small, fill=BLUE, anchor="lm")
d.line([(x0 + 280 * S, legend_y), (x0 + 302 * S, legend_y)], fill=ORANGE, width=3 * S)
d.text((x0 + 310 * S, legend_y), "Starts late, adopts fast", font=small, fill=ORANGE, anchor="lm")
d.text((x0, y0 + 46 * S), "Share of the economy using a new technology, over time. An illustration with invented numbers.", font=small, fill=MUTED)

im.resize((1200, 630), Image.LANCZOS).save(ROOT / "site" / "card.png", optimize=True)
print("wrote site/card.png")
