# -*- coding: utf-8 -*-
"""学术界对照配图：同样 4 / 6 麦（及相近麦数）下学术论文的测向误差，与工业界公开的 ±5°（思必驰）/ ±10°（讯飞）对照。

数字全部摘自论文原文表格（出处见各行注释和 02b 文档），不重新仿真；"我们"一行来自 11 月已有实录评测。
输出：figures/fig_academia_vs_industry.png
运行：python _build/build_academia_figs.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")

SIM, REAL1, REAL2, CHIP, OURS = "#8E8E8E", "#134074", "#F18F01", "#C0392B", "#2A9D8F"
CAT = {SIM: "仿真", REAL1: "实录 · 一人说话", REAL2: "实录 · 两人或多声源", CHIP: "上芯片（8 比特权重）", OURS: "我们（实录）"}

# (标签, 平均绝对误差 °, 颜色, 方法类型 "网"=神经网络 / "传"=传统方法)
ROWS = [
    # --- 仿真 ---
    ("IPDnet · 6 麦线阵 · 两人同时（TASLP 2024 表 III）", 1.2, SIM, "网"),
    ("IPDnet · 4 麦线阵 · 两人同时", 1.4, SIM, "网"),
    ("IPDnet · 4 麦环形 · 两人同时", 1.8, SIM, "网"),
    ("Liu 等 · 4 麦环形 8 cm · 一人（20 dB）", 2.1, SIM, "网"),
    ("Liu 等 · 4 麦线阵 8 cm · 两人同时", 10.2, SIM, "网"),
    ("Liu 等 · 4 麦环形 8 cm · 两人同时", 15.4, SIM, "网"),
    ("SMP-PHAT · 6 麦 ReSpeaker Core · 白噪声（三维误差）", 14.8, SIM, "传"),
    ("SMP-PHAT · 4 麦 ReSpeaker USB · 白噪声（三维误差）", 16.2, SIM, "传"),
    ("Hilbert SNN · 7 麦环形 · 无混响 · 浮点", 0.29, SIM, "网"),
    # --- 上芯片 ---
    ("Hilbert SNN · 同上 · Xylo 芯片（8 比特权重）", 3.63, CHIP, "网"),
    # --- 实录 · 一人 ---
    ("IPDnet · LOCATA 4 麦（只算检出的，漏检 37%）", 1.9, REAL1, "网"),
    ("RealMAN · 9 麦环形 · CRNN 实录训练", 2.2, REAL1, "网"),
    ("RealMAN · 5 麦线阵 · IPDnet", 3.0, REAL1, "网"),
    ("SSLR · Pepper 4 麦 · 真人说话 · 网络", 3.8, REAL1, "网"),
    ("SSLR · Pepper 4 麦 · 扬声器放音 · 网络", 4.1, REAL1, "网"),
    ("SLoClas · ReSpeaker 4 麦 · 1.5 m · 网络", 4.4, REAL1, "网"),
    ("SSLR · Pepper 4 麦 · 真人说话 · SRP-PHAT", 2.6, REAL1, "传"),
    ("RealMAN · 9 麦环形 · CRNN 只用仿真训练", 7.8, REAL1, "网"),
    ("LOCATA · DICIT 3 麦 4 cm 子阵（挑战赛最差）", 9.1, REAL1, "传"),
    ("SSLR · Pepper 4 麦 · 扬声器放音 · SRP-PHAT", 19.0, REAL1, "传"),
    # --- 实录 · 两人 / 多声源 ---
    ("SSLR · Pepper 4 麦 · 两人同时 · 网络", 9.1, REAL2, "网"),
    ("SSLR · Pepper 4 麦 · 两人同时 · SRP-PHAT", 37.0, REAL2, "传"),
    ("DCASE 2024 第一名 · 多类声音事件（格式未核实）", 13.6, REAL2, "网"),
    ("STARSS23 基线 · 4 麦四面体 · 多类声音事件", 66.9, REAL2, "网"),
    # --- 我们 ---
    ("我们 · CRNN 0.28 M · RealMAN 6 麦 · 实录微调后", 8.9, OURS, "网"),
]


def set_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for n in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if n in have:
            plt.rcParams["font.sans-serif"] = [n]
            break
    plt.rcParams["axes.unicode_minus"] = False


def fig_academia():
    n = len(ROWS)
    fig, ax = plt.subplots(figsize=(12, 11))
    ax.axvspan(0.15, 5, color="#EAF2F8", zorder=0)
    for x, t in [(5, "思必驰 ±5°"), (10, "讯飞 ±10°")]:
        ax.axvline(x, color="#134074", lw=1.4, ls="--", zorder=1)
        ax.text(x * 1.03, -0.9, t, color="#134074", fontsize=10, fontweight="bold", va="center")
    prev = None
    for i, (lab, v, c, m) in enumerate(ROWS):
        y = i
        if prev is not None and c != prev:
            ax.axhline(y - 0.5, color="#DDDDDD", lw=0.8)
        prev = c
        marker = "o" if m == "网" else "s"
        ax.plot([0.15, v], [y, y], color=c, lw=0.8, alpha=0.35)
        ax.scatter(v, y, s=70, color=c, marker=marker, zorder=3, edgecolor="white", linewidth=0.6)
        ax.text(v * 1.08, y, f"{v:g}°", va="center", fontsize=9, color=c, zorder=4,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in ROWS], fontsize=9)
    for tl, r in zip(ax.get_yticklabels(), ROWS):
        tl.set_color(r[2] if r[2] != SIM else "#555555")
    ax.set_ylim(n - 0.4, -1.5)
    ax.set_xscale("log")
    ax.set_xlim(0.15, 120)
    ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "20", "50", "100"])
    ax.set_xlabel("平均绝对误差（°，对数坐标，越小越好）")
    ax.spines[["top", "right"]].set_visible(False)
    hs = [Line2D([], [], marker="o", ls="", color=c, markersize=8, label=t) for c, t in CAT.items()]
    hs += [Line2D([], [], marker="o", ls="", color="#444444", markerfacecolor="white", markersize=8, label="圆点：神经网络"),
           Line2D([], [], marker="s", ls="", color="#444444", markerfacecolor="white", markersize=8, label="方块：传统方法")]
    ax.legend(handles=hs, frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.45, -0.07), ncol=4)
    fig.suptitle("同样 4–6 麦：学术界网络一人说话实录 2–4.4°、仿真 1–2°，与思必驰 ±5° 同量级或更好；\n"
                 "两人同时、只用仿真训练、多类声音事件时升到 7.8–67°；上芯片的一例从 0.3° 升到 3.6°",
                 fontsize=12.5, fontweight="bold", x=0.01, ha="left")
    fig.text(0.01, 0.004, "数字摘自各论文原文表格；指标口径不同（多数为方位角平均绝对误差，SMP-PHAT 为三维角误差，STARSS23 / DCASE 为类别相关定位误差），"
             "只作量级对照。工业界 ±5° / ±10° 未公开测试条件。", fontsize=8.3, color="#444444")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(os.path.join(FIG_DIR, "fig_academia_vs_industry.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    set_font()
    fig_academia()
    print("saved fig_academia_vs_industry.png")
