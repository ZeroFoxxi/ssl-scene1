"""方案复核补充：6 麦里“5 麦环形 + 圆心 1 麦”（学术会议数据集常见的环形 + 圆心构型）与 6 麦水平环形 r5 同房间配对比较。
输入：out/scheme_review_center.json（run_scheme_review.py --tag _center，与主运行相同种子 = 相同房间与座位）
输出：out/scheme_review_center_summary.json
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from summarize_scheme_review import a1_stats, paired, CONDS, OUT

R5, C51 = "摄像头模组 · 6 麦水平环形 r5", "摄像头模组 · 5 麦环形 r5 + 圆心 1 麦"


def main():
    d = json.load(open(os.path.join(OUT, "scheme_review_center.json"), encoding="utf-8"))
    dm = json.load(open(os.path.join(OUT, "scheme_review.json"), encoding="utf-8"))
    rows = {nm: [r for r in d["A1"] if r["array"] == nm] for nm in (R5, C51)}
    res = {"setup": d["setup"], "all": {nm: a1_stats(rr) for nm, rr in rows.items()}, "pairs": {}}
    for cn in CONDS:
        v = paired(rows[C51], rows[R5], f"doa_err[{cn}]", lambda x: 100.0 * (x <= 10))
        if v:
            res["pairs"][f"doa10[{cn}]"] = v
        for mth in ("离散5 · 测向", "MVDR · 实际"):
            v = paired(rows[C51], rows[R5], f"g[{mth}][{cn}]")
            if v:
                res["pairs"][f"g[{mth}][{cn}]"] = v
    # 按会议室类型（正文重点看中型会议室，即 layout = 长桌）
    res["by_layout"] = {}
    for lay in d["setup"]["layouts"]:
        rl = {nm: [r for r in rr if r["layout"] == lay] for nm, rr in rows.items()}
        blk = {"all": {nm: a1_stats(rr) for nm, rr in rl.items()}, "pairs": {}}
        for cn in CONDS:
            v = paired(rl[C51], rl[R5], f"doa_err[{cn}]", lambda x: 100.0 * (x <= 10))
            if v:
                blk["pairs"][f"doa10[{cn}]"] = v
            for mth in ("离散5 · 测向", "MVDR · 实际"):
                v = paired(rl[C51], rl[R5], f"g[{mth}][{cn}]")
                if v:
                    blk["pairs"][f"g[{mth}][{cn}]"] = v
        res["by_layout"][lay] = blk
    # 复现检查：本次 r5 与主运行 r5 应逐样本一致
    main_r5 = [r for r in dm["A1"] if r["array"] == R5]
    res["check_r5_vs_main"] = {k: paired(rows[R5], main_r5, k) for k in ("doa_err[无回声]", "g[离散5 · 测向][下方]")}
    json.dump(res, open(os.path.join(OUT, "scheme_review_center_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for nm, s in res["all"].items():
        print(nm, {k: s.get(k) for k in ("doa10[无回声]", "doa10[下方]", "doa10[两侧]", "doa10[下方·晚期]", "g[离散5 · 测向][无回声]", "g[离散5 · 测向][下方]", "g[离散5 · 测向][下方·晚期]", "g[MVDR · 实际][无回声]", "g[MVDR · 实际][下方]")})
    for k, v in res["pairs"].items():
        print("5+1 − r5", k, v)
    print("check", res["check_r5_vs_main"])


if __name__ == "__main__":
    main()
