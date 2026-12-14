# -*- coding: utf-8 -*-
"""会议设备形态示意 + 中 / 大会议室覆盖示意（回答"视频条、360° 桌面长什么样""为什么大会议室另配吊顶麦"）。

1. fig_meeting_product_forms.png：四种会议设备的正视 / 侧视示意（尺寸按公开规格量级，位置为示意）。
2. fig_room_size_coverage.png：微软中会议室与大会议室俯视图，标出前墙设备到各座位的距离、
   微软"每人 2.3 m 内要有一个麦克风"的覆盖圈、吊顶阵列覆盖（Q-SYS 设计指南：单台 9 × 9 m）。
   另算混响半径 r_c = 0.057·sqrt(Q·V / RT60)（Q = 2，人嘴指向性），说明远处直达声比混响弱多少。
运行：python _build/build_scope_figs.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Ellipse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")
NAVY, MIC, SPK, GREY, LIGHT, SCREEN = "#134074", "#C0392B", "#555555", "#8E8E8E", "#DCE3EC", "#2B3A4A"


def set_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for n in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if n in have:
            plt.rcParams["font.sans-serif"] = [n]
            break
    plt.rcParams["axes.unicode_minus"] = False


def mics(ax, xs, y, r=0.012):
    for x in xs:
        ax.add_patch(Circle((x, y), r, color=MIC, zorder=5))


def cam(ax, x, y, w=0.06, h=0.035):
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, color=NAVY, zorder=5))


def spk(ax, x, y, w=0.08, h=0.03):
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, facecolor="white", edgecolor=SPK, hatch="////", lw=0.8, zorder=5))


def panel(ax, title, sub):
    ax.set_title(title, fontsize=12.5, fontweight="bold", loc="left")
    ax.text(0, -0.08, sub, transform=ax.transAxes, fontsize=9.3, va="top", color="#333333", linespacing=1.55)
    ax.set_aspect("equal")
    ax.axis("off")


def fig_forms():
    fig, axs = plt.subplots(2, 2, figsize=(13, 10.2))

    # (a) 会议中屏一体机：86 英寸约 1.90 × 1.07 m
    ax = axs[0, 0]
    W, H, y0 = 1.90, 1.07, 0.55
    ax.add_patch(FancyBboxPatch((0, y0), W, H + 0.07, boxstyle="round,pad=0,rounding_size=0.02", color="#1B2632"))
    ax.add_patch(Rectangle((0.03, y0 + 0.03), W - 0.06, H - 0.03, color="#3E5873"))
    cam(ax, W / 2, y0 + H + 0.035)
    mics(ax, W / 2 + np.array([-0.0875, -0.0525, -0.0175, 0.0175, 0.0525, 0.0875]) * 2.2, y0 + H + 0.035, 0.010)
    spk(ax, 0.45, y0 - 0.03, 0.30, 0.04)
    spk(ax, 1.45, y0 - 0.03, 0.30, 0.04)
    ax.plot([0.55, 0.45], [y0 - 0.05, 0.0], color=GREY, lw=3)
    ax.plot([1.35, 1.45], [y0 - 0.05, 0.0], color=GREY, lw=3)
    ax.annotate("摄像头 + 麦克风一排（上边框，居中）", (W / 2 + 0.2, y0 + H + 0.04), (1.05, y0 + H + 0.22), fontsize=9,
                arrowprops=dict(arrowstyle="-", color=GREY))
    ax.text(W / 2, y0 + H / 2, "65–86 英寸触屏", color="white", ha="center", va="center", fontsize=11)
    ax.text(0.95, y0 - 0.14, "扬声器（下方或两侧）", ha="center", fontsize=8.5, color=SPK)
    ax.set_xlim(-0.1, 2.0)
    ax.set_ylim(-0.05, 1.95)
    panel(ax, "① 会议中屏一体机（我们的产品形态）",
          "屏、摄像头、麦克风、扬声器、电脑做在一台里，挂墙或放移动支架。\n"
          "例：华为 IdeaHub S2（6 麦，65 / 75 / 86 英寸）、MAXHUB、视源。\n"
          "麦克风：4–24 个，横向一排为主，中位数 8。适合 6–12 人中型会议室。")

    # (b) 视频条：Rally Bar 约 0.91 × 0.16 m，装在电视下方
    ax = axs[0, 1]
    tvW, tvH, ty = 1.45, 0.82, 0.62
    ax.add_patch(Rectangle((0.03, ty), tvW, tvH, facecolor="#EEF1F5", edgecolor="#9AA6B5", lw=1.2))
    ax.text(0.03 + tvW / 2, ty + tvH / 2, "普通电视 / 显示器\n（另买）", ha="center", va="center", fontsize=10, color="#5A6675")
    bx, bw, bh, by = 0.03 + tvW / 2 - 0.455, 0.91, 0.16, ty - 0.25
    ax.add_patch(FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0,rounding_size=0.05", color="#2F3740"))
    cx = bx + bw / 2
    ax.add_patch(Circle((cx, by + bh / 2), 0.05, color=NAVY, zorder=5))
    mics(ax, cx + np.array([-0.30, -0.20, -0.10, 0.10, 0.20, 0.30]), by + bh - 0.025, 0.010)
    spk(ax, bx + 0.09, by + bh / 2, 0.10, 0.09)
    spk(ax, bx + bw - 0.09, by + bh / 2, 0.10, 0.09)
    ax.annotate("约 0.9 m 长的条：中间摄像头，\n一排麦克风，两端扬声器", (cx + 0.25, by + bh - 0.02), (0.75, by - 0.32), fontsize=9,
                arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_xlim(-0.1, 1.6)
    ax.set_ylim(-0.1, 1.6)
    panel(ax, "② 视频条（Video Bar）",
          "一根条装在电视上方或下方，接普通电视用；内置摄像头、麦克风、扬声器，\n"
          "部分带电脑（Teams / Zoom 一体）。例：Logitech Rally Bar（6 麦，拾音 7 m）、\n"
          "Poly Studio X50 / X70、Yealink A30 / A40、Cisco Room Bar。麦克风 4–16 个，横向一排。")

    # (c) 360° 桌面：小圆柱，尺寸为示意
    ax = axs[1, 0]
    ax.add_patch(Rectangle((-0.6, 0.0), 1.2, 0.04, color="#B8A27A"))
    ax.add_patch(Rectangle((-0.06, 0.04), 0.12, 0.27, color="#3A3F45"))
    ax.add_patch(Ellipse((0, 0.31), 0.12, 0.03, color="#5A6168"))
    ax.add_patch(Rectangle((-0.06, 0.22), 0.12, 0.05, color=NAVY))
    for x in [-0.045, -0.015, 0.015, 0.045]:
        ax.add_patch(Circle((x, 0.29), 0.006, color=MIC, zorder=6))
    ax.text(0.10, 0.245, "顶部一圈 360° 摄像头", fontsize=9, va="center")
    ax.text(0.10, 0.30, "顶面一圈麦克风（环形）", fontsize=9, va="center", color=MIC)
    ax.text(0, -0.05, "放在会议桌中间（侧视）", ha="center", fontsize=9, color="#5A6675")
    ix, iy, R = -0.42, 0.50, 0.16          # 俯视小图
    ax.add_patch(Ellipse((ix, iy), 0.55, 0.30, facecolor="#E9DFC9", edgecolor="#B8A27A"))
    ax.add_patch(Circle((ix, iy), 0.025, color="#3A3F45"))
    for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
        ax.add_patch(Circle((ix + 0.33 * np.cos(a), iy + 0.20 * np.sin(a)), 0.025, color="#9AA6B5"))
    ax.text(ix, iy - 0.25, "俯视：人围坐一圈", ha="center", fontsize=8.5, color="#5A6675")
    ax.set_xlim(-0.75, 0.6)
    ax.set_ylim(-0.1, 0.75)
    panel(ax, "③ 360° 桌面设备",
          "像一个小圆柱放在桌子中间，摄像头拍一圈全景，再把说话人裁出来放大。\n"
          "例：Owl Labs Meeting Owl 3（8 麦环形）、思必驰 M12、讯飞 M2。\n"
          "离每个人都近（≤ 2 m），但远端看到的是“桌子中间往外看”，不在屏幕上。")

    # (d) 吊顶阵列：Shure MXA920 约 0.60 × 0.60 m
    ax = axs[1, 1]
    ax.add_patch(Rectangle((0, 1.3), 2.4, 0.05, color="#C9CED6"))
    ax.add_patch(Rectangle((0.9, 1.22), 0.6, 0.08, color="#E6E8EC", ec="#9AA6B5"))
    for x in np.linspace(0.95, 1.45, 11):
        ax.add_patch(Circle((x, 1.26), 0.008, color=MIC, zorder=6))
    for x0 in [0.55, 1.85]:
        ax.add_patch(Rectangle((x0 - 0.35, 0.45), 0.7, 0.04, color="#B8A27A"))
        for dx in [-0.25, 0.25]:
            ax.add_patch(Circle((x0 + dx, 0.62), 0.07, color="#9AA6B5"))
            ax.add_patch(Rectangle((x0 + dx - 0.07, 0.40), 0.14, 0.22, color="#9AA6B5"))
    for x in [0.30, 0.80, 1.60, 2.10]:
        ax.plot([1.2, x], [1.22, 0.70], color=NAVY, lw=1, ls="--")
    ax.text(1.55, 1.12, "吊顶麦克风阵列\n（嵌在天花板的方形平板）", fontsize=9)
    ax.text(1.2, 0.20, "阵列直接给出每个说话人的 X / Y / Z 坐标，再发给摄像机转向", ha="center", fontsize=9, color=NAVY)
    ax.set_xlim(-0.1, 2.5)
    ax.set_ylim(0.0, 1.5)
    panel(ax, "④ 吊顶阵列（大会议室常用，另配）",
          "装在天花板，离每个人 2–3 m；单台覆盖约 9 × 9 m，多台拼接。\n"
          "例：Shure MXA920（输出说话人 X/Y/Z 坐标，供摄像机跟踪）、Sennheiser TeamConnect Ceiling 2。\n"
          "这时定位由吊顶阵列做，不靠屏上的麦克风。")

    fig.suptitle("会议设备四种形态：我们做 ①（会议中屏）；② 视频条与 ① 同为横向一排麦；环形主要在 ③ 桌面设备上",
                 fontsize=13.5, fontweight="bold", x=0.01, ha="left")
    fig.text(0.01, 0.005, "示意图：尺寸按公开规格的量级（86 英寸屏约 1.9 × 1.07 m；Rally Bar 约 0.91 m 长；MXA920 约 0.6 × 0.6 m），"
             "麦克风位置为示意。红点 = 麦克风，蓝块 = 摄像头，斜线块 = 扬声器。", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.05, 1, 0.96), h_pad=7)
    fig.savefig(os.path.join(FIG_DIR, "fig_meeting_product_forms.png"), dpi=200)
    plt.close(fig)


def rc(V, rt60, Q=2.0):
    return 0.057 * np.sqrt(Q * V / rt60)


FRONT = 4.5   # Logitech Rally Bar：发言人画面只在 4.5 m 内检测发言人（价值层 7.2）

ROOMS = [  # 名称, 长（离屏方向）, 宽, 高, RT60, 人数, 桌长
    ("中会议室（微软：约 6.1 × 5.5 m，6–12 人）", 6.1, 5.5, 3.0, 0.5, 10, 3.8),
    ("大会议室（微软：约 9.8 × 4.6 m，12–16 人）", 9.8, 4.6, 3.0, 0.6, 16, 7.6),
]


def fig_rooms():
    fig, axs = plt.subplots(1, 2, figsize=(13, 6.6), gridspec_kw={"width_ratios": [6.1, 9.8]})
    for ax, (name, L, Wd, Hh, rt, n, tl) in zip(axs, ROOMS):
        ax.add_patch(Rectangle((0, 0), L, Wd, fill=False, lw=1.5, color="#333333"))
        ax.add_patch(Rectangle((-0.12, Wd / 2 - 0.95), 0.12, 1.9, color=SCREEN))
        dev = np.array([0.0, Wd / 2])
        t0 = 1.5
        ax.add_patch(Rectangle((t0, Wd / 2 - 0.6), tl, 1.2, color="#E9DFC9", ec="#B8A27A"))
        per = n // 2
        xs = t0 + (np.arange(per) + 0.5) * tl / per
        seats = [(x, Wd / 2 + 0.85) for x in xs] + [(x, Wd / 2 - 0.85) for x in xs]
        dmax = 0
        for s in seats:
            d = np.hypot(*(np.array(s) - dev))
            dmax = max(dmax, d)
            ok = d <= FRONT
            ax.add_patch(Circle(s, 0.2, color=("#2A9D8F" if ok else "#E67E22"), zorder=4))
        ax.add_patch(Circle(dev, FRONT, fill=False, ls="--", color=NAVY, lw=1.3))
        ax.text(0.15, 0.15, f"虚线：屏上阵列有效范围约 {FRONT} m", color=NAVY, fontsize=9)
        if L > 8:
            for cx in [L * 0.3, L * 0.7]:
                ax.add_patch(Rectangle((cx - 0.3, Wd / 2 - 0.3), 0.6, 0.6, color="#C0392B", alpha=0.85, zorder=5))
                ax.add_patch(Circle((cx, Wd / 2), 2.3, fill=False, color="#C0392B", lw=1, ls=":", zorder=5))
            ax.text(L - 0.15, 0.15, "红块：2 台吊顶阵列，点线为 2.3 m 范围", ha="right", fontsize=9, color="#C0392B")
        r = rc(L * Wd * Hh, rt)
        ax.set_title(f"{name}\n最远座位离屏 {dmax:.1f} m；混响半径约 {r:.1f} m，最远处直达声比混响弱 {20 * np.log10(dmax / r):.0f} dB",
                     fontsize=10.5, loc="left")
        ax.set_xlim(-0.4, L + 0.2)
        ax.set_ylim(-0.3, Wd + 0.3)
        ax.set_aspect("equal")
        ax.set_xticks(range(0, int(L) + 1, 2))
        ax.set_xlabel("离屏距离（m）")
        ax.set_yticks([])
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
    fig.suptitle("中会议室：最远座位约 5 m，屏上阵列基本够；大会议室最远约 9 m，一半座位超出屏上阵列范围，"
                 "所以另加吊顶 / 桌面麦", fontsize=12.5, fontweight="bold", x=0.01, ha="left")
    fig.text(0.01, 0.01, "绿点：离屏 ≤ 4.5 m（Logitech Rally Bar 检测发言人的距离）；橙点：超出。房间尺寸与人数取自微软会议室规划；"
             "微软通用要求“每人 2.3 m 内有一个麦克风”，认证设备按厂商范围。\n"
             "混响半径 r = 0.057·√(Q·V/RT60)，Q = 2，RT60 为假设值（中 0.5 s、大 0.6 s）：超过它直达声比混响弱，越远拾音越“空”。",
             fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    fig.savefig(os.path.join(FIG_DIR, "fig_room_size_coverage.png"), dpi=200)
    plt.close(fig)
    for name, L, Wd, Hh, rt, n, tl in ROOMS:
        print(name, "V =", round(L * Wd * Hh), "m3, r_c =", round(rc(L * Wd * Hh, rt), 2), "m")


if __name__ == "__main__":
    set_font()
    fig_forms()
    fig_rooms()
    print("saved fig_meeting_product_forms.png, fig_room_size_coverage.png")
