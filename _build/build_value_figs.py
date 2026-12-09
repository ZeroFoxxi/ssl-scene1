# -*- coding: utf-8 -*-
"""第 1 层“为什么做、价值”的配图：定位误差角换算成横向偏差，对照座位宽度。

横向偏差 = 距离 × tan(误差角)；座位宽度取 Neat 会议桌指南“每人 76–91 cm”的下限 0.76 m，
误差超过半个座位（0.38 m）就可能对到邻座。距离分布取我们会议室仿真：中位 2.7 m，5–95% 为 1.6–6.0 m。
输出 figures/fig_value_error_vs_seat.png
"""
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures", "fig_value_error_vs_seat.png")
SEAT = 0.76
HALF = SEAT / 2


def set_font():
    for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


def main():
    set_font()
    d = np.linspace(0.5, 7, 200)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.axvspan(1.6, 6.0, color="#EAF2F8", zorder=0)
    ax.axvline(2.7, color="#134074", lw=1, ls=":")
    ax.text(2.75, 1.32, "发言人距离中位 2.7 m\n（仿真会议室，浅色为 5–95%：1.6–6.0 m）", fontsize=8.5, color="#134074", va="top")
    for a, c in ((5, "#2E86AB"), (10, "#C0392B")):
        ax.plot(d, d * math.tan(math.radians(a)), color=c, lw=2.2, label=f"误差 ±{a}°")
        dmax = HALF / math.tan(math.radians(a))
        ax.plot([dmax], [HALF], "o", color=c)
        ax.annotate(f"{dmax:.1f} m 以外\n可能对到邻座", (dmax, HALF), xytext=((dmax - 1.35, HALF + 0.3) if a == 10 else (dmax + 0.25, HALF + 0.12)),
                    fontsize=8.5, color=c, arrowprops=dict(arrowstyle="-", color=c, lw=0.8))
    ax.axhline(HALF, color="#555555", lw=1, ls="--")
    ax.text(6.95, HALF + 0.02, "半个座位 0.38 m", ha="right", va="bottom", fontsize=8.5, color="#555555")
    ax.axhline(SEAT, color="#999999", lw=1, ls="--")
    ax.text(6.95, SEAT + 0.02, "一个座位 0.76 m（每人桌边宽度下限）", ha="right", va="bottom", fontsize=8.5, color="#777777")
    ax.set_xlim(0.5, 7)
    ax.set_ylim(0, 1.35)
    ax.set_xlabel("发言人离设备的距离（m）")
    ax.set_ylabel("方向误差造成的横向偏差（m）")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    ax.set_title("误差 10° 在 2.2 m 外就可能对到邻座；5° 可到 4.3 m", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT, dpi=200)
    print("saved", OUT)


if __name__ == "__main__":
    main()
