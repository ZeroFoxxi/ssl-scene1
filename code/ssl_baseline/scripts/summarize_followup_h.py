# -*- coding: utf-8 -*-
"""研究 H 汇总：out/followup_h.json → out/followup_h_summary.json / .txt，图 out/fig_followup_h1.png。

差值的 95% 区间按房间整体重抽样（同一房间的样本一起抽，2000 次）。
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = sys.argv[1] if len(sys.argv) > 1 else ""
D = json.load(open(os.path.join(ROOT, "out", f"followup_h{TAG}.json"), encoding="utf-8"))
SEP_BINS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 90), (90, 180)]
rng = np.random.default_rng(0)
lines = []


def P(*a):
    s = " ".join(str(x) for x in a); lines.append(s); print(s)


def boot(rows, f, n=2000):
    """rows：样本列表；f(rows) → 数值。按 seed 分组整体重抽样，返回 [均值, 下限, 上限]。"""
    by = {}
    for r in rows:
        by.setdefault(r["seed"], []).append(r)
    keys = list(by)
    est = f(rows)
    bs = []
    for _ in range(n):
        pick = rng.choice(len(keys), len(keys), replace=True)
        bs.append(f([r for k in pick for r in by[keys[k]]]))
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return [round(float(est), 2), round(float(lo), 2), round(float(hi), 2)]


mean = lambda k: (lambda rr: float(np.nanmean([r[k] for r in rr if k in r])))
diff = lambda a, b: (lambda rr: float(np.nanmean([r[a] - r[b] for r in rr if a in r and b in r])))
acc = lambda k, th=10: (lambda rr: float(np.mean([r[k] <= th for r in rr if k in r])))
frac = lambda k: (lambda rr: float(np.mean([r[k] for r in rr if k in r])))
out = {"rooms": len(D["rooms"]), "absorbing_ok": int(sum(r["absorbing_ok"] for r in D["rooms"]))}
P(f"房间 {out['rooms']}（前墙吸声对照成功 {out['absorbing_ok']}）；H1 {len(D['H1'])} 行，H2 {len(D['H2'])} 行，H3 {len(D['H3'])} 行")

# ===== H1 =====
H1 = D["H1"]
M1 = ["可转向 · 真实", "固定5 · 理想", "固定5 · GEVD", "固定5 · SRP", "MVDR · 开口前", "MVDR · 开口前 · GEVD", "MVDR · 上限", "LCMV · 零点"]
out["H1"] = {}
P("\n=== H1 两人同时说（输入 SIR 0 dB）：对干扰人的 SIR 提升 gi / 合计 g / 早期语音变化 tle（dB），测向 ≤10° ===")
for arr in sorted({r["array"] for r in H1}):
    A = [r for r in H1 if r["array"] == arr]
    out["H1"][arr] = {}
    P(f"\n[{arr}]  n={len(A)}")
    for lo, hi in SEP_BINS + [(0, 180)]:
        S = [r for r in A if lo <= r["sep"] < hi]
        if len(S) < 10:
            continue
        d = {"n": len(S), "doa_gevd": round(acc("err_gevd")(S), 3), "doa_srp": round(acc("err_srp")(S), 3),
             "srp_to_interf": round(frac("srp_to_interf")(S), 3), "gevd_to_interf": round(frac("gevd_to_interf")(S), 3)}
        for m in M1:
            d[m] = {"gi": round(mean(f"g[{m}][人]")(S), 2), "g": round(mean(f"g[{m}][合计]")(S), 2),
                    "tle": round(mean(f"tle[{m}]")(S), 2) if m != "可转向 · 真实" else 0.0}
        d["MVDR开口前−固定5理想[gi]"] = boot(S, diff("g[MVDR · 开口前][人]", "g[固定5 · 理想][人]"))
        d["MVDR开口前·GEVD−固定5·GEVD[gi]"] = boot(S, diff("g[MVDR · 开口前 · GEVD][人]", "g[固定5 · GEVD][人]"))
        out["H1"][arr][f"{lo}-{hi}"] = d
        P(f"  相隔 {lo:>3}–{hi:<3}° n={len(S):4d} | 测向 GEVD {d['doa_gevd']:.0%} SRP {d['doa_srp']:.0%}（SRP 被拉向干扰人 {d['srp_to_interf']:.0%}）")
        P("     " + "  ".join(f"{m}: gi {d[m]['gi']:+.1f} g {d[m]['g']:+.1f} tle {d[m]['tle']:+.1f}" for m in M1))
        P(f"     MVDR 开口前 − 固定5 理想（gi）{d['MVDR开口前−固定5理想[gi]']}；实际可实现（GEVD 指向）− 固定5 GEVD：{d['MVDR开口前·GEVD−固定5·GEVD[gi]']}")

# ===== H2 =====
H2 = D["H2"]
out["H2"] = {}
P("\n=== H2 前墙反射 ===")
for arr in sorted({r["array"] for r in H2}):
    A = [r for r in H2 if r["array"] == arr]
    d = {"n": len(A), "beta_mean": round(float(np.mean([r["beta"] for r in A])), 3)}
    for cond in ["空调", "回声下方", "回声两侧", "合计无回声", "合计下方", "合计两侧"]:
        d[cond] = {"SD0": round(mean(f"g[SD0][{cond}]")(A), 2),
                   "镜像·真值β−SD0": boot(A, diff(f"g[镜像·真值β][{cond}]", f"g[SD0][{cond}]")),
                   "镜像·β0.7−SD0": boot(A, diff(f"g[镜像·β0.7][{cond}]", f"g[SD0][{cond}]")),
                   "前墙吸声SD0−反射SD0": boot(A, diff(f"吸声·g[SD0][{cond}]", f"g[SD0][{cond}]"))}
    d["tle"] = {m: round(mean(f"tle[{m}]")(A), 2) for m in ("镜像·真值β", "镜像·β0.7")}
    d["doa_acc10"] = {"反射": round(acc("doa_err")(A), 3), "前墙吸声": round(acc("吸声·doa_err")(A), 3),
                      "差（吸声−反射）": boot(A, lambda rr: float(np.mean([r["吸声·doa_err"] <= 10 for r in rr if "吸声·doa_err" in r]) - np.mean([r["doa_err"] <= 10 for r in rr if "吸声·doa_err" in r])))}
    out["H2"][arr] = d
    P(f"\n[{arr}] n={len(A)}，前墙反射系数均值 β={d['beta_mean']}")
    for cond in ["空调", "回声下方", "回声两侧", "合计无回声", "合计下方", "合计两侧"]:
        c = d[cond]
        P(f"  {cond:6s} SD0 {c['SD0']:+.2f} | 镜像·真值β−SD0 {c['镜像·真值β−SD0']} | 镜像·β0.7−SD0 {c['镜像·β0.7−SD0']} | 前墙吸声−反射 {c['前墙吸声SD0−反射SD0']}")
    P(f"  早期语音变化 {d['tle']}；测向 ≤10°：反射 {d['doa_acc10']['反射']:.1%}，前墙吸声 {d['doa_acc10']['前墙吸声']:.1%}，差 {d['doa_acc10']['差（吸声−反射）']}")

# ===== H3 =====
H3 = D["H3"]
out["H3"] = {"room": {}}
designs = [k[2:-len("][合计下方]")] for k in H3[0] if k.startswith("g[") and k.endswith("][合计下方]")]
P("\n=== H3 环形差分（频率不变）vs 稳健超指向（6 麦环形 r5，失配 1 dB / 5°）===")
for dn in designs:
    d = {cond: round(mean(f"g[{dn}][{cond}]")(H3), 2) for cond in ["空调", "回声下方", "回声两侧", "合计无回声", "合计下方", "合计两侧", "扩散"]}
    if dn != "SD0":
        d["合计下方−SD0"] = boot(H3, diff(f"g[{dn}][合计下方]", "g[SD0][合计下方]"))
        d["合计无回声−SD0"] = boot(H3, diff(f"g[{dn}][合计无回声]", "g[SD0][合计无回声]"))
        d["tle"] = round(mean(f"tle[{dn}]")(H3), 2)
    out["H3"]["room"][dn] = d
    P(f"  {dn:14s} " + " ".join(f"{k} {v:+.2f}" for k, v in d.items() if not isinstance(v, list) and k != "tle")
      + (f" | 合计下方−SD0 {d['合计下方−SD0']} 合计无回声−SD0 {d['合计无回声−SD0']} tle {d['tle']:+.2f}" if dn != "SD0" else ""))
FF = json.load(open(os.path.join(ROOT, "out", "followup_h_free.json"), encoding="utf-8"))
out["H3"]["free"] = FF
P("  自由场（转向 0°）：DI 均值 / 最小 WNG / DI@500,1k,2k,4k / −3 dB 范围（含栅瓣）@500,1k,2k,4k / 0.5–4 kHz 宽度标准差")
for dn, v in FF.items():
    z = v["0"]
    P(f"   {dn:14s} DI {z['DI_mean_dB']:+.1f} WNGmin {z['WNG_min_dB']:+.1f} DI {list(z['DI_dB'].values())} BW {list(z['BW3_deg'].values())} std {z['BW3_std_deg_0.5-4k']}")

json.dump(out, open(os.path.join(ROOT, "out", f"followup_h_summary{TAG}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "out", f"followup_h_summary{TAG}.txt"), "w", encoding="utf-8").write("\n".join(lines))

# ===== 图：H1 拾音随两人相隔 =====
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for nm in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(nm in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [nm]; break
plt.rcParams["axes.unicode_minus"] = False
arrs = [a for a in ["摄像头模组 · 6 麦环形 r5 cm", "摄像头模组 · 4 麦小环 r5 cm", "下边框 · 6 麦线阵 17.5 cm"] if a in out["H1"]]
fig, axs = plt.subplots(1, len(arrs), figsize=(4.6 * len(arrs), 3.8), sharey=True)
show = [("固定5 · 理想", "#8DA9C4", "-"), ("固定5 · GEVD", "#134074", "-"), ("MVDR · 开口前", "#E07B39", "-"),
        ("MVDR · 开口前 · GEVD", "#E07B39", "--"), ("MVDR · 上限", "#C0392B", ":"), ("LCMV · 零点", "#6B7785", "-.")]
for ax, arr in zip(np.atleast_1d(axs), arrs):
    bins = [b for b in out["H1"][arr] if b != "0-180"]
    x = [np.mean([float(v) for v in b.split("-")]) for b in bins]
    for m, col, ls in show:
        ax.plot(x, [out["H1"][arr][b][m]["gi"] for b in bins], ls, color=col, marker="o", ms=4, label=m)
    ax.axhline(0, color="#999", lw=0.8)
    ax.set_title(arr, fontsize=10.5); ax.set_xlabel("两人相隔（°，按区间中点）"); ax.grid(alpha=0.3)
np.atleast_1d(axs)[0].set_ylabel("对另一人的 SIR 提升（dB）")
hs, ls_ = np.atleast_1d(axs)[0].get_legend_handles_labels()
fig.suptitle("两人同时说：波束对另一人的压制随两人相隔变化（120 间会议室仿真，麦克风误差 1 dB / 5°）", fontsize=11)
fig.tight_layout(rect=(0, 0.09, 1, 1))
fig.legend(hs, ls_, loc="lower center", ncol=len(show), fontsize=8.5, frameon=False)
fig.savefig(os.path.join(ROOT, "out", f"fig_followup_h1{TAG}.png"), dpi=160, bbox_inches="tight")
print("saved")
