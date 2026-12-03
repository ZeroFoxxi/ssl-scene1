"""学术界常用的麦克风阵列构型（俯视示意），供《会议中屏麦克风阵列与波束》学术页使用。
数字来自公开论文 / 数据集文档（见 PPT 备注）；图为示意，未按比例。
运行：python _build/make_academic_arrays_fig.py  →  figures/array_bf/fig_academic_arrays.png
"""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
REPO = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(REPO, "figures", "array_bf", "fig_academic_arrays.png")
TEAL, STEEL, GRAY, NAVY, INK = "#2A9D8F", "#5B8DB8", "#8C96A3", "#134074", "#2B2B2B"

PANELS = [
    ("桌面圆阵", "会议数据集最常见", TEAL, "ring8", "AMI：8 麦，半径 10 cm\nAliMeeting：8 麦，放桌上"),
    ("一圈 + 圆心", "会议数据集（7 通道）", TEAL, "ring6c", "LibriCSS、DiPCo、NOTSOFAR-1\n6 + 1 麦（DiPCo 半径 3.5 cm）"),
    ("线阵", "电视、家居", STEEL, "line", "电视（DICIT）：15 麦嵌套\n间距 4 / 8 / 16 / 32 cm\nCHiME-5（Kinect）：4 麦"),
    ("球阵 / 四面体", "三维定位（SELD）", GRAY, "sphere", "Eigenmike：32 麦，半径 4.2 cm\nDCASE 取其中 4 麦"),
    ("分布式", "手机、笔记本拼阵列", GRAY, "adhoc", "Project Denmark：7 台设备\n不同步，需先对齐"),
]


def draw(ax, kind, col):
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
    dot = dict(s=60, c=col, zorder=3, edgecolors="white", linewidths=0.8)
    if kind in ("ring8", "ring6c"):
        n = 8 if kind == "ring8" else 6
        ax.add_patch(Circle((0, 0), 0.9, fill=False, ec=col, lw=1, ls="--", alpha=0.6))
        t = 2 * np.pi * np.arange(n) / n
        ax.scatter(0.9 * np.cos(t), 0.9 * np.sin(t), **dot)
        if kind == "ring6c":
            ax.scatter([0], [0], **dot)
        # 人围坐
        for a in np.deg2rad(np.arange(0, 360, 60) + 30):
            ax.add_patch(Circle((1.2 * np.cos(a), 1.2 * np.sin(a)), 0.09, color=NAVY, alpha=0.55))
    elif kind == "line":
        x = np.array([-1.2, -0.85, -0.55, -0.35, -0.22, -0.13, -0.06, 0, 0.06, 0.13, 0.22, 0.35, 0.55, 0.85, 1.2])
        ax.add_patch(FancyBboxPatch((-1.25, 0.1), 2.5, 0.75, boxstyle="round,pad=0.02", fc="#E8EEF5", ec=STEEL, lw=1))
        ax.text(0, 0.47, "屏幕", ha="center", va="center", fontsize=10, color=STEEL)
        ax.scatter(x, np.zeros_like(x), **dict(dot, s=34))
        for xx in (-0.6, 0, 0.6):
            ax.add_patch(Circle((xx, -0.85), 0.09, color=NAVY, alpha=0.55))
    elif kind == "sphere":
        ax.add_patch(Circle((0, 0), 0.75, fc="#EEF0F2", ec=GRAY, lw=1))
        t = np.deg2rad([45, 135, 225, 315])
        ax.scatter(0.53 * np.cos(t), 0.53 * np.sin(t), **dot)
    elif kind == "adhoc":
        rng = np.random.default_rng(3)
        pts = np.array([[-0.9, 0.6], [-0.2, 0.95], [0.7, 0.7], [0.95, -0.2], [0.4, -0.9], [-0.5, -0.8], [-1.0, -0.1]])
        ax.add_patch(FancyBboxPatch((-0.65, -0.4), 1.3, 0.8, boxstyle="round,pad=0.05", fc="#F3F4F6", ec=GRAY, lw=1))
        ax.text(0, 0, "会议桌", ha="center", va="center", fontsize=9.5, color=GRAY)
        for (x, y) in pts:
            ax.add_patch(FancyBboxPatch((x - 0.08, y - 0.13), 0.16, 0.26, boxstyle="round,pad=0.02", fc=col, ec="white", lw=0.8, zorder=3))


def main():
    fig, axs = plt.subplots(1, 5, figsize=(13.0, 3.7), dpi=200)
    for ax, (t, sub, col, kind, cap) in zip(axs, PANELS):
        draw(ax, kind, col)
        ax.set_title(t, fontsize=14, fontweight="bold", color=col if col != GRAY else INK, pad=18)
        ax.text(0.5, 1.03, sub, transform=ax.transAxes, ha="center", fontsize=10, color="#5F6B78")
        ax.text(0.5, -0.06, cap, transform=ax.transAxes, ha="center", va="top", fontsize=10, color=INK, linespacing=1.4)
    fig.text(0.5, 0.005, "俯视示意，未按比例；蓝色圆点 = 说话人", ha="center", fontsize=9, color="#5F6B78")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.82, bottom=0.3, wspace=0.12)
    fig.savefig(OUT, facecolor="white")
    print("saved", OUT)


if __name__ == "__main__":
    main()
