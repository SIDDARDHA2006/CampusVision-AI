"""Draw a simple campus sketch for testing: python scripts/make_sample_sketch.py [out.png] [dashed]
Buildings, a road, a pedestrian path and trees, drawn as rough pencil-like lines.
Add the word dashed as the second argument to draw the road centre line as dashes.
Add chunky instead for a wider road with long, thick dashes (easier for the model to read)."""
import random
import sys

from PIL import Image, ImageDraw

random.seed(7)
W, H = 900, 600
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)


MODE = sys.argv[2] if len(sys.argv) > 2 else ""
CHUNKY = MODE == "chunky"
DASHED = MODE in ("dashed", "chunky")


def wobbly(points, width=3, color=(40, 40, 40)):
    pts = [(x + random.randint(-2, 2), y + random.randint(-2, 2)) for x, y in points]
    d.line(pts, fill=color, width=width, joint="curve")


def box(x0, y0, x1, y1):
    wobbly([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])


box(80, 120, 380, 300)            # main academic block
for x in range(110, 360, 50):     # windows
    box(x, 150, x + 30, 190)
    box(x, 220, x + 30, 260)
box(80, 100, 380, 120)            # roof strip
box(500, 160, 800, 300)           # library
wobbly([(500, 160), (650, 110), (800, 160)])   # pitched roof
box(620, 230, 680, 300)           # entrance
wobbly([(0, 400), (900, 380)])    # road edges
wobbly([(0, 500 if CHUNKY else 470), (900, 480 if CHUNKY else 450)])
wobbly([(0, 450 if CHUNKY else 435), (900, 430 if CHUNKY else 415)], width=1, color=(255, 255, 255) if DASHED else (40, 40, 40))
wobbly([(230, 300), (250, 350), (300, 380)])   # pathways to road
wobbly([(650, 300), (640, 350), (600, 380)])
for cx in (430, 460, 440, 130, 850):           # trees
    d.ellipse((cx - 22, 300 - 40 + (cx % 3) * 4, cx + 22, 300 + 4), outline=(40, 40, 40), width=3)
    d.line((cx, 300 + 4, cx, 330), fill=(40, 40, 40), width=3)

if DASHED:
    base, length, step, thick = (450, 60, 120, 7) if CHUNKY else (435, 30, 60, 3)
    for x in range(10, 880, step):
        y = base - 20 * x / 900
        d.line((x, y, x + length, y - 20 * length / 900), fill=(40, 40, 40), width=thick)

out = sys.argv[1] if len(sys.argv) > 1 else "dataset/raw/sample_campus_sketch.png"
img.save(out)
print("Saved", out)
