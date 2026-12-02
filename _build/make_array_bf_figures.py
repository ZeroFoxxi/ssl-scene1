# -*- coding: utf-8 -*-
"""会议中屏阵列与波束方案 PPT 的示意图与图标（波束形状按 code/ssl_baseline/scripts/bf_array_geometry.py 的同一套公式计算）。
输出到 figures/array_bf/：
  icon_*.png                      彩色图标（Material Symbols，Apache 2.0，见 _build/icons）
  fig_views.png                   线阵 vs 环形：俯视（左右）与侧视（上下）的波束形状，标出空调、扬声器、说话人的方向
运行：python _build/make_array_bf_figures.py
"""
import os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.transforms import Affine2D
from svgpath2mpl import parse_path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ICONS = os.path.join(HERE, "icons")
OUT = os.path.join(REPO, "figures", "array_bf"); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(REPO, "code", "ssl_baseline", "scripts"))
import bf_array_geometry as G

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
NAVY, TEAL, AMBER, RED, GRAY = "#134074", "#2A9D8F", "#E9A23B", "#C0392B", "#8C96A3"


def icon(ax, name, x, y, size, color):
    d = re.search(r' d="([^"]+)"', open(os.path.join(ICONS, name + ".svg"), encoding="utf-8").read()).group(1)
    pth = parse_path(d).transformed(Affine2D().translate(-480, 480).scale(size / 960, -size / 960).translate(x, y))
    ax.add_patch(PathPatch(pth, color=color, lw=0))


def icons():
    for name, col in [("mic-fill", NAVY), ("mic-fill", TEAL), ("speaker-fill", RED), ("videocam-fill", NAVY), ("tv-fill", NAVY),
                      ("person-fill", GRAY), ("record_voice_over-fill", NAVY), ("record_voice_over-fill", TEAL)]:
        fig, ax = plt.subplots(figsize=(1.2, 1.2)); ax.set_xlim(-0.5, 0.5); ax.set_ylim(-0.5, 0.5); ax.axis("off")
        icon(ax, name, 0, 0, 1.0, col)
        fig.savefig(os.path.join(OUT, f"icon_{name.replace('-fill', '')}_{col[1:]}.png"), dpi=200, transparent=True, bbox_inches="tight", pad_inches=0)
        plt.close(fig)


def gain_dir(pos, w, f, az, el):
    u = np.array([np.sin(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.cos(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.sin(np.deg2rad(el))])
    return np.abs(w.conj() @ np.exp(2j * np.pi * f * (pos @ u) / G.C)) ** 2


def lobe_xy(gains, angles, floor_db=-20):
    g = 10 * np.log10(np.asarray(gains) / max(gains) + 1e-15)
    r = np.clip((g - floor_db) / -floor_db, 0, None)
    return r * np.cos(np.deg2rad(angles)), r * np.sin(np.deg2rad(angles))


def fig_views():
    arrs = [("6 麦线阵（沿屏幕，17.5 cm）", G.ARRAYS["6 麦线阵 17.5 cm"][1], NAVY), ("6 麦环形（水平，半径 5 cm）", G.ARRAYS["6 麦环形 r5 cm"][1], TEAL)]
    ang = np.arange(-90.0, 90.01, 0.5)
    fig, axs = plt.subplots(2, 2, figsize=(11.5, 7.2))
    for i, (nm, pos, col) in enumerate(arrs):
        for j, view in enumerate(("俯视：左右", "侧视：上下")):
            ax = axs[i, j]
            for f, lw, al in ((1000, 2.4, 1.0), (2000, 1.2, 0.5)):
                w = G.weights(pos, 0.0, f, "SD0")
                if view.startswith("俯视"):
                    g = [gain_dir(pos, w, f, a, 0.0) for a in ang]
                else:
                    g = [gain_dir(pos, w, f, 0.0, e) for e in ang]
                x, y = lobe_xy(g, ang)
                ax.fill(np.r_[0, x, 0], np.r_[0, y, 0], color=col, alpha=0.12 if f == 1000 else 0.0, lw=0)
                ax.plot(x, y, color=col, lw=lw, alpha=al, label=f"{f // 1000} kHz")
            for rad in (0.5, 1.0):
                t = np.deg2rad(ang); ax.plot(rad * np.cos(t), rad * np.sin(t), color="#D9D9D9", lw=0.7)
            ax.add_patch(Rectangle((-0.09, -1.05), 0.07, 2.1, color="#404040"))          # 屏幕 / 前墙
            if view.startswith("侧视"):
                icon(ax, "speaker-fill", 0.22, -0.86, 0.2, RED); ax.text(0.36, -0.88, "扬声器（屏幕下方）", fontsize=10, color=RED, va="center")
                ax.add_patch(Rectangle((0.75, 0.96), 0.3, 0.05, color=GRAY)); ax.text(0.9, 0.83, "吊顶空调", fontsize=10, color="#5F6B78", ha="center")
                icon(ax, "record_voice_over-fill", 1.12, -0.26, 0.22, NAVY); ax.text(1.27, -0.26, "说话人\n（略低）", fontsize=9.5, ha="left", va="center", color=NAVY)
                ax.text(-0.02, 1.12, "↑ 上", fontsize=10, color="#595959"); ax.text(-0.02, -1.2, "↓ 下", fontsize=10, color="#595959")
            else:
                icon(ax, "record_voice_over-fill", 1.12, 0.0, 0.22, NAVY); ax.text(1.27, 0.0, "说话人", fontsize=9.5, ha="left", va="center", color=NAVY)
                icon(ax, "person-fill", 0.8, 0.72, 0.2, GRAY); ax.text(0.8, 0.95, "旁边的人", fontsize=9.5, ha="center", color="#5F6B78")
            ax.set_xlim(-0.2, 1.75); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"{nm} · {view}", fontsize=11.5, color=col)
            if i == 0 and j == 0:
                ax.legend(loc="lower right", fontsize=8.5, frameon=False)
    fig.text(0.5, 0.015, "屏幕在左（深色竖条），房间在右；外圈 0 dB、内圈 −10 dB；稳健超指向（白噪声增益 ≥ 0 dB），指向正前方", ha="center", fontsize=9.5, color="#595959")
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "fig_views.png"), dpi=170); plt.close(fig)


if __name__ == "__main__":
    icons(); fig_views(); print("ok →", OUT)
