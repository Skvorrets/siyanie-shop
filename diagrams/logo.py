# Логотип «Сияние»: золотая звезда-блик в круге
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import math
fig, ax = plt.subplots(figsize=(2, 2), dpi=128)
ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.axis("off")
ax.add_patch(Circle((0, 0), 0.98, color="#3e3320"))
def star(cx, cy, r, color):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i + math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    ax.add_patch(Polygon(pts, color=color))
star(0, 0, 0.72, "#e3bd5f")
star(0.45, 0.45, 0.22, "#f4ecd9")
fig.savefig("../static/logo.png", transparent=True, bbox_inches="tight", pad_inches=0)
