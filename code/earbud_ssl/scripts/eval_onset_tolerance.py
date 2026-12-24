# -*- coding: utf-8 -*-
"""耳机定位：开口时刻给得不准时，测向掉多少（没有唇动时，开口时刻只能靠声音检测，误差会变大）。

测试集：同一批声音（每个场景 500 个），只改"给出的开口时刻"相对真实开口的误差范围：±0.1 / 0.2 / 0.3 / 0.5 s（均匀分布）。
比较：GEVD-MUSIC、v4 小网络（训练时开口误差 ±0.1 s）、v5 小网络（训练时开口误差 ±0.3 s）；都只用声音，不用摄像头。
另按误差的正负分开统计：给早了（窗口里还没开口）和给晚了（背景段里已混进目标声音）的影响不同。
用法：python scripts/eval_onset_tolerance.py --tests "feat_on01 feat_on02 feat_on03 feat_on05" --models "earbud_crnn_*_v4_60000_* earbud_crnn_*_on03_*"
输出：out/earbud_onset.txt / .json
"""
import argparse, glob, json, os, re, sys
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.nn_doa_bin import CRNN, SIZES, decode
from train_earbud_doa_net import predict, angerr, CONDS, WORK


def acc(est, az, k=None):
    ok = angerr(est, az) <= 10
    return round(100 * float(ok.mean() if k is None else ok[k].mean()), 1) if (k is None or k.any()) else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", default="feat_on01 feat_on02 feat_on03 feat_on05")
    ap.add_argument("--models", default="earbud_crnn_*_v4_60000_* earbud_crnn_*_on03_*")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--name", default="earbud_onset")
    a = ap.parse_args()
    torch.set_num_threads(4); dev = torch.device(a.device)
    names = sorted({os.path.basename(f)[:-3] for p in a.models.split() for f in glob.glob(os.path.join(WORK, "models", p + ".pt"))})
    groups = {}
    for n in names:
        groups.setdefault(re.sub(r"_seed\d+$", "", n), []).append(n)
    R = {}; L = ["耳机：开口时刻给得不准时的测向准确率（仿真；只用声音，不用摄像头；每个场景 500 个，误差 ≤10° 的比例，%；网络为两次训练平均）",
                 "列：给出的开口时刻误差范围（均匀分布）→ 四个场景平均；括号里为 S4（两个干扰、SIR 0 dB）", ""]
    tests = [t for t in a.tests.split() if os.path.exists(os.path.join(WORK, t, "test_meta.npz"))]
    head = "方法".ljust(34) + "".join(f"±{json.load(open(os.path.join(WORK, t, 'info.json')))['onset_jitter_s']:.1f} s".ljust(16) for t in tests)
    L.append(head)
    rows = {"GEVD-MUSIC": {}}
    early_late = {}
    for t in tests:
        x = np.load(os.path.join(WORK, t, "test.npy"), mmap_mode="r"); m = dict(np.load(os.path.join(WORK, t, "test_meta.npz")))
        s4 = m["cond"] == 3
        rows["GEVD-MUSIC"][t] = (acc(m["gevd5"], m["az"]), acc(m["gevd5"], m["az"], s4))
        early_late.setdefault("GEVD-MUSIC", {})[t] = (acc(m["gevd5"], m["az"], m["on_err"] < 0), acc(m["gevd5"], m["az"], m["on_err"] > 0))
        for g, ns in groups.items():
            r = []
            for n in ns:
                size = re.match(r"earbud_crnn_([a-z]+)_", n).group(1)
                net = CRNN(in_ch=x.shape[1], n_freq=x.shape[2], **SIZES[size]).to(dev)
                net.load_state_dict(torch.load(os.path.join(WORK, "models", n + ".pt"), map_location="cpu"))
                est = decode(predict(net, x))
                r.append((acc(est, m["az"]), acc(est, m["az"], s4), acc(est, m["az"], m["on_err"] < 0), acc(est, m["az"], m["on_err"] > 0)))
            r = np.array(r).mean(0)
            rows.setdefault(g, {})[t] = (round(float(r[0]), 1), round(float(r[1]), 1))
            early_late.setdefault(g, {})[t] = (round(float(r[2]), 1), round(float(r[3]), 1))
            print(t, g, rows[g][t], flush=True)
    for g, v in rows.items():
        L.append(g.ljust(34) + "".join(f"{v[t][0]:.1f}（{v[t][1]:.1f}）".ljust(16) for t in tests))
    L += ["", "按误差正负分开（四个场景平均）：给早了 / 给晚了"]
    for g, v in early_late.items():
        L.append(g.ljust(34) + "".join(f"{v[t][0]:.1f} / {v[t][1]:.1f}".ljust(16) for t in tests))
    R = {"rows": rows, "early_late": early_late, "models": groups, "tests": tests}
    s = "\n".join(L); print("\n" + s)
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    open(os.path.join(ROOT, "out", a.name + ".txt"), "w", encoding="utf-8").write(s + "\n")
    json.dump(R, open(os.path.join(ROOT, "out", a.name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
