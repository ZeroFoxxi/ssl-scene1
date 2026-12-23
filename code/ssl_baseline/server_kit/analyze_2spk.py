# -*- coding: utf-8 -*-
"""两人版小网络为什么漏报第二个人（不训练，几分钟内跑完）。
1. 验证集上按"上一位在开口后 0.5 s 里实际出声多久"分组，看漏报集中在哪里；
2. 报出门限只在验证集上选（误报 ≤ 3% 的前提下两人都对最高），再看测试集。门限 0.5 的原结果同时列出。
运行（在 code/ssl_baseline 下）：python3 server_kit/analyze_2spk.py      结果：out/two_speaker_analysis.txt"""
import glob, json, os, sys
import numpy as np
import torch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from ssl_baseline.nn_doa import CRNN2, SIZES, decode
from ssl_baseline import metrics
from train_doa_net import build_features
from train_doa_2spk import evaluate, NONE, OV
L = []


def say(s):
    print(s, flush=True); L.append(s)


def run(model, d, dev):
    model.eval(); a, b = [], []
    with torch.no_grad():
        for i in range(0, len(d["feat"]), 128):
            l1, l2 = model(torch.from_numpy(d["feat"][i:i + 128].astype(np.float32)).to(dev))
            a.append(l1.cpu().numpy()); b.append(torch.softmax(l2, 1).cpu().numpy())
    p = np.concatenate(b)
    return decode(np.concatenate(a)), decode(np.log(p[:, :NONE] + 1e-12)), 1 - p[:, NONE]


def summary(d, e1, e2, p, th):
    r = evaluate(d, e1, e2, p > th)[0]
    return r["抢话：两人都对"], float(np.mean(list(r["非抢话：误报第二个人"].values()))), r["四种条件平均"]


dev = "cuda" if torch.cuda.is_available() else "cpu"
te = build_features("test"); res = {}
for tag in sys.argv[1:] or ["", "_60k"]:
    va = build_features("val", "train_data" + tag)
    fs = sorted(glob.glob(f"work/train_data{tag}_act/val/shard_*.npz"))
    act = None
    if fs:
        z = [np.load(f) for f in fs]; az = np.concatenate([q["az_prev"] for q in z])
        if len(az) == len(va["az"]) and np.allclose(az, va["az_prev"]):
            act = np.concatenate([q["act"] for q in z])[:, 0, 10:].sum(1)              # 上一位在开口后 5 帧（0.5 s）里出声的帧数
    say(f"== 数据 train_data{tag}（验证集 {len(va['az'])} 个" + ("" if act is not None else "；没有对应的逐帧标记，跳过分组") + "）")
    for f in sorted(glob.glob(f"work/models/crnn_2spk{tag}_seed*.pt")):
        n = os.path.basename(f)[:-3]; m = CRNN2(in_ch=va["feat"].shape[1], **SIZES["s"]); m.load_state_dict(torch.load(f, map_location="cpu")); m.to(dev)
        V, T = run(m, va, dev), run(m, te, dev); say(n)
        if act is not None:
            ov = va["cond"] == OV; ok = metrics.angdiff(V[1], va["az_prev"]) <= 10
            for lo, hi, t in ((0, 1, "≤0.1 s"), (2, 3, "0.2–0.3 s"), (4, 5, "0.4–0.5 s")):
                k = ov & (act >= lo) & (act <= hi)
                if k.any():
                    say(f"  上一位出声 {t}：{int(k.sum())} 个，报出 {np.mean(V[2][k] > .5) * 100:.1f}%，不看门限时方位正确 {ok[k].mean() * 100:.1f}%")
        cand = [(summary(va, *V, th), th) for th in np.round(np.arange(0.02, 0.96, 0.02), 2)]
        good = [c for c in cand if c[0][1] <= 0.03] or cand
        th = max(good, key=lambda c: (c[0][0], c[1]))[1]
        for name, t in (("原门限 0.5", 0.5), (f"验证集选的门限 {th}", th)):
            v, s = summary(va, *V, t), summary(te, *T, t)
            say(f"  {name}：验证 两人都对 {v[0] * 100:.1f}% 误报 {v[1] * 100:.1f}% | 测试 两人都对 {s[0] * 100:.1f}% 误报 {s[1] * 100:.1f}% 新发言人 {s[2] * 100:.1f}%")
        res[n] = {"th": float(th), "test_0.5": summary(te, *T, 0.5), "test_th": summary(te, *T, th)}
open("out/two_speaker_analysis.txt", "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(res, open("out/two_speaker_analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
