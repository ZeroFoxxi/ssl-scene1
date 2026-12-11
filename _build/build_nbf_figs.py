"""神经网络波束 / 多通道增强：参数量 vs 每秒计算量（对数坐标）。

用法：python _build/build_nbf_figs.py
输出：figures/fig_nbf_compute.png
数据均取自论文原表或官方代码说明；以 FLOPs 报告的按 1 次乘加 ≈ 2 FLOPs 折算为乘加（图中标"折算"）。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "fig_nbf_compute.png"

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

C_W, C_E2E, C_DIR, C_POST, C_LOC = "#E08A3C", "#3E9B6E", "#8E5BB1", "#5B7DB1", "#555555"
# (名称, 参数 M, 乘加 G/s, 颜色, 是否折算, 标注偏移)
PTS = [
    ("EaBNet", 2.84, 7.38, C_W, False, (6, 4)),
    ("FaSNet+TAC", 3.82, 7.56, C_W, False, (6, -10)),
    ("MIMO-UNet", 1.97, 4.09, C_E2E, False, (6, -10)),
    ("McNet", 1.9, 29.7 / 2, C_E2E, True, (6, 4)),
    ("oSpatialNet-Mamba", 1.4, 18.4 / 2, C_E2E, True, (-112, -14)),
    ("SpatialNet-small（离线）", 1.2, 23.1 / 2, C_E2E, True, (-150, -4)),
    ("NDF（FiLM-JNF）", 0.948, 14.121, C_DIR, False, (-80, 9)),
    ("GTCRN（单通道）", 0.0482, 0.033, C_POST, False, (6, 4)),
    ("IPDnet2-Tiny（测向，参照）", 0.5, 0.2 / 2, C_LOC, True, (6, -12)),
]

fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=200)
ax.axvspan(0.1, 0.9, color="#EAF2F8", zorder=0)
ax.text(0.3, 60, "端侧目标：几百 K 参数", ha="center", va="top", fontsize=9, color="#134074")
ax.axhline(0.026, color="#999999", ls="--", lw=1)
ax.text(0.12, 0.019, "我们阶段一经典 5 波束：约 0.026 G 乘加/s（估算）", fontsize=8.5, color="#666666")
for n, p, g, c, conv, off in PTS:
    ax.scatter(p, g, s=60, color=c, edgecolor="white", linewidth=0.8, zorder=3)
    ax.annotate(n + ("*" if conv else ""), (p, g), xytext=off, textcoords="offset points", fontsize=8.5, color=c)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlim(0.01, 10); ax.set_ylim(0.01, 80)
from matplotlib.ticker import FixedLocator, FixedFormatter
for axis, ticks in [(ax.xaxis, [0.01, 0.1, 1, 10]), (ax.yaxis, [0.01, 0.1, 1, 10])]:
    axis.set_major_locator(FixedLocator(ticks)); axis.set_major_formatter(FixedFormatter([f"{t:g}" for t in ticks]))
    axis.set_minor_formatter(FixedFormatter([]))
ax.set_xlabel("参数量（M，对数）"); ax.set_ylabel("每秒乘加（G/s，对数）")
ax.set_title("神经网络波束 / 多通道增强：规模与计算量（论文原表）", fontsize=11, pad=24)
for lab, c in [("网络直接估波束权重", C_W), ("端到端多通道", C_E2E), ("方向引导可转向", C_DIR),
               ("单通道小网络（后置）", C_POST), ("测向网络（参照）", C_LOC)]:
    ax.scatter([], [], color=c, label=lab)
ax.legend(loc="center left", fontsize=8, frameon=False)
ax.text(0.0, -0.2, "* 原文报 FLOPs，按 1 次乘加 ≈ 2 FLOPs 折算。各模型阵列、采样率、数据不同，只比量级。",
        transform=ax.transAxes, fontsize=8, color="#666666")
ax.grid(True, which="major", color="#DDDDDD", lw=0.6)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout()
OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, bbox_inches="tight")
print(OUT)
