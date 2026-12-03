# -*- coding: utf-8 -*-
"""汇总研究 G（方案复核）：out/scheme_review.json（+ _head）→ out/scheme_review_summary.json / .txt。
每个方案：测向 ≤10° 比例（含 95% 置信区间）、拾音（5 个预设波束按测向 / 稳健 MVDR，各噪声条件）、早期语音损失、按房间与距离分组；
A2 对话：单跟踪 vs 双跟踪，第一次开口（第 1、2 段）与再次开口（第 3、4 段）分开统计。
运行：python scripts/summarize_scheme_review.py
"""
import json, os, sys
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")


def ci(k, n):
    """Wilson 95% 区间（百分比）。"""
    if n == 0:
        return [None, None]
    p, z = k / n, 1.96
    c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def m(vals):
    v = [x for x in vals if x is not None]
    return round(float(np.mean(v)), 2) if v else None


def a1_stats(rows):
    out = {"n": len(rows)}
    for cn in ("无回声", "下方", "下方−10", "两侧"):
        e = [r[f"doa_err[{cn}]"] for r in rows if f"doa_err[{cn}]" in r]
        if e:
            k = int(sum(x <= 10 for x in e)); out[f"doa10[{cn}]"] = round(100 * k / len(e), 1); out[f"doa10_ci[{cn}]"] = ci(k, len(e))
            out[f"doa20[{cn}]"] = round(100 * float(np.mean(np.array(e) <= 20)), 1)
            out[f"doa_med[{cn}]"] = round(float(np.median(e)), 1)
        for mth in ("不可转向", "离散5 · 测向", "连续 · 测向", "连续 · 理想", "MVDR · 实际"):
            for key in ("g", "gER"):
                v = m([r.get(f"{key}[{mth}][{cn}]") for r in rows])
                if v is not None:
                    out[f"{key}[{mth}][{cn}]"] = v
        v = m([r.get(f"tle[MVDR · 实际][{cn}]") for r in rows])
        if v is not None:
            out[f"tle[MVDR][{cn}]"] = v
        el = [r[f"el_err[{cn}]"] for r in rows if f"el_err[{cn}]" in r]
        if el:
            out[f"el10[{cn}]"] = round(100 * float(np.mean(np.array(el) <= 10)), 1)
    return out


def a2_stats(rows, cond):
    out = {}
    rr = [r for r in rows if r["cond"] == cond]
    out["n_turns"] = len(rr) * 4
    for mth in ("理想", "不可转向", "连续 · 测向", "离散5 · 测向", "双跟踪 · 快切", "双跟踪 · 能量"):
        for grp, segs in (("首次", (1, 2)), ("再次", (3, 4))):
            for tag in ("0–0.5s", "0.5–2s"):
                out[f"gER[{mth}][{grp}][{tag}]"] = m([r.get(f"gER[{mth}][{s}][{tag}]") for r in rr for s in segs])
            if mth not in ("理想", "不可转向"):
                ds = [r.get(f"delay[{mth}][{s}]") for r in rr for s in segs]
                ok = [d for d in ds if d is not None]
                out[f"miss2s[{mth}][{grp}]"] = round(100 * (1 - len(ok) / max(len(ds), 1)), 1)
                out[f"delay_med[{mth}][{grp}]"] = round(float(np.median(ok)), 2) if ok else None
    return out


def main():
    res = {}
    for tag in ("", "_head", "_span75"):
        fn = os.path.join(OUT, f"scheme_review{tag}.json")
        if not os.path.exists(fn):
            continue
        d = json.load(open(fn, encoding="utf-8"))
        by = defaultdict(list)
        for r in d["A1"]:
            by[r["array"]].append(r)
        S = {"setup": d["setup"], "rooms": d["rooms"], "all": {}, "by_layout": {}, "by_dist": {}, "A2": {}}
        for nm, rows in by.items():
            S["all"][nm] = a1_stats(rows)
            S["by_layout"][nm] = {lay: a1_stats([r for r in rows if r["layout"] == lay]) for lay in d["setup"]["layouts"]}
            bins = [(0, 2), (2, 4), (4, 6), (6, 8), (8, 20)]
            S["by_dist"][nm] = {f"{lo}–{hi} m": a1_stats([r for r in rows if lo <= r["dist"] < hi]) for lo, hi in bins}
        by2 = defaultdict(list)
        for r in d["A2"]:
            by2[r["array"]].append(r)
        for nm, rows in (by2.items() if d["A2"] else []):
            S["A2"][nm] = {c: a2_stats(rows, c) for c in ("无回声", "下方")}
            S["A2"][nm]["by_layout"] = {lay: a2_stats([r for r in rows if r["layout"] == lay], "无回声") for lay in d["setup"]["layouts"]}
        # 房间统计
        R = defaultdict(list)
        for r in d["rooms"]:
            R[r["layout"]].append(r)
        S["room_stats"] = {lay: {"n": len(v), "L": [round(min(x["dims"][0] for x in v), 1), round(max(x["dims"][0] for x in v), 1)],
                                 "W": [round(min(x["dims"][1] for x in v), 1), round(max(x["dims"][1] for x in v), 1)],
                                 "area_mean": round(float(np.mean([x["dims"][0] * x["dims"][1] for x in v])), 1)} for lay, v in R.items()}
        dist = defaultdict(list)
        for r in d["A1"]:
            if r["array"] == list(by)[0]:
                dist[r["layout"]].append(r["dist"])
        for lay, v in dist.items():
            S["room_stats"][lay]["dist_p10_50_90"] = [round(float(np.percentile(v, q)), 1) for q in (10, 50, 90)]
        res[tag or "main"] = S
    # 敏感性运行与主运行的同房间对照（相同种子 = 相同房间与座位）
    if "main" in res:
        dm = json.load(open(os.path.join(OUT, "scheme_review.json"), encoding="utf-8"))
        for key in ("_head", "_span75"):
            if key not in res:
                continue
            seeds = {r["seed"] for r in res[key]["rooms"]}
            res[key]["main_same_rooms"] = {}
            for nm in res[key]["all"]:
                rows = [r for r in dm["A1"] if r["array"] == nm and r["seed"] in seeds]
                res[key]["main_same_rooms"][nm] = a1_stats(rows)
    json.dump(res, open(os.path.join(OUT, "scheme_review_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 文本
    L = []
    for key, S in res.items():
        L.append(f"===== {key}（{S['setup']['layouts']}，每种尺寸 {S['setup']['rooms_per_size_layout']} 间；头部指向性 {S['setup']['head']}）=====")
        L.append(f"房间：{S['room_stats']}")
        L.append("方案 | 测向≤10° 无回声 [CI] / 下方 / 下方−10 / 两侧 | 5波束按测向 g：无回声/下方/下方−10/两侧 | gER 无回声 | MVDR g 无回声/下方 | MVDR 早期损失 | 竖直阵仰角≤10°")
        for nm, s in S["all"].items():
            L.append(f"{nm} | {s.get('doa10[无回声]')} {s.get('doa10_ci[无回声]')} / {s.get('doa10[下方]')} / {s.get('doa10[下方−10]')} / {s.get('doa10[两侧]')} | "
                     f"{s.get('g[离散5 · 测向][无回声]')}/{s.get('g[离散5 · 测向][下方]')}/{s.get('g[离散5 · 测向][下方−10]')}/{s.get('g[离散5 · 测向][两侧]')} | "
                     f"{s.get('gER[离散5 · 测向][无回声]')} | {s.get('g[MVDR · 实际][无回声]')}/{s.get('g[MVDR · 实际][下方]')} | {s.get('tle[MVDR][无回声]')} | {s.get('el10[无回声]')}")
        L.append("-- 按房间：测向≤10°（无回声）/ 5波束 g（下方）/ MVDR g（无回声）")
        for nm in S["by_layout"]:
            L.append(nm + " | " + " ; ".join(f"{lay} {v.get('doa10[无回声]')}% / {v.get('g[离散5 · 测向][下方]')} / {v.get('g[MVDR · 实际][无回声]')}" for lay, v in S["by_layout"][nm].items()))
        L.append("-- 按距离：测向≤10°（无回声）")
        for nm in S["by_dist"]:
            L.append(nm + " | " + " ; ".join(f"{b} {v.get('doa10[无回声]')}%(n={v['n']})" for b, v in S["by_dist"][nm].items()))
        L.append("-- A2 对话（无回声）：gER 0–0.5 s 首次 / 再次；2 s 内未对准 首次 / 再次；对准时间中位 再次")
        for nm, s in S["A2"].items():
            x = s["无回声"]
            L.append(nm + " | " + " ; ".join(f"{mth} {x.get(f'gER[{mth}][首次][0–0.5s]')}/{x.get(f'gER[{mth}][再次][0–0.5s]')} 未对准 {x.get(f'miss2s[{mth}][首次]')}/{x.get(f'miss2s[{mth}][再次]')} 延迟 {x.get(f'delay_med[{mth}][再次]')}"
                                              for mth in ("理想", "连续 · 测向", "双跟踪 · 快切", "双跟踪 · 能量")))
        L.append("-- A2 对话（双讲）")
        for nm, s in S["A2"].items():
            x = s["下方"]
            L.append(nm + " | " + " ; ".join(f"{mth} {x.get(f'gER[{mth}][首次][0–0.5s]')}/{x.get(f'gER[{mth}][再次][0–0.5s]')} 未对准 {x.get(f'miss2s[{mth}][首次]')}/{x.get(f'miss2s[{mth}][再次]')}"
                                              for mth in ("理想", "连续 · 测向", "双跟踪 · 快切", "双跟踪 · 能量")))
    open(os.path.join(OUT, "scheme_review_summary.txt"), "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
