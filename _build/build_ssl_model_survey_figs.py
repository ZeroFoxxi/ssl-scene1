# -*- coding: utf-8 -*-
"""声源定位网络论文被引次数（OpenAlex，2026-12-22 查询）→ figures/ssl_model_citations.png"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for f in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(f == x.name for x in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = f
        break
plt.rcParams["axes.unicode_minus"] = False

FAM = {  # 架构族 → 颜色（与文档表格一致）
    "A": ("A  CRNN 端到端（SELD 主线）", "#134074"),
    "B": ("B  互相关 / 相位特征 + CNN、MLP", "#7FA7D4"),
    "C": ("C  经典空间谱 + 网络", "#8C96A3"),
    "D": ("D  学直达声相位差", "#E08A3C"),
    "E": ("E  双耳专用", "#2A9D8F"),
}
ROWS = [  # (标签, 年份, 被引, 族)
    ("SELDnet（Adavanne 等）", 2018, 779, "A"),
    ("相位图 + CNN（Chakrabarty、Habets）", 2019, 384, "B"),
    ("GCC + MLP（Xiao 等）", 2015, 353, "B"),
    ("DOAnet（Adavanne 等）", 2018, 342, "A"),
    ("GCC + 似然谱（He 等，SSLR）", 2018, 260, "B"),
    ("FOA 声强 + CRNN（Perotin 等）", 2019, 192, "A"),
    ("ACCDOA 输出格式（Shimada 等）", 2021, 185, "A"),
    ("Multi-ACCDOA（Shimada 等）", 2022, 171, "A"),
    ("Cross3D（Diaz-Guerra 等）", 2020, 169, "C"),
    ("双耳 DNN + 转头（Ma 等）", 2017, 164, "E"),
    ("EINV2（Cao 等）", 2021, 143, "A"),
    ("SRP-DNN（Yang 等）", 2022, 65, "D"),
    ("FN-SSL（Wang 等）", 2023, 37, "D"),
    ("IPDnet（Wang 等）", 2024, 34, "D"),
]

fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=200)
ys = list(range(len(ROWS)))[::-1]
for y, (lab, yr, c, fam) in zip(ys, ROWS):
    ax.barh(y, c, color=FAM[fam][1], height=0.68, edgecolor="white", linewidth=1.5)
    ax.text(c + 8, y, f"{c}", va="center", fontsize=10.5, color="#1F2A37")
ax.set_yticks(ys)
ax.set_yticklabels([f"{lab}  {yr}" for lab, _, _, _ in ROWS] if False else [f"{r[0]}  {r[1]}" for r in ROWS], fontsize=10.5)
ax.set_xlim(0, 880)
ax.set_xlabel("被引次数（OpenAlex，2026-12-22）", fontsize=10.5, color="#5A6B7D")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.spines["left"].set_color("#C9D1DA"); ax.spines["bottom"].set_color("#C9D1DA")
ax.tick_params(colors="#3B4A5A")
ax.xaxis.grid(True, color="#E6EAEF", linewidth=0.8); ax.set_axisbelow(True)
handles = [plt.Rectangle((0, 0), 1, 1, color=v[1]) for v in FAM.values()]
ax.legend(handles, [v[0] for v in FAM.values()], loc="lower right", fontsize=10, frameon=False)
ax.set_title("网络类声源定位论文被引次数：最高的是 SELDnet（CRNN）", fontsize=13, color="#134074",
             loc="left", fontweight="bold", pad=10)
fig.text(0.01, 0.01, "经典方法对照：MUSIC 16103、GCC-PHAT 5200、SRP-PHAT 842（同一数据库）。新方法（D 族）发表晚，被引少不代表效果差。",
         fontsize=9, color="#5A6B7D")
fig.tight_layout(rect=(0, 0.03, 1, 1))
out = os.path.join(ROOT, "figures", "ssl_model_citations.png")
fig.savefig(out, facecolor="white")
print("saved", out)
