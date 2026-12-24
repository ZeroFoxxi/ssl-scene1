"""声源定位训练说明的两张示意图（俯视）。用法：python _build/build_ssl_training_figs.py <输出目录>"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Ellipse, FancyBboxPatch, Polygon
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
NAVY, RED, GRAY, BLUE = "#134074", "#C8452D", "#6F7F8F", "#2F80C2"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def person(ax, x, y, c, text, dy=-0.62, r=0.24):
    ax.add_patch(Circle((x, y), r, color=c, zorder=4))
    ax.text(x, y + dy, text, ha="center", va="center", fontsize=12, color=c, zorder=5)


def base(w, h, xl, yl):
    f, ax = plt.subplots(figsize=(w, h)); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.axis("off"); return f, ax


# 耳机：头在中间，正前方朝上
f, ax = base(4.6, 3.7, (-3.4, 3.4), (-2.35, 3.1))
ax.add_patch(Ellipse((0, 0), 1.5, 1.75, fc="#EAF2F8", ec=NAVY, lw=2, zorder=3))
ax.add_patch(Polygon([(-0.14, 0.84), (0.14, 0.84), (0, 1.08)], fc=NAVY, zorder=3))
for s in (-1, 1):
    for y in (0.17, -0.17):
        ax.add_patch(Circle((s * 0.86, y), 0.095, color=NAVY, zorder=5))
ax.text(0, 0, "佩戴者", ha="center", va="center", fontsize=12, color=NAVY, zorder=5)
ax.annotate("每只耳朵 2 个麦克风", xy=(-0.95, -0.2), xytext=(-2.2, -1.75), ha="center", fontsize=12, color=NAVY, arrowprops=dict(arrowstyle="-", color=NAVY, lw=1))
ax.plot([0, 0], [1.1, 2.75], ls="--", color=GRAY, lw=1.2); ax.text(0, 2.9, "正前方", ha="center", fontsize=11, color="#5B6B7B")
tx, ty = 1.65, 2.05
ax.plot([0, tx], [0, ty], color=RED, lw=2, zorder=2); person(ax, tx, ty, RED, "刚开口的人", dy=0.48)
th = np.degrees(np.arctan2(ty, tx)); ax.add_patch(Arc((0, 0), 3.0, 3.0, theta1=th, theta2=90, color=RED, lw=1.8)); ax.text(0.72, 1.68, "?", fontsize=16, color=RED, ha="center", va="center", weight="bold")
person(ax, -2.5, 1.0, GRAY, "一直在说话的人"); person(ax, 2.6, -0.9, GRAY, "一直在说话的人")
f.savefig(out / "earbud.png", dpi=220, bbox_inches="tight", pad_inches=0.03)

# 会议：屏幕在上方，阵列朝下
f, ax = base(4.6, 3.7, (-3.4, 3.4), (-1.95, 2.85))
ax.add_patch(FancyBboxPatch((-1.7, 2.05), 3.4, 0.24, boxstyle="round,pad=0.02", fc="#EAF2F8", ec=NAVY, lw=1.8))
xs = (np.arange(6) - 2.5) * 0.3
for x in xs:
    ax.add_patch(Circle((x, 2.17), 0.085, color=NAVY, zorder=5))
ax.text(0, 2.62, "会议中屏：6 个麦克风排成一排", ha="center", fontsize=12, color=NAVY)
ax.add_patch(FancyBboxPatch((-0.95, -1.75), 1.9, 2.75, boxstyle="round,pad=0.05", fc="#F4F6F8", ec=GRAY, lw=1.4)); ax.text(0, -0.4, "会议桌", ha="center", va="center", fontsize=12, color="#5B6B7B")
for x, y in ((-1.55, -1.25), (1.55, 0.6), (-1.55, 0.6)):
    ax.add_patch(Circle((x, y), 0.24, color="#CBD4DD", zorder=4))
ax.add_patch(Circle((1.55, -1.25), 0.24, color="#CBD4DD", zorder=4))
for (x, y), c, t, ha, dx in (((1.55, -0.32), RED, "新开口\n的人", "left", 0.4), ((-1.55, -0.32), BLUE, "上一位\n（还在说）", "right", -0.4)):
    ax.plot([0, x], [2.05, y], color=c, lw=2, zorder=3); ax.add_patch(Circle((x, y), 0.26, color=c, zorder=5))
    ax.text(x + dx, y, t, ha=ha, va="center", fontsize=12, color=c, linespacing=1.3)
f.savefig(out / "meeting.png", dpi=220, bbox_inches="tight", pad_inches=0.03)
