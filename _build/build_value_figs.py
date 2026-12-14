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


# ---------------------------------------------------------------- 图 2：换人后多久切镜头
# 华为 VPT300：安装调测指南（Issue 04，ManualsLib 托管，12-14 读到原文第 31 页），高 / 中（默认）/ 低灵敏度。
# Logitech：RightSight 2 官方说明，说话人检测三档、只框新发言人三档。
# Owl：厂商称约 3 s 内（竞品详表来源 O1）。
SWITCH = [
    ("华为 VPT300 摄像机\n切到发言人特写", [(3, 5, "高"), (5, 8, "中（默认）"), (10, 20, "低")], "#134074"),
    ("Logitech Rally Bar\n对新发言人作出反应", [(2, 4, ""), (4, 5, "默认"), (5, 7, "")], "#2E86AB"),
    ("Logitech Rally Bar\n画面只留新发言人", [(10, 20, ""), (20, 25, "默认"), (25, 30, "")], "#2E86AB"),
    ("Owl Labs Meeting Owl 3\n切换发言人", [(0, 3, "约 3 s 内")], "#F18F01"),
]
OUT_SW = os.path.join(ROOT, "figures", "fig_value_switch_time.png")


def fig_switch():
    fig, ax = plt.subplots(figsize=(8.5, 3.9))
    ax.axvspan(0, 1, color="#C0392B", alpha=0.12, zorder=0)
    ax.text(1.2, -0.45, "← 浅红：我们给定位定的目标 ≤1 s（判断）", ha="left", va="center", fontsize=8.5, color="#C0392B")
    for i, (name, segs, c) in enumerate(SWITCH[::-1]):
        for k, (a, b, lab) in enumerate(segs):
            alpha = 1.0 if ("默认" in lab or len(segs) == 1) else 0.45
            ax.barh(i, b - a, left=a, height=0.5, color=c, alpha=alpha, edgecolor="white")
            narrow = (b - a) < 2
            top = (f"{a}–{b} s" if a else f"≤{b} s") + (f"\n{lab}" if (narrow and lab) else "")
            ax.text((a + b) / 2, i + 0.3, top, ha="center", va="bottom", fontsize=7.5, color="#333333")
            if lab and not narrow:
                ax.text((a + b) / 2, i, lab, ha="center", va="center", fontsize=7.5, color="white" if alpha == 1.0 else "#134074")
    ax.set_yticks(range(len(SWITCH)))
    ax.set_yticklabels([s[0] for s in SWITCH[::-1]], fontsize=9)
    ax.set_xlim(0, 31)
    ax.set_ylim(-0.7, len(SWITCH) - 0.1)
    ax.set_xlabel("新发言人开口后的时间（s）；深色为默认档")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("竞品默认 4–8 s 才切到新发言人；定位要快一个量级，留时间给去抖和转镜头", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_SW, dpi=200)
    print("saved", OUT_SW)


# ---------------------------------------------------------------- 图 3：摄像头水平视角
# 数值取各厂商数据表；* 为数据表未注明水平还是对角。
FOV = [
    ("华为 IdeaHub S2*", 80, "中屏"),
    ("Yealink MeetingBoard*", 80, "中屏"),
    ("Yealink MeetingBoard Pro", 98.2, "中屏"),
    ("Surface Hub 3 摄像头", 136, "中屏"),
    ("Logitech Rally Bar（主摄）", 82.1, "视频条"),
    ("Poly Studio X52", 95, "视频条"),
    ("Yealink MeetingBar A40", 110, "视频条"),
    ("Logitech Rally Bar Mini", 113, "视频条"),
    ("Neat Bar 2", 113, "视频条"),
    ("Poly Studio X70（广角）", 120, "视频条"),
    ("Poly Studio X30*", 120, "视频条"),
    ("Jabra PanaCast 50", 180, "视频条"),
]
FOV_COLOR = {"中屏": "#134074", "视频条": "#2E86AB"}
OUT_FOV = os.path.join(ROOT, "figures", "fig_value_camera_fov.png")


def fig_fov():
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.axvspan(0, 120, color="#EAF2F8", zorder=0)
    ax.text(60, len(FOV) - 0.1, "精度考核区 ±60°（120°）", ha="center", va="bottom", fontsize=8.5, color="#134074")
    ax.axvline(180, color="#C0392B", lw=1.4, ls="--")
    ax.text(178, len(FOV) - 0.1, "麦克风覆盖前向 180°\n（华为 S2 / B2 / S1 规格）", ha="right", va="bottom", fontsize=8.5, color="#C0392B")
    for i, (name, v, cat) in enumerate(FOV[::-1]):
        ax.barh(i, v, height=0.6, color=FOV_COLOR[cat])
        ax.text(v + 1.5, i, f"{v:g}°", va="center", fontsize=8)
    ax.set_yticks(range(len(FOV)))
    ax.set_yticklabels([f[0] for f in FOV[::-1]], fontsize=8.5)
    ax.set_xlim(0, 195)
    ax.set_ylim(-0.6, len(FOV) + 0.9)
    ax.set_xlabel("摄像头水平视角（°）；* 数据表未注明水平还是对角")
    for cat, c in FOV_COLOR.items():
        ax.barh([-5], [0], color=c, label=cat)
    ax.legend(loc="center right", bbox_to_anchor=(0.88, 0.45), frameon=False, fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("摄像头视角多在 80–136°；定位覆盖前方 180°，精度重点放在 ±60°", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_FOV, dpi=200)
    print("saved", OUT_FOV)


if __name__ == "__main__":
    main()
    fig_switch()
    fig_fov()
