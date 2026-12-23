# -*- coding: utf-8 -*-
"""唇动检测要做到多准才有用：逐项改变唇动的假设指标，看"声音 + 唇动"的定位准确率怎么变。

声音部分不变（feat_v3t 里的开发集 / 测试集），只重新抽取人脸与唇动分数；每个指标水平在开发集上重选融合权重，再在测试集上评，重复 5 次取平均。
开口时刻误差固定为 ±0.1 s（改它要重新生成声音特征，这里没有改）。
用法：python scripts/eval_lip_sensitivity.py      输出：out/lip_sensitivity.json / .txt
"""
import itertools, json, os, sys
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.nn_doa_bin import CRNN, SIZES, decode, wrap180
from train_earbud_doa_net import predict, WORK
from eval_earbud_fusion import fuse, acc, LAM, MU

BASE = dict(lip_err=0.10, az_sigma=2.0, p_detect=0.95); FOV = 70.0
LEVELS = {"lip_err": [0.0, 0.1, 0.2, 0.3, 0.5], "az_sigma": [2.0, 5.0, 10.0], "p_detect": [0.95, 0.8, 0.6]}
CROWD = dict(n_by=3, sep=12)          # 拥挤场景：前方再坐 3 个不说话的人，相邻最近 12°（约为 2 m 处两人肩并肩）
NAME = {"lip_err": "嘴动判错的概率", "az_sigma": "人脸方位误差（°）", "p_detect": "人脸检测到的概率"}


def draw_faces(m, rng, lip_err, az_sigma, p_detect, n_by=1, sep=20):
    """说话人（目标、干扰）与 n_by 个不说话的旁人（前方 ±60°，与说话人、彼此相隔 ≥ sep 度）；n_by = 1、sep = 20 时规则同 gen_earbud_train_data.py。"""
    n = len(m["az"]); ints = np.stack([m["az_i0"], m["az_i1"]], 1)
    az = np.c_[m["az"], ints]
    for _ in range(n_by):
        by = rng.uniform(-60, 60, n)
        for _ in range(500):
            near = np.nanmin(np.abs(wrap180(az - by[:, None])), 1) < sep
            if not near.any():
                break
            by[near] = rng.uniform(-60, 60, near.sum())
        az = np.c_[az, by]
    speak = np.array([True] * 3 + [False] * n_by)
    hi = speak[None] != (rng.random(az.shape) < lip_err)
    lip = np.where(hi, rng.uniform(0.6, 1.0, az.shape), rng.uniform(0.0, 0.4, az.shape))
    seen = (np.abs(np.nan_to_num(az, nan=999)) <= FOV) & (rng.random(az.shape) < p_detect)
    return np.where(seen[..., None], np.stack([az + rng.normal(0, az_sigma, az.shape), lip], -1), np.nan)


def main():
    torch.set_num_threads(4)
    X = {s: np.load(os.path.join(WORK, "feat_v3t", s + ".npy"), mmap_mode="r") for s in ("dev", "test")}
    D = {s: dict(np.load(os.path.join(WORK, "feat_v3t", s + "_meta.npz"))) for s in X}
    net = CRNN(in_ch=X["dev"].shape[1], n_freq=X["dev"].shape[2], **SIZES["xs"])
    net.load_state_dict(torch.load(os.path.join(WORK, "models", "earbud_crnn_xs_v3feat.pt"), map_location="cpu"))
    Z = {s: predict(net, X[s]) for s in X}
    S = {"GEVD-MUSIC": ({s: D[s]["gevd5_spec"] / D[s]["gevd5_spec"].max(1, keepdims=True) for s in D}, {s: D[s]["gevd5"] for s in D}),
         "小网络 v3-xs": ({s: np.exp((Z[s] - Z[s].max(1, keepdims=True)) / 8) for s in Z}, {s: decode(Z[s]) for s in Z})}   # tau = 8，与主对比选出的值相同
    out = {"只用声音": {k: round(acc(pk["test"], D["test"]), 4) for k, (_, pk) in S.items()}}
    L = ["四个场景平均，误差 ≤10° 的比例（%）；只用声音：" + "，".join(f"{k} {v * 100:.1f}" for k, v in out["只用声音"].items())]
    for key, vals in LEVELS.items():
        L += ["", NAME[key]]
        for v in vals:
            prm = {**BASE, key: v}; r = {}
            for k, (P, pk) in S.items():
                fd = [draw_faces(D["dev"], np.random.default_rng(10 + i), **prm) for i in range(2)]
                l, u = max(itertools.product(LAM, MU), key=lambda w: np.mean([acc(fuse(P["dev"], f, pk["dev"], *w), D["dev"]) for f in fd]))
                a = [acc(fuse(P["test"], draw_faces(D["test"], np.random.default_rng(100 + i), **prm), pk["test"], l, u), D["test"]) for i in range(5)]
                r[k] = {"acc10": round(float(np.mean(a)), 4), "lam": l, "mu": u}
            out[f"{key}={v}"] = r
            L.append(f"  {v}：" + "，".join(f"{k} {x['acc10'] * 100:.1f}" for k, x in r.items()))
            print(L[-1], flush=True)
    L += ["", "前方有 3 个不说话的人、最近相隔 12°：嘴动判错的概率"]
    for v in (0.0, 0.1, 0.2, 0.3, 0.5):
        prm = {**BASE, **CROWD, "lip_err": v}; r = {}
        for k, (P, pk) in S.items():
            f = [draw_faces(D["dev"], np.random.default_rng(20 + i), **prm) for i in range(2)]
            l, u = max(itertools.product(LAM, MU), key=lambda w: np.mean([acc(fuse(P["dev"], x, pk["dev"], *w), D["dev"]) for x in f]))
            a = [acc(fuse(P["test"], draw_faces(D["test"], np.random.default_rng(200 + i), **prm), pk["test"], l, u), D["test"]) for i in range(5)]
            r[k] = {"acc10": round(float(np.mean(a)), 4), "lam": l, "mu": u}
        out[f"crowd lip_err={v}"] = r
        L.append(f"  {v}：" + "，".join(f"{k} {x['acc10'] * 100:.1f}" for k, x in r.items()))
    s = "\n".join(L); print("\n" + s)
    open(os.path.join(ROOT, "out", "lip_sensitivity.txt"), "w", encoding="utf-8").write(s + "\n")
    json.dump(out, open(os.path.join(ROOT, "out", "lip_sensitivity.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
