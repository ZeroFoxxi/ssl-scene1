# -*- coding: utf-8 -*-
"""耳机摄像头听觉辅助：算法层配图（2026-12-11）。

输出：
  figures/fig_earbud_algo_scale.png  ① 公开论文里耳机 / 助听器相关模型的参数量（对数轴）与算力、实测平台；
                                     ② 我们 11 月 60 s 仿真"情况 2"里 MVDR 波束的增强量（为什么还要提取网络）
只画论文原文数字和已有仿真结果，没有新跑仿真。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")

C_LOC = "#2E86AB"    # 定位
C_STEER = "#134074"  # 可转向双耳增强
C_TSE = "#C0392B"    # 目标说话人提取（纯音频）
C_AV = "#F18F01"     # 音视频提取
C_GREY = "#7F8C8D"


def set_font():
    for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


# (名称, 参数量 K, 颜色, 右侧注释)；数字出处见 04 算法文档来源
MODELS = [
    ("LightDOA（2 麦定位）", 37, C_LOC, "（范围 35.5-39 k）10° 分类 71.7%"),
    ("CRNN（2 麦定位，同文对比）", 308, C_LOC, "10° 分类 71.1%"),
    ("BiL（双耳定位）", 850, C_LOC, "平均误差 1.2°（单人、无干扰说话人）"),
    ("Bompani 掩码 CNN（6 麦 MVDR）", 20, C_STEER, "GAP9 实测 45.9 mW，每帧 15 ms"),
    ("Westhausen 双耳网络", 168, C_STEER, "8 比特 QAT；算法时延 2 ms"),
    ("Uphaus FiLM-OSN（可转向）", 700, C_STEER, "总时延 10 ms；SI-SDR -4.88 -> 5.72 dB"),
    ("FiLM-JNF（可转向，基线）", 950, C_STEER, "8 ms 窗时 SI-SDR 2.98 dB"),
    ("Look Once to Hear（注册后提取）", 2040, C_TSE, "4.63 GMAC/s；Orange Pi 5B 6.24 ms / 8 ms"),
    ("Falcon（唇动条件提取）", 500, C_AV, "2 s 片段 10.6 G MAC（约 5.3 G/s，估算）"),
    ("2S-AVTSE（视觉 VAD + 提取）", 1360, C_AV, "1.89 GMACs；M1 Pro 1.46 ms / 10 ms 帧"),
    ("AV-E3Net（微软）", 16000, C_AV, "16-35 M；Xeon RTF 0.12-0.14"),
]


def fig_scale():
    set_font()
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(14.5, 5.6), gridspec_kw={"width_ratios": [1.55, 1.0]})

    # ① 参数量
    names = [m[0] for m in MODELS][::-1]
    vals = [m[1] for m in MODELS][::-1]
    cols = [m[2] for m in MODELS][::-1]
    notes = [m[3] for m in MODELS][::-1]
    y = range(len(MODELS))
    ax.axvspan(10, 350, color="#D5F5E3", alpha=0.7, zorder=0)
    ax.set_ylim(-0.6, len(MODELS) + 0.5)
    ax.text(11, len(MODELS) + 0.35, "绿色区：MCU 上已跑通或做过 8 比特量化的量级（Bompani 2 万 GAP9、Westhausen 16.8 万、TinyLSTM 33 万 STM32F7）",
            fontsize=8, color="#1E8449", va="top")
    ax.barh(list(y), vals, color=cols, height=0.62, zorder=2)
    for yi, v, n in zip(y, vals, notes):
        lab = (f"{v/1000:.0f} M" if v >= 10000 else f"{v/1000:.2f} M") if v >= 1000 else f"{v} k"
        ax.text(v * 1.12, yi, f"{lab}  {n}", va="center", fontsize=8, color="#333333")
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(10, 1e6)
    ax.set_xticks([10, 100, 1000, 10000])
    ax.set_xticklabels(["10 k", "100 k", "1 M", "10 M"])
    ax.set_xlabel("参数量（对数轴）")
    ax.set_title("① 公开论文中的模型规模（数字均为原文）", fontsize=11, loc="left")
    ax.grid(axis="x", color="#E5E7E9", zorder=1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(handles=[Patch(color=C_LOC, label="定位"), Patch(color=C_STEER, label="可转向 / 双耳波束增强"),
                       Patch(color=C_TSE, label="目标说话人提取（纯音频）"), Patch(color=C_AV, label="音视频提取")],
              loc="upper center", bbox_to_anchor=(0.45, -0.12), ncol=4, fontsize=8.5, frameon=False)

    # ② 我们的仿真：情况 2 MVDR 增强量
    groups = ["另两人一样响", "另两人低 6 dB"]
    series = [
        ("A 本地 2 麦", [2.2, 3.7], "#85C1E9"),
        ("B 两耳 4 麦", [3.5, 5.0], C_STEER),
        ("B 理想干扰协方差（上限）", [4.8, 6.0], "#5D6D7E"),
        ("B 右耳晚 16 ms 不等待", [2.2, 3.6], "#D98880"),
    ]
    w = 0.19
    for i, (lab, v, c) in enumerate(series):
        xs = [g + (i - 1.5) * w for g in range(2)]
        bx.bar(xs, v, width=w, color=c, label=lab, zorder=2)
        for xx, vv in zip(xs, v):
            bx.text(xx, vv + 0.12, f"{vv:.1f}", ha="center", fontsize=8.5)
    bx.set_xticks([0, 1])
    bx.set_xticklabels(groups, fontsize=9.5)
    bx.set_ylabel("目标相对其余声源的提升（dB，中位数）")
    bx.set_ylim(0, 8)
    bx.set_title("② 我们的仿真：情况 2 只用 MVDR 波束", fontsize=11, loc="left")
    bx.grid(axis="y", color="#E5E7E9", zorder=1)
    for s in ("top", "right"):
        bx.spines[s].set_visible(False)
    bx.legend(fontsize=8, frameon=False, loc="upper left")
    bx.text(0.0, -0.17, "条件：60 s 多人对话，2 个相邻说话人 + 2 个旁桌说话人 + 扩散噪声，直达混响比 0 dB；\n真值方位；200-7000 Hz；各 20 段（11 月仿真，刚性球头部模型）",
            transform=bx.transAxes, fontsize=7.5, color="#555555", va="top")

    fig.tight_layout()
    out = os.path.join(FIG_DIR, "fig_earbud_algo_scale.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    fig_scale()
