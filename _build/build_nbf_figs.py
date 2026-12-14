"""神经网络波束 / 多通道增强的两张图。

用法：python _build/build_nbf_figs.py
输出：
- figures/fig_nbf_compute.png：参数量 vs 每秒计算量（对数坐标）
- figures/fig_nbf_quant.png：① 公开的剪枝 + 8 比特结果（模型大小与质量变化）；② ConferencingSpeech 2021 实时赛道主观分 vs 参数量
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
    ("MIMO-UNet", 1.97, 4.09, C_W, False, (6, -10)),
    ("McNet", 1.9, 29.7 / 2, C_E2E, True, (6, 4)),
    ("oSpatialNet-Mamba", 1.4, 18.4 / 2, C_E2E, True, (-112, -14)),
    ("SpatialNet-small（离线）", 1.2, 23.1 / 2, C_E2E, True, (-150, -4)),
    ("NDF（FiLM-JNF）", 0.948, 14.121, C_DIR, False, (-80, 9)),
    ("DFSNet（6 麦）", 0.55, 1.38, C_DIR, False, (6, -3)),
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
plt.close(fig)

# ---------------- 图 2：量化 / 剪枝实证 + ConferencingSpeech 2021 ----------------
OUT2 = ROOT / "figures" / "fig_nbf_quant.png"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.25, 1]})

# ① 压缩前后模型大小（MB，对数）与质量变化：(标签, 原大小, 压缩后大小, 质量变化文字, 颜色)
C_Q, C_P = "#2E86AB", "#C0392B"
ROWS = [
    ("TinyLSTMs：结构化剪枝 + 8 比特训练", 3.70, 0.31, "SI-SDR 11.99→11.47 dB（-0.52）\n听测无显著差异", C_P),
    ("Bose 2021：只做 8 比特训练", 3.70, 1.04, "SDR 14.08→14.04 dB（-0.04）", C_Q),
    ("Bose 2021：权重剪枝 + 8 比特", 3.70, 0.09, "SDR 14.08→13.59 dB（-0.49）\n参数 0.97→0.09 M", C_P),
    ("Bose 2021：块剪枝 + 8 比特（提速 6.7 倍）", 3.70, 0.09, "SDR 14.08→13.11 dB（-0.97）", C_P),
    ("GAP9：训练后整体 8 比特（GRU256）", 3.76, 0.93, "PESQ 2.78→2.17–2.48\n（4 个模型平均 -0.3）", C_Q),
    ("GAP9：循环层 8 比特 + 其余 16 位浮点", 3.76, 1.13, "PESQ 2.78→2.56–2.72\n（4 个模型平均 -0.06）", C_Q),
]
for i, (lab, a, b, q, c) in enumerate(ROWS):
    y = len(ROWS) - 1 - i
    a1.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6))
    a1.scatter([a], [y], s=28, color="#888888", zorder=3)
    a1.scatter([b], [y], s=40, color=c, zorder=3)
    a1.text(0.012, y + 0.22, lab, fontsize=8.6, color="#222222", va="bottom")
    a1.text(5.0, y, q, fontsize=7.8, color=c, va="center", ha="left")
a1.set_xscale("log"); a1.set_xlim(0.01, 40); a1.set_ylim(-0.6, len(ROWS) - 0.1)
from matplotlib.ticker import FixedLocator as _FL, FixedFormatter as _FF
a1.xaxis.set_major_locator(_FL([0.01, 0.1, 1])); a1.xaxis.set_major_formatter(_FF(["0.01", "0.1", "1"]))
a1.xaxis.set_minor_formatter(_FF([]))
a1.set_yticks([]); a1.set_xlabel("模型大小（MB，对数）　灰点：32 位浮点原模型")
a1.axvspan(0.1, 0.5, color="#EAF2F8", zorder=0)
a1.text(0.22, -0.5, "几百 K 参数\n8 比特约 0.1–0.5 MB", ha="center", fontsize=8, color="#134074")
a1.set_title("① 公开的语音增强剪枝 / 8 比特结果（论文原表）", fontsize=10.5, loc="left")
for s_ in ["top", "right", "left"]:
    a1.spines[s_].set_visible(False)

# ② ConferencingSpeech 2021 实时赛道：主办方主观 MOS vs 参数量
CS = [
    ("快手 MIMO-UNet（第 1 名）", 1.97, 4.02, "#3E9B6E", (8, -6)),
    ("阿里 差分波束 + 掩码网络（第 5）", 2.9, 3.56, "#E08A3C", (8, 4)),
    ("三星印度 FaSNet + 单通道（第 6）", 7.76, 3.45, "#5B7DB1", (-160, -20)),
    ("官方基线", 8.68, 3.43, "#555555", (6, -16)),
    ("华为俄研 TC Wave-U-Net（第 14）", 8.31, 2.90, "#8E5BB1", (-160, -3)),
]
for n, p_, m, c, off in CS:
    a2.scatter(p_, m, s=60, color=c, edgecolor="white", zorder=3)
    a2.annotate(n, (p_, m), xytext=off, textcoords="offset points", fontsize=8.3, color=c)
a2.axhline(2.56, color="#999999", ls="--", lw=1)
a2.text(1.05, 2.60, "带噪原始录音 2.56", fontsize=8, color="#666666")
a2.set_xlim(1, 11); a2.set_ylim(2.4, 4.3)
a2.set_xlabel("参数量（M）"); a2.set_ylabel("主办方听测 MOS（实录评测集，5 分制）")
a2.set_title("② ConferencingSpeech 2021 实时赛道（15 队，官方排名 + 参赛论文）", fontsize=10.5, loc="left")
a2.grid(True, color="#DDDDDD", lw=0.6)
for s_ in ["top", "right"]:
    a2.spines[s_].set_visible(False)
fig.text(0.01, -0.02, "① 数据：TinyLSTMs（Interspeech 2020）、Stamenovic 等（Bose，2021）、Rusci 等（GAP9，2022），各自数据集不同，只看同一行前后变化。"
         "② 官方基线参数量取自华为俄研论文表 3；名次取自主办方官方排名表（论文与队名按三项分数对应）。",
         fontsize=7.8, color="#666666")
fig.tight_layout()
fig.savefig(OUT2, bbox_inches="tight")
print(OUT2)
