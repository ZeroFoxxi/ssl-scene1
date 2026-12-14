# -*- coding: utf-8 -*-
"""第 3 层"阵列"配图。

1. fig_array_evidence.png：论文与我们仿真里"线阵 vs 环形、4 vs 6 麦、孔径"的对比（数字均摘自原文 / 已有仿真输出，不重新仿真）。
2. fig_array_elevation_bias.png：横向线阵装得比人嘴高时的方位偏差（纯几何计算）。
   线阵测到的是声源与阵列轴线的夹角：sin(测得角) = sin(方位) · cos(仰角)。
运行：python _build/build_array_figs.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")

LIN, RING, GREY = "#134074", "#F18F01", "#8E8E8E"


def set_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for n in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if n in have:
            plt.rcParams["font.sans-serif"] = [n]
            break
    plt.rcParams["axes.unicode_minus"] = False


def bar_labels(ax, bars, fmt="{:.1f}"):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(b.get_height()),
                ha="center", va="bottom", fontsize=8.5)


# ---------- 1 论文与仿真证据 ----------
# IPDnet（Wang, Yang, Li，TASLP 2024，arXiv 2405.07021）表 III：仿真两声源，RT60 0.2–1.3 s，SNR −5–15 dB；
# 在线、固定阵列模型，10° 容限下的 MAE（°）
IPD = [("2 麦", 2.1, GREY), ("4 麦线阵", 1.4, LIN), ("4 麦环形", 1.8, RING), ("6 麦线阵", 1.2, LIN), ("6 麦环形", 1.6, RING)]
# Liu 等（arXiv 2210.10265）表 IV / VIII：4 麦、孔径 8 cm，CNN-ULD，SNR 20 dB，MAE（°）
LIU = {"单人": (2.129, 2.585), "两人同时": (15.405, 10.164)}  # (环形, 线阵)
# 我们的仿真（12-01 阵列选型第二轮，run_array_study2.py）：线阵装在上边框 1.6–2.0 m，四种换人条件 × RT60 0.3 / 0.6 s，
# GEVD-MUSIC 开口后 0.5 s，误差 ≤10° 的比例（%）
APER = {"4 麦": ([6, 10.5, 17.5], [56.2, 73.8, 82.0]), "6 麦": ([10.5, 17.5], [69.9, 88.0]),
        "8 麦": ([10.5, 17.5, 24.5], [69.5, 87.1, 89.5])}
# 我们的仿真（12-03 方案复核，run_scheme_review.py）：120 间会议室，远端安静，SRP-PHAT 0.5 s，≤10° 比例（%）
REVIEW = [("屏下 4 麦线阵", 86, LIN), ("屏下 6 麦线阵", 84, LIN), ("屏上 6 麦线阵", 70, LIN),
          ("模组 6 麦环形", 75, RING), ("模组 4 麦方阵", 60, RING), ("模组 4 麦小环", 55, RING)]


def fig_evidence():
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.2))

    ax = axs[0, 0]
    bars = ax.bar([n for n, _, _ in IPD], [v for _, v, _ in IPD], color=[c for _, _, c in IPD], width=0.6)
    bar_labels(ax, bars)
    ax.set_ylabel("平均绝对误差（°，越小越好）")
    ax.set_ylim(0, 2.6)
    ax.set_title("论文 1｜IPDnet（TASLP 2024）：线阵误差更小（两种阵列孔径不同），\n6 麦比 4 麦再小 0.2°（仿真，两人同时说，RT60 0.2–1.3 s）",
                 fontsize=10, loc="left")

    ax = axs[0, 1]
    x = np.arange(2)
    ring = [LIU[k][0] for k in LIU]
    lin = [LIU[k][1] for k in LIU]
    b1 = ax.bar(x - 0.18, ring, 0.34, color=RING, label="4 麦环形")
    b2 = ax.bar(x + 0.18, lin, 0.34, color=LIN, label="4 麦线阵")
    bar_labels(ax, list(b1) + list(b2))
    ax.set_xticks(x)
    ax.set_xticklabels(list(LIU))
    ax.set_ylabel("平均绝对误差（°）")
    ax.set_ylim(0, 19)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.set_title("论文 2｜Liu 等（arXiv 2210.10265）：孔径同为 8 cm，\n单人时两者相当，两人同时说时线阵误差小 5°（仿真，SNR 20 dB）",
                 fontsize=10, loc="left")

    ax = axs[1, 0]
    for (k, (a, v)), c, dy in zip(APER.items(), ["#8AC6BE", LIN, "#5B5B5B"], [1.6, 1.6, -3.6]):
        ax.plot(a, v, "o-", color=c, label=k, lw=2)
        for xi, yi in zip(a, v):
            ax.text(xi + (0.5 if dy < 0 else 0), yi + dy, f"{yi:.0f}", ha="left" if dy < 0 else "center",
                    fontsize=8.5, color=c)
    ax.set_xlabel("线阵孔径（cm）")
    ax.set_ylabel("误差 ≤10° 的比例（%）")
    ax.set_ylim(50, 100)
    ax.set_xticks([6, 10.5, 17.5, 24.5])
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.set_title("我们的仿真｜孔径比麦数更重要：6 麦从 10.5 cm 加到 17.5 cm 多 18 个点，\n17.5 cm 下 4→6→8 麦只差 6 个点（换人测向，RT60 0.3 / 0.6 s）",
                 fontsize=10, loc="left")

    ax = axs[1, 1]
    bars = ax.barh([n for n, _, _ in REVIEW][::-1], [v for _, v, _ in REVIEW][::-1],
                   color=[c for _, _, c in REVIEW][::-1], height=0.6)
    for b in bars:
        ax.text(b.get_width() + 1, b.get_y() + b.get_height() / 2, f"{b.get_width():.0f}%", va="center", fontsize=9)
    ax.set_xlim(0, 100)
    ax.set_xlabel("误差 ≤10° 的比例（%）")
    ax.set_title("我们的仿真｜挂在中屏上：屏下线阵最好，屏上线阵受仰角影响，\n小环 / 方阵最差（120 间会议室，SRP-PHAT 0.5 s）",
                 fontsize=10, loc="left")

    for a in axs.flat:
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("定位精度：线阵 ≥ 环形；孔径比麦数重要；6 麦比 4 麦只小幅提升", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig_array_evidence.png"), dpi=200)
    plt.close(fig)


# ---------- 2 仰角偏差（几何） ----------
MOUTH = 1.2           # 坐姿嘴高（m），房间仿真取 1.15–1.3 m
# 阵列高度（m）：与房间仿真一致，屏幕下沿离地 0.9 m；65 英寸屏高 0.82 m，86 英寸 1.07 m；上边框阵列在屏幕上沿
POS = [("下边框（0.9 m）", 0.90, "#2A9D8F", "-"),
       ("65 英寸上边框（1.72 m）", 0.90 + 0.82, LIN, "-"),
       ("86 英寸上边框（1.97 m）", 0.90 + 1.07, "#C0392B", "-")]
D_ASSUMED = 2.7       # 不知道距离时按会议室说话人距离中位数（价值层 / 竞品详表）补偿


def bias(az_deg, d, h_arr, d_assumed=None):
    """返回线阵方位误差（°）。d：水平距离；d_assumed 不为 None 时按假设距离补偿仰角。"""
    az = np.deg2rad(az_deg)
    el = np.arctan2(h_arr - MOUTH, d)
    s = np.sin(az) * np.cos(el)                    # 线阵测得的 sin(角)
    if d_assumed is not None:
        el0 = np.arctan2(h_arr - MOUTH, d_assumed)
        s = np.clip(s / np.cos(el0), -1, 1)
    return np.rad2deg(az - np.arcsin(s))


def fig_elevation():
    d = np.linspace(1.0, 5.0, 81)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, az in zip(axs, [30, 60]):
        for name, h, c, _ in POS:
            ax.plot(d, bias(az, d, h), color=c, lw=2.2, label=name + "：不补偿")
            ax.plot(d, bias(az, d, h, D_ASSUMED), color=c, lw=1.6, ls="--", label=name + "：按 2.7 m 补偿")
        ax.axhspan(-5, 5, color="#EAF2F8", zorder=0)
        ax.axhline(5, color=GREY, lw=0.8, ls=":")
        ax.axhline(-5, color=GREY, lw=0.8, ls=":")
        ax.text(4.95, 5.3, "±5° 目标", ha="right", fontsize=9, color=GREY)
        ax.set_xlabel("人到屏幕的水平距离（m）")
        ax.set_title(f"人在方位 {az}°", fontsize=11, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(1, 5)
    axs[0].set_ylabel("线阵测得方位的偏差（°，正 = 偏向正前方）")
    axs[0].set_ylim(-4, 17)
    axs[1].legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.suptitle("上边框线阵：人坐得近、偏侧时，即使算法没有误差，方位也会偏 5–10°；屏下线阵 1.5 m 外 ≤ 2°",
                 fontsize=12.5, fontweight="bold")
    fig.text(0.01, 0.005, "几何计算：sin(测得角) = sin(方位)·cos(仰角)；嘴高 1.2 m，屏幕下沿离地 0.9 m（同房间仿真）。"
             "虚线：不知道距离，按 2.7 m 估仰角再补偿。", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(FIG_DIR, "fig_array_elevation_bias.png"), dpi=200)
    plt.close(fig)


def table_elevation():
    rows = []
    for name, h, _, _ in POS:
        for az in [30, 60]:
            for d in [1.5, 2.7, 5.0]:
                rows.append((name, az, d, bias(az, d, h), bias(az, d, h, D_ASSUMED)))
    return rows


if __name__ == "__main__":
    set_font()
    fig_evidence()
    fig_elevation()
    for r in table_elevation():
        print(f"{r[0]:<22} 方位 {r[1]:>2}°  距离 {r[2]:.1f} m  不补偿 {r[3]:5.1f}°  按 2.7 m 补偿 {r[4]:5.1f}°")
    print("saved fig_array_evidence.png, fig_array_elevation_bias.png")
