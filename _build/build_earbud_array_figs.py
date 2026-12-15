# -*- coding: utf-8 -*-
"""耳机摄像头听觉辅助：阵列层配图（2026-12-11）。

输出：
  figures/fig_earbud_arr_steer.png     单耳 2 麦 vs 两耳组阵：波束能不能偏向侧面（俯视示意 + 一阶差分公式）
  figures/fig_earbud_arr_evidence.png  论文证据：麦数 / 位置与 SNR 提升（Corey 2019 图 7 读图）；单耳麦间距与低频代价（公式）
只画论文原文数字和教材公式，没有新跑仿真。
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Wedge, Polygon, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")

C_SINGLE = "#2E86AB"   # 单耳
C_BIN = "#134074"      # 两耳组阵
C_TARGET = "#C0392B"   # 目标说话人
C_INTF = "#7F8C8D"     # 干扰
C_CAM = "#F18F01"      # 摄像头视场
SOUND_C = 343.0


def set_font():
    for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


def _head(ax, mics_left, mics_right, mic_color):
    ax.add_patch(Circle((0, 0), 1.0, fc="#F4F6F7", ec="#566573", lw=1.2, zorder=2))
    ax.add_patch(Polygon([[-0.15, 0.97], [0.15, 0.97], [0, 1.22]], closed=True,
                         fc="#F4F6F7", ec="#566573", lw=1.2, zorder=2))
    for side, n in ((-1, mics_left), (1, mics_right)):
        ax.add_patch(Circle((side * 1.05, 0), 0.13, fc="#D5DBDB", ec="#566573", lw=1, zorder=3))
        ys = [0.0] if n == 1 else [0.12, -0.12]
        for yy in ys[:n]:
            ax.plot(side * 1.13, yy, "o", ms=5, color=mic_color, zorder=4)


def _talker(ax, az_deg, r, color, label, ha="center"):
    """az_deg：0° 正前方，正值向左。"""
    th = np.radians(90 + az_deg)
    x, y = r * np.cos(th), r * np.sin(th)
    ax.plot(x, y, "o", ms=13, color=color, zorder=5)
    ax.text(x, y + 0.33, label, ha=ha, va="bottom", fontsize=8.5, color=color, zorder=6)
    return x, y


def _first_order(theta, a):
    return a + (1 - a) * np.cos(theta)


def fig_steer():
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.0), dpi=200)
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_xlim(-3.4, 3.4)
        ax.set_ylim(-2.6, 3.7)
        ax.axis("off")

    # ---------- ① 单耳 2 麦 ----------
    ax = axes[0]
    _head(ax, 2, 0, C_SINGLE)
    th = np.linspace(0, 2 * np.pi, 361)
    cx, cy = -1.13, 0.0
    for a, ls, lab in ((0.5, "-", "心形：零点朝后"), (1 / 3, "--", "零点移到 120°")):
        r = np.abs(_first_order(th, a)) * 1.9
        # θ 从麦轴（正前方）量起；画在左耳处
        ax.plot(cx + r * np.sin(th), cy + r * np.cos(th), ls, color=C_SINGLE, lw=1.6, label=lab, zorder=3)
    _talker(ax, 60, 2.7, C_TARGET, "左 60°：目标")
    _talker(ax, -60, 2.7, C_INTF, "右 60°：干扰")
    ax.text(0, -1.55, "两麦相距 1–1.5 cm，波束关于麦轴对称：\n主瓣只能在麦轴上（前或后），\n左 60° 与右 60° 的响应完全相同",
            ha="center", va="top", fontsize=9)
    ax.legend(loc="upper left", fontsize=8, frameon=False, bbox_to_anchor=(0.0, 0.93))
    ax.set_title("① 单只耳机 2 麦：只能调前后，甩不到侧面", fontsize=11, fontweight="bold", color=C_SINGLE)

    # ---------- ② 两耳组阵 ----------
    ax = axes[1]
    _head(ax, 2, 2, C_BIN)
    ax.add_patch(FancyArrowPatch((-0.95, -0.35), (0.95, -0.35), arrowstyle="<->", mutation_scale=10,
                                 color="#566573", lw=1, ls="--", zorder=3))
    ax.text(0, -1.2, "耳间链路：传 1 路原始麦信号", ha="center", fontsize=8, color="#566573", zorder=4)
    ax.add_patch(Wedge((0, 0), 2.6, 90 + 60 - 14, 90 + 60 + 14, fc=C_BIN, alpha=0.22, ec=C_BIN, lw=1, zorder=1))
    _talker(ax, 60, 2.7, C_TARGET, "左 60°：目标")
    for az, lab in ((0, "正前方：干扰"), (-35, "右 35°：干扰")):
        x, y = _talker(ax, az, 2.7, C_INTF, lab)
        ax.plot(x, y - 0.55, "x", ms=10, mew=2.2, color=C_TARGET, zorder=6)
    ax.text(0, -1.6, "两耳相距约 17.5 cm，可指向水平任意方向：\n≤ 1 kHz 用两耳相位差，> 1 kHz 用头影（近侧耳）\n4 麦最多同时压 3 个干扰（× 为零点）",
            ha="center", va="top", fontsize=9)
    ax.set_title("② 两耳 4 麦组阵：能转向侧面", fontsize=11, fontweight="bold", color=C_BIN)

    # ---------- ③ 本方案需要的转向范围 ----------
    ax = axes[2]
    _head(ax, 2, 2, C_BIN)
    ax.add_patch(Wedge((0, 0), 3.0, 90 - 40, 90 + 40, fc=C_CAM, alpha=0.18, ec=C_CAM, lw=1, zorder=1))
    ax.text(0, 3.08, "摄像头水平视场约 80°（±40°）", ha="center", va="bottom", fontsize=8.5, color=C_CAM)
    ax.add_patch(Wedge((0, 0), 2.4, 90 - 12, 90 + 12, fc=C_SINGLE, alpha=0.35, ec=C_SINGLE, lw=1, zorder=2))
    for s in (-1, 1):
        t = np.radians(90 + s * 45)
        ax.plot([0, 2.4 * np.cos(t)], [0, 2.4 * np.sin(t)], ":", color=C_SINGLE, lw=1.4, zorder=2)
    ax.text(-2.35, 1.95, "±45°", fontsize=8.5, color=C_SINGLE)
    ax.text(0.45, 2.45, "固定朝前的窄波束", fontsize=8.5, color=C_SINGLE)
    _talker(ax, 35, 2.5, C_TARGET, "摄像头选中：左 35°")
    ax.text(0, -1.55, "固定朝前的双耳窄波束在 ±45° 已衰减约 30 dB\n（Westhausen 2024，仿真）：\n摄像头选中的人偏离正前方时，波束必须跟着转",
            ha="center", va="top", fontsize=9)
    ax.set_title("③ 本方案要转多少：覆盖摄像头视场 ±40°", fontsize=11, fontweight="bold", color=C_TARGET)

    fig.text(0.01, 0.015, "俯视示意，不按比例。① 的波束形状按一阶差分公式 a + (1 − a)cosθ 计算（自由场、不含头部）；"
             "② 的频段划分取自 Chatlani 等（EUSIPCO 2010）；③ 的视场为本方案设计值。",
             fontsize=7.5, color="#555555")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    out = os.path.join(FIG_DIR, "fig_earbud_arr_steer.png")
    fig.savefig(out)
    plt.close(fig)
    return out


# Corey, Tsuda, Singer, ICASSP 2019（arXiv 1903.02094）图 7：MVDR，目标 + 5 个干扰，100 次；中位数读图约值
COREY = [
    ("只用两耳（2 麦）", 2, 4.0, C_SINGLE),
    ("耳后助听器外壳（6 麦）", 6, 8.0, C_BIN),
    ("眼镜（16 麦）", 16, 11.5, "#7F8C8D"),
    ("头部与颈部（32 麦）", 32, 14.0, "#7F8C8D"),
    ("躯干（18 麦）", 18, 15.0, "#7F8C8D"),
    ("上半身（64 麦）", 64, 16.5, "#7F8C8D"),
    ("全身（80 麦）", 80, 17.5, "#7F8C8D"),
]

# 单耳麦间距的参照点（论文 / 本方案）
SPACING_REF = [
    ("LOCATA 助听器 9 mm", 9.0, (-70, -34)),
    ("助听器常见 10 mm", 10.0, (6, -30)),
    ("Hearpiece 12.5 mm", 12.5, (6, -30)),
    ("本方案 15 mm", 15.0, (6, -30)),
]


def fig_evidence():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.15, 1]})

    rows = COREY[::-1]
    y = np.arange(len(rows))
    ax1.barh(y, [r[2] for r in rows], color=[r[3] for r in rows], height=0.62)
    for yi, r in zip(y, rows):
        ax1.text(r[2] + 0.3, yi, f"约 {r[2]:g} dB", va="center", fontsize=9)
    ax1.set_yticks(y)
    ax1.set_yticklabels([r[0] for r in rows], fontsize=9.5)
    ax1.set_xlim(0, 21)
    ax1.set_xlabel("SNR 提升中位数（dB，读图约值）", fontsize=10)
    for s in ["top", "right"]:
        ax1.spines[s].set_visible(False)
    ax1.grid(axis="x", color="#E0E0E0", lw=0.6)
    ax1.set_axisbelow(True)
    ax1.set_title("6 个人同时说时，头上的麦越多压得越多\n（Corey 等 ICASSP 2019，真人实测冲激响应 + MVDR）",
                  fontsize=10.5, fontweight="bold")
    ax1.text(0.98, 0.97, "目标 + 5 个干扰随机分布在 24 个方向\n前几个麦每多 1 个可多压 1 个干扰",
             transform=ax1.transAxes, ha="right", va="top", fontsize=8.5, color="#555555")

    d_mm = np.linspace(5, 25, 200)
    for f, ls in ((200, "--"), (500, "-"), (1000, ":")):
        resp = 20 * np.log10(2 * np.sin(2 * np.pi * f * d_mm / 1000 / SOUND_C))
        ax2.plot(d_mm, resp, ls, color=C_SINGLE, lw=1.8, label=f"{f} Hz")
    for name, d, off in SPACING_REF:
        r500 = 20 * np.log10(2 * np.sin(2 * np.pi * 500 * d / 1000 / SOUND_C))
        ax2.plot(d, r500, "o", color=C_TARGET if "本方案" in name else C_BIN, ms=6, zorder=5)
        ax2.annotate(f"{name}\n{r500:.1f} dB", (d, r500), textcoords="offset points", xytext=off,
                     fontsize=8, color=C_TARGET if "本方案" in name else C_BIN)
    ax2.axhline(0, color="#999999", lw=0.8)
    ax2.set_xlabel("单只耳机上两麦间距（mm）", fontsize=10)
    ax2.set_ylabel("心形波束正前方响应，相对单个全向麦（dB）", fontsize=9.5)
    ax2.set_ylim(-26, 2)
    ax2.legend(fontsize=9, frameon=False, loc="lower right")
    for s in ["top", "right"]:
        ax2.spines[s].set_visible(False)
    ax2.grid(color="#EEEEEE", lw=0.6)
    ax2.set_title("单耳两麦越近，低频越弱，补回来就放大底噪\n（一阶差分公式 2·sin(πfd/c)，自由场）",
                  fontsize=10.5, fontweight="bold")

    fig.text(0.01, 0.015, "左图数字从原文图 7 箱线图读出，约 ±0.5 dB；右图为教材公式计算。",
             fontsize=7.5, color="#555555")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    out = os.path.join(FIG_DIR, "fig_earbud_arr_evidence.png")
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    set_font()
    os.makedirs(FIG_DIR, exist_ok=True)
    for p in (fig_steer(), fig_evidence()):
        print("wrote", p)
