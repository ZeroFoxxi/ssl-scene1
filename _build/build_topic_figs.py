"""麦克风专题文档正文用的两张图：
1. fig_spacing_principle.png：麦对间距与角度误差（几何计算）
2. fig_earbud_demo_routes.png：耳机快速 demo 三条路线
输出到 figures/。"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
NAVY, ORANGE, GREY, LIGHT = "#134074", "#E08A2E", "#9AA5B1", "#EAF2F8"

C = 343.0
FS = 16000
SPACINGS = [1.5, 3.5, 7.0, 17.5]          # cm
LABELS = ["1.5 cm\n单只耳机", "3.5 cm\n线阵相邻麦", "7 cm", "17.5 cm\n线阵两端"]


def one_sample_deg(d_cm):
    x = C / FS / (d_cm / 100)
    return None if x >= 1 else math.degrees(math.asin(x))


def one_mm_deg(d_cm):
    return math.degrees(0.1 / d_cm)


def fig_spacing():
    s = [one_sample_deg(d) for d in SPACINGS]
    m = [one_mm_deg(d) for d in SPACINGS]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    cols = [ORANGE, ORANGE, GREY, NAVY]

    ax = axes[0]
    vals = [v if v is not None else 0 for v in s]
    bars = ax.bar(range(4), vals, color=cols, width=0.6)
    for i, v in enumerate(s):
        txt = "不到 1 个采样点\n测不出方位" if v is None else f"{v:.1f}°"
        ax.text(i, (v or 0) + 1.5, txt, ha="center", va="bottom", fontsize=10,
                color="#B03A2E" if v is None else "black", fontweight="bold")
    ax.set_title("时间差差 1 个采样点（16 kHz），正前方换算的角度误差", fontsize=11)
    ax.set_ylim(0, 50)

    ax = axes[1]
    ax.bar(range(4), m, color=cols, width=0.6)
    for i, v in enumerate(m):
        ax.text(i, v + 0.1, f"{v:.1f}°", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_title("一个麦克风偏 1 mm，这对麦在正前方的角度误差", fontsize=11)
    ax.set_ylim(0, 5)

    for ax in axes:
        ax.set_xticks(range(4))
        ax.set_xticklabels(LABELS, fontsize=9.5)
        ax.set_ylabel("角度误差（°）", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#E5E5E5")
        ax.set_axisbelow(True)
    fig.text(0.01, 0.01, "几何计算：τ = d·sinθ / c，c = 343 m/s；60° 方向的误差约为正前方的 2 倍。"
             "间距越短，同样的误差换算出的角度越大。", fontsize=9, color="#555555")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "fig_spacing_principle.png", dpi=200)
    plt.close(fig)
    return s, m


ROUTES = [
    ("A  离线实录（先做）", NAVY, [
        ("硬件", "不需要"),
        ("数据", "LOCATA 助听器公开实录，\n带方位真值"),
        ("能证明", "真实头部、真实房间下的误差；\n与公开结果 7.2–11.8° 直接对比"),
        ("证明不了", "多人干扰、摄像头融合"),
    ]),
    ("B  实时演示（需要现场时）", "#2A9D8F", [
        ("硬件", "一对有线双耳麦 + 电脑\n（可加 USB 摄像头）"),
        ("数据", "现场采集，没有真值"),
        ("能证明", "实时性和现场效果"),
        ("证明不了", "无线两耳同步（≤ 50 µs）、精度"),
    ]),
    ("C  体验参照（不作主线）", GREY, [
        ("硬件", "同 B"),
        ("数据", "Look Once to Hear\n开源代码与数据"),
        ("能证明", "“看向谁就听清谁”的体验"),
        ("证明不了", "不输出方位；204 万参数，\n远超耳机芯片"),
    ]),
]


def fig_routes():
    fig, ax = plt.subplots(figsize=(11, 3.3))
    ax.set_xlim(-0.2, 33.2)
    ax.set_ylim(0.3, 10.5)
    ax.axis("off")
    w, gap = 10, 1.5
    for k, (title, col, rows) in enumerate(ROUTES):
        x0 = k * (w + gap)
        ax.add_patch(FancyBboxPatch((x0, 0.5), w, 9.9, boxstyle="round,pad=0,rounding_size=0.4",
                                    fc="white", ec=col, lw=1.8))
        ax.add_patch(FancyBboxPatch((x0, 8.9), w, 1.5, boxstyle="round,pad=0,rounding_size=0.4",
                                    fc=col, ec=col))
        ax.text(x0 + w / 2, 9.65, title, ha="center", va="center", color="white",
                fontsize=12, fontweight="bold")
        y = 8.3
        for lab, txt in rows:
            lc = "#B03A2E" if lab == "证明不了" else col if col != GREY else "#5A6570"
            ax.text(x0 + 0.4, y + 0.05, lab, ha="left", va="top", fontsize=10, fontweight="bold", color=lc)
            ax.text(x0 + 2.6, y, txt, ha="left", va="top", fontsize=10, color="#222222", linespacing=1.35)
            y -= 2.15 if "\n" in txt else 1.45
    ax.add_patch(FancyArrowPatch((w + 0.1, 5.0), (w + gap - 0.1, 5.0), arrowstyle="-|>",
                                 mutation_scale=18, color=NAVY, lw=2))
    fig.tight_layout()
    fig.savefig(OUT / "fig_earbud_demo_routes.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    s, m = fig_spacing()
    print("1 sample:", s)
    print("1 mm:", m)
    fig_routes()
