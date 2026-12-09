"""选型图：候选测向 / 波束方法的计算量（对数轴）与芯片预算。

输出 figures/fig_selection_compute.png
数字来源见《04_算法与波束选型（选哪个、为什么）》来源列表；单位按论文原样（FLOPs 或乘加），图中注明。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "fig_selection_compute.png"

for f in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [f]
        break
plt.rcParams["axes.unicode_minus"] = False

C_DOA, C_TGT, C_BEAM, C_OURS = "#134074", "#2a9d8f", "#e76f51", "#8d6cab"

# (名称, 每秒计算量 G, 单位说明, 参数量 M 或 None, 颜色, 是否选中)
ROWS = [
    ("IPDnet（在线版）", 19.4, "FLOPs", 0.7, C_DOA, False),
    ("神经方向滤波 NDF（波束）", 14.1, "乘加", 0.95, C_BEAM, False),
    ("IPDnet2-Small", 0.9, "FLOPs", 1.3, C_DOA, False),
    ("IPDnet2-Tiny", 0.2, "FLOPs", 0.5, C_DOA, True),
    ("RTS-DOA（目标说话人测向）", 0.187, "乘加", 0.121, C_TGT, False),
    ("Cross3D-Edge（12 麦，SRP 图 + 3D CNN）", 0.127, "FLOPs", None, C_DOA, False),
]

fig, ax = plt.subplots(figsize=(9.6, 4.6), dpi=200)
ys = list(range(len(ROWS)))[::-1]
for y, (name, g, unit, p, col, sel) in zip(ys, ROWS):
    ax.scatter(g, y, s=150 if sel else 90, color=col, edgecolor="black" if sel else "none",
               linewidth=1.6, zorder=3)
    lab = f"{g:g} G {unit}/s" + (f" · {p:g} M 参数" if p else "")
    if name.startswith("IPDnet（"):
        ax.plot([19.4, 62.8], [y, y], color=col, lw=3, alpha=0.5, zorder=2)
        lab = "19.4–62.8 G FLOPs/s · 0.7–2.1 M 参数（论文表 III 两组值）"
        g = 62.8
    ax.text(g * 1.35, y, lab, va="center", fontsize=9, color="#333")
ax.set_yticks(ys)
ax.set_yticklabels([r[0] for r in ROWS], fontsize=10)
for t, r in zip(ax.get_yticklabels(), ROWS):
    if r[5]:
        t.set_fontweight("bold")
ax.set_xscale("log")
ax.set_xlim(0.05, 400)
ax.set_ylim(-1.0, len(ROWS) - 0.5)
ax.axvspan(0.05, 1.0, color="#EAF2F8", zorder=0)
ax.text(0.07, -0.75, "浅蓝区：端侧可考虑（≤ 1 G/s，判断）", fontsize=9, color="#134074")
ax.set_xlabel("每秒音频的计算量（G，对数轴；单位按论文原样，FLOPs ≈ 2 × 乘加）", fontsize=9.5)
ax.grid(axis="x", which="both", color="#ddd", linewidth=0.6)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.set_title("候选方法的计算量：IPDnet 原版比 Tiny 版高 100–300 倍，神经网络波束同样偏重", fontsize=11.5, loc="left")
fig.tight_layout()
OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, bbox_inches="tight")
print(OUT)
