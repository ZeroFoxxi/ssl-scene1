# -*- coding: utf-8 -*-
"""学术界声源定位论文统计图：读 01_场景一_摄像头声源定位/竞品调研/学术界_论文统计_声源定位_2024-2026.csv，
输出 figures/fig_lit_doa_classes.png（左：各年神经 / 混合 / 经典占比；右：方法细分篇数）。"""
import csv, os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "01_场景一_摄像头声源定位", "竞品调研", "学术界_论文统计_声源定位_2024-2026.csv")
OUT = os.path.join(ROOT, "figures", "fig_lit_doa_classes.png")
for nm in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(nm in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [nm]; break
plt.rcParams["axes.unicode_minus"] = False
COL = {"神经": "#E07B39", "混合": "#E8B04B", "经典": "#134074", "其他": "#9AA5B1"}

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.2), gridspec_kw={"width_ratios": [1, 1.5]})
years = ["2024", "2025", "2026"]
bottom = [0.0] * 3
for big in ["经典", "混合", "神经", "其他"]:
    vals = []
    for y in years:
        Y = [r for r in rows if r["年份"] == y]
        vals.append(100 * sum(r["大类"] == big for r in Y) / len(Y))
    a1.bar(years, vals, bottom=bottom, color=COL[big], label=big, width=0.6)
    for i, v in enumerate(vals):
        if v >= 6:
            a1.text(i, bottom[i] + v / 2, f"{v:.0f}%", ha="center", va="center", color="white", fontsize=9.5)
    bottom = [b + v for b, v in zip(bottom, vals)]
for i, y in enumerate(years):
    a1.text(i, 101.5, f"{sum(r['年份'] == y for r in rows)} 篇", ha="center", fontsize=9)
a1.set_ylim(0, 110); a1.set_ylabel("占比（%）"); a1.set_title("各年方法大类占比", fontsize=10.5)
a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=4, fontsize=8.5, frameon=False)
a1.spines[["top", "right"]].set_visible(False)

c = collections.Counter((r["大类"], r["方法"]) for r in rows)
order = sorted(c.items(), key=lambda kv: (["神经", "混合", "经典", "其他"].index(kv[0][0]), -kv[1]))
labels = [k[1] for k, _ in order][::-1]; vals = [v for _, v in order][::-1]; cols = [COL[k[0]] for k, _ in order][::-1]
a2.barh(labels, vals, color=cols)
for i, v in enumerate(vals):
    a2.text(v + 0.6, i, str(v), va="center", fontsize=9)
n_seld = sum(r["方法"] == "神经·其他（多为 SELD）" and "声音事件" in r["任务"] for r in rows)
a2.set_xlabel("篇数"); a2.set_title(f"方法细分（“神经·其他”中 {n_seld} 篇为声音事件检测与定位）", fontsize=10.5)
a2.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"2024–2026 声学顶会 / 期刊中声源定位论文 {len(rows)} 篇：神经网络约六成，经典方法约四成", fontsize=11.5)
fig.tight_layout()
fig.savefig(OUT, dpi=160, bbox_inches="tight")
print("saved", OUT)
