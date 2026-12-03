# -*- coding: utf-8 -*-
"""汇总 run_beam_steering.py 的结果（研究 A：波束怎么转）。
输出 out/beam_steering_summary.json 与 .txt。数字是各样本 dB 值的平均（括号内为 95% 置信区间半宽）。
运行：python scripts/summarize_beam_steering.py
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
A1_METHODS = ["不可转向", "离散3 · 理想", "离散3 · 测向", "离散3 · 能量", "离散5 · 理想", "离散5 · 测向", "离散5 · 能量",
              "离散8 · 理想", "离散8 · 测向", "离散8 · 能量", "连续 · 理想", "连续 · 测向", "连续 · 偏10°", "连续 · 偏20°",
              "MVDR · 理想", "MVDR · 实际", "MVDR · 实际无约束", "MVDR · 离散5", "MPDR · 含说话人"]
A2_METHODS = ["理想", "不可转向", "离散5 · 能量", "离散5 · 测向", "连续 · 测向", "MVDR · 测向"]
AZ_BINS = [(0, 15), (15, 30), (30, 45), (45, 66)]


def ms(v):
    v = np.asarray([x for x in v if x is not None], float)
    if len(v) == 0:
        return None
    return {"mean": round(float(v.mean()), 2), "ci": round(float(1.96 * v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0, 2), "n": int(len(v))}


def a1_block(rows):
    out = {}
    for m in A1_METHODS:
        d = {}
        for key, k in (("合计无回声", f"g[{m}][无回声]"), ("早期损失无回声", f"tle[{m}][无回声]"), ("早期损失下方", f"tle[{m}][下方]"),
                       ("选对无回声", f"hit[{m}][无回声]"), ("合计下方", f"g[{m}][下方]"), ("合计两侧", f"g[{m}][两侧]"), ("空调", f"ga[{m}]"), ("回声下方", f"ge[{m}]"),
                       ("另一人", f"gi[{m}]"), ("扩散", f"gd[{m}]"), ("早期/扩散", f"gdE[{m}]"), ("早期/空调", f"gaE[{m}]"), ("早期/另一人", f"giE[{m}]"),
                       ("早期/噪声无回声", f"gE[{m}][无回声]"), ("早期/(噪声+晚混)无回声", f"gER[{m}][无回声]"), ("早期/(噪声+晚混)下方", f"gER[{m}][下方]"),
                       ("早期低频无回声", f"gEL[{m}]"), ("早期高频无回声", f"gEH[{m}]"), ("目标损失下方", f"tl[{m}][下方]"), ("选对下方", f"hit[{m}][下方]"), ("选对两侧", f"hit[{m}][两侧]")):
            v = [r.get(k) for r in rows if k in r]
            if v:
                d[key] = ms(v)
        if d:
            out[m] = d
    for cnd in ("无回声", "下方"):
        e = [r.get(f"doa_err[{cnd}]") for r in rows if f"doa_err[{cnd}]" in r]
        if e:
            e = np.asarray(e, float)
            out[f"_测向{cnd}"] = {"≤10°": round(float((e <= 10).mean() * 100), 1), "中位误差": round(float(np.median(e)), 1), "n": int(len(e))}
    return out


def main():
    d = json.load(open(os.path.join(OUT, "beam_steering.json"), encoding="utf-8"))
    A1, A2, arrays = d["A1"], d["A2"], list(d["setup"]["arrays"])
    # 补跑（同一批房间与座位）：2 麦；上边框 4 麦线阵、两端 6 麦（让摆放页也用本仿真）
    for p2 in (os.path.join(OUT, "beam_steering_2mic.json"), os.path.join(OUT, "beam_steering_place.json")):
        if not os.path.exists(p2):
            continue
        d2 = json.load(open(p2, encoding="utf-8"))
        A1, A2 = A1 + d2["A1"], A2 + d2["A2"]; arrays += [a for a in d2["setup"]["arrays"] if a not in arrays]
    layouts = d["setup"]["layouts"]
    S = {"setup": d["setup"], "A1": {}, "A1_by_az": {}, "A2": {}, "az_dist": {}}
    for lay in layouts + ["全部"]:
        rl = [r for r in A1 if lay == "全部" or r["layout"] == lay]
        a = np.abs([r["az"] for r in rl if r["array"] == arrays[0]])
        S["az_dist"][lay] = {"p50": round(float(np.percentile(a, 50)), 1), "p90": round(float(np.percentile(a, 90)), 1),
                             ">30°%": round(float((a > 30).mean() * 100), 1), "n": int(len(a))}
        for arr in arrays:
            S["A1"][f"{lay}|{arr}"] = a1_block([r for r in rl if r["array"] == arr])
            for lo, hi in AZ_BINS:
                rb = [r for r in rl if r["array"] == arr and lo <= abs(r["az"]) < hi]
                if len(rb) >= 10:
                    S["A1_by_az"][f"{lay}|{arr}|{lo}-{hi}"] = a1_block(rb)
        for cnd, arr in [(c_, a_) for c_ in ("无回声", "下方") for a_ in arrays]:
            rb = [r for r in A2 if (lay == "全部" or r["layout"] == lay) and r["array"] == arr and r["cond"] == cnd]
            if not rb:
                continue
            blk = {}
            for m in A2_METHODS:
                x = {"0–0.5s": ms([r[f"g[{m}][0–0.5s]"] for r in rb]), "0.5–2s": ms([r[f"g[{m}][0.5–2s]"] for r in rb]),
                     "ER 0–0.5s": ms([r.get(f"gER[{m}][0–0.5s]") for r in rb]), "ER 0.5–2s": ms([r.get(f"gER[{m}][0.5–2s]") for r in rb])}
                k = f"delay[{m}]"
                if k in rb[0]:
                    dl = [r[k] for r in rb]
                    ok = np.asarray([v for v in dl if v is not None], float)
                    x["延迟中位s"] = round(float(np.median(ok)), 2) if len(ok) else None
                    x["延迟≤0.5s%"] = round(float(np.mean([v is not None and v <= 0.5 for v in dl]) * 100), 1)
                    x["2s内未对上%"] = round(float(np.mean([v is None for v in dl]) * 100), 1)
                blk[m] = x
            S["A2"][f"{lay}|{cnd}|{arr}"] = blk
    json.dump(S, open(os.path.join(OUT, "beam_steering_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    L = []
    L.append("说话人方位分布：" + "；".join(f"{k} 中位 {v['p50']}°、90% 在 {v['p90']}° 内、>30° 占 {v['>30°%']}%" for k, v in S["az_dist"].items()))
    for lay in layouts + ["全部"]:
        L.append(f"\n===== A1 单人静态 · {lay}（信噪比提升 dB：无回声 / 回声下方 / 回声两侧 | 分项 空调 / 回声下方 / 另一人 / 扩散 | 早期语音对各干扰 | 早期语音损失 无回声 / 下方 | 选对率 无回声 / 下方）=====")
        for arr in arrays:
            b = S["A1"][f"{lay}|{arr}"]
            L.append(f"-- {arr}" + "".join(f"  测向（{c_}）≤10° {b['_测向' + c_]['≤10°']}%，中位 {b['_测向' + c_]['中位误差']}°" for c_ in ("无回声", "下方") if "_测向" + c_ in b))
            for m in A1_METHODS:
                if m not in b:
                    continue
                x = b[m]; g = lambda k: f"{x[k]['mean']:6.2f}" if k in x else "   —  "
                hit = f"  选对 {x['选对无回声']['mean'] * 100:4.0f}%/{x['选对下方']['mean'] * 100:4.0f}%" if "选对下方" in x else ""
                L.append(f"   {m:<14s} {g('合计无回声')} {g('合计下方')} {g('合计两侧')} | {g('空调')} {g('回声下方')} {g('另一人')} {g('扩散')} | 早期: 扩散 {g('早期/扩散')} 空调 {g('早期/空调')} 另一人 {g('早期/另一人')} 噪声+晚混 {g('早期/(噪声+晚混)无回声')} {g('早期/(噪声+晚混)下方')} | 早期损失 {g('早期损失无回声')} {g('早期损失下方')}{hit}")
    L.append("\n===== A1 按方位分段（信噪比提升 无回声 / 回声下方）=====")
    for key, b in S["A1_by_az"].items():
        lay, arr, rng_ = key.split("|")
        if arr not in ("摄像头模组 · 6 麦环形 r5 cm", "下边框 · 6 麦线阵 17.5 cm", "摄像头模组 · 4 麦小环 r5 cm"):
            continue
        n = b["不可转向"]["合计无回声"]["n"]
        L.append(f"{lay} {arr} |方位| {rng_}°（n={n}）: " + "；".join(
            f"{m} {b[m]['合计无回声']['mean']:.1f}/{b[m]['合计下方']['mean']:.1f}/扩散{b[m]['早期/扩散']['mean']:.1f}" for m in ("不可转向", "离散5 · 能量", "离散5 · 测向", "连续 · 测向", "连续 · 理想", "MVDR · 实际", "MVDR · 理想") if m in b))
    for lay in layouts + ["全部"]:
        L.append(f"\n===== A2 换人 · {lay}（B 开口后 0–0.5 s / 0.5–2 s 信噪比提升，括号内为早期语音 / (噪声 + 晚期混响)；延迟中位、≤0.5 s 比例、2 s 内未对上）=====")
        for cnd, arr in [(c_, a_) for c_ in ("无回声", "下方") for a_ in arrays]:
            key = f"{lay}|{cnd}|{arr}"
            if key not in S["A2"]:
                continue
            L.append(f"-- [{cnd}] {arr}（n={S['A2'][key]['理想']['0–0.5s']['n']}）")
            for m, x in S["A2"][key].items():
                dl = f"  延迟 {x['延迟中位s']} s，≤0.5 s {x['延迟≤0.5s%']}%，未对上 {x['2s内未对上%']}%" if "延迟中位s" in x else ""
                L.append(f"   {m:<12s} {x['0–0.5s']['mean']:6.2f} {x['0.5–2s']['mean']:6.2f}  ({x['ER 0–0.5s']['mean']:5.2f} {x['ER 0.5–2s']['mean']:5.2f}){dl}")
    open(os.path.join(OUT, "beam_steering_summary.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
