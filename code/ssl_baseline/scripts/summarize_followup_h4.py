# -*- coding: utf-8 -*-
"""研究 H4 汇总：out/followup_h4{tag}.json → out/followup_h4_summary.json / .txt，图 out/fig_followup_h4.png。

用法：python scripts/summarize_followup_h4.py [tag ...]   （默认 "" 与存在的 _rt03、_anechoic）
差值的 95% 区间按随机种子整体重抽样（同一种子的两种屏幕尺寸共用房间与座位，一起抽），2000 次。
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAGS = sys.argv[1:] or [t for t in ("", "_rt03", "_anechoic") if os.path.exists(os.path.join(ROOT, "out", f"followup_h4{t}.json"))]
NAMES = {"": "会议室（RT60 0.30–0.59 s）", "_rt03": "同一批房间，RT60 统一 0.3 s", "_anechoic": "同一批房间，无反射（消声）"}
SEP_BINS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 180), (0, 180)]
M = ["固定5 · 理想", "MVDR · 开口前", "最小功率选择 · 逐时频点 · 真实", "最小功率选择 · 逐频点平滑 · 真实",
     "最小功率选择 · 逐时频点 · GEVD", "最小功率选择 · 逐频点平滑 · GEVD"]
rng = np.random.default_rng(0)
lines, out = [], {}


def P(*a):
    s = " ".join(str(x) for x in a); lines.append(s); print(s)


def boot(rows, f, n=2000):
    by = {}
    for r in rows:
        by.setdefault(r["seed"], []).append(r)
    keys = list(by)
    bs = [f([r for k in rng.choice(len(keys), len(keys)) for r in by[keys[k]]]) for _ in range(n)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return [round(float(f(rows)), 2), round(float(lo), 2), round(float(hi), 2)]


def mean(rr, k):
    """td 在选中的波束与 SD0 相同时为 −∞（无失真），只对有限值求均值。"""
    v = np.array([r[k] for r in rr], float)
    v = v[np.isfinite(v)]
    return float(np.mean(v)) if len(v) else float("nan")
diff = lambda a, b: (lambda rr: float(np.mean([r[a] - r[b] for r in rr])))

for tag in TAGS:
    D = json.load(open(os.path.join(ROOT, "out", f"followup_h4{tag}.json"), encoding="utf-8"))["H4"]
    out[tag] = {}
    P(f"\n=== H4 {NAMES.get(tag, tag)}：{len(D)} 个样本 ===  gi = 对另一人的 SIR 提升；tle = 早期语音变化；td = 目标失真（相对 SD0，越低越好）")
    for arr in sorted({r["array"] for r in D}):
        A = [r for r in D if r["array"] == arr]
        out[tag][arr] = {}
        P(f"\n[{arr}]  n={len(A)}，选中 SD0 的时频点比例 {np.mean([r['选中SD0比例'] for r in A]):.1%}")
        for lo, hi in SEP_BINS:
            S = [r for r in A if lo <= r["sep"] < hi]
            if len(S) < 10:
                continue
            d = {"n": len(S)}
            for m in M:
                d[m] = {k: round(mean(S, f"{k}[{m}][人]" if k == "g" else f"{k}[{m}]"), 2) for k in ("g", "tle", "td")}
            d["平滑·真实 − MVDR"] = boot(S, diff("g[最小功率选择 · 逐频点平滑 · 真实][人]", "g[MVDR · 开口前][人]"))
            d["平滑·真实 − 固定5"] = boot(S, diff("g[最小功率选择 · 逐频点平滑 · 真实][人]", "g[固定5 · 理想][人]"))
            out[tag][arr][f"{lo}-{hi}"] = d
            P(f"  相隔 {lo:>3}–{hi:<3}° n={len(S):4d} | " + "  ".join(f"{m.replace('最小功率选择 · ', '最小·')}: gi {d[m]['g']:+.1f} tle {d[m]['tle']:+.1f} td {d[m]['td']:+.1f}" for m in M))
            P(f"     平滑·真实 − MVDR {d['平滑·真实 − MVDR']}；− 固定5 {d['平滑·真实 − 固定5']}")

json.dump(out, open(os.path.join(ROOT, "out", "followup_h4_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "out", "followup_h4_summary.txt"), "w", encoding="utf-8").write("\n".join(lines))

# ===== 图：6 麦环形，各方法 gi 随相隔，混响 vs 消声 =====
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for nm in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(nm in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [nm]; break
plt.rcParams["axes.unicode_minus"] = False
ARR = "摄像头模组 · 6 麦环形 r5 cm"
show = [("固定5 · 理想", "#134074", "-", "固定 5 波束"), ("MVDR · 开口前", "#E07B39", "-", "稳健 MVDR（开口前）"),
        ("最小功率选择 · 逐频点平滑 · 真实", "#2E8B57", "-", "逐频点最小功率选择"), ("最小功率选择 · 逐频点平滑 · GEVD", "#2E8B57", "--", "同上，按测向指向")]
tags = [t for t in TAGS if ARR in out[t]]
fig, axs = plt.subplots(1, len(tags), figsize=(4.6 * len(tags), 3.9), sharey=True, squeeze=False)
for ax, tag in zip(axs[0], tags):
    bins = [b for b in out[tag][ARR] if b != "0-180"]
    x = [np.mean([float(v) for v in b.split("-")]) for b in bins]
    for m, col, ls, lb in show:
        ax.plot(x, [out[tag][ARR][b][m]["g"] for b in bins], ls, color=col, marker="o", ms=4, label=lb)
    ax.axhline(0, color="#999", lw=0.8); ax.grid(alpha=0.3)
    ax.set_title(NAMES.get(tag, tag), fontsize=10.5); ax.set_xlabel("两人相隔（°，按区间中点）")
axs[0][0].set_ylabel("对另一人的 SIR 提升（dB）")
hs, ls_ = axs[0][0].get_legend_handles_labels()
fig.suptitle("6 麦环形 r5：两人同时说时各方法对另一人的压制（120 间房间仿真，麦克风误差 1 dB / 5°）", fontsize=11)
fig.tight_layout(rect=(0, 0.09, 1, 1))
fig.legend(hs, ls_, loc="lower center", ncol=len(show), fontsize=8.5, frameon=False)
fig.savefig(os.path.join(ROOT, "out", "fig_followup_h4.png"), dpi=160, bbox_inches="tight")
print("saved")
