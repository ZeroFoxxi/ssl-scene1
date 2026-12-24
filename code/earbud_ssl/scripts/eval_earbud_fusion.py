# -*- coding: utf-8 -*-
"""耳机定位：小网络 + 唇动（人脸方位与唇动分数）的后融合，与 GEVD-MUSIC + 唇动同口径对比。

融合规则与 GEVD-MUSIC 相同（methods.fuse_soft）：每张人脸得分 = 其方位附近的声学得分 + lam·(唇动分数 − 0.5)；声学峰值作"无人脸"候选、扣 mu。
两种方法的权重都只在开发集 dev 上选（测试条件相同、说话人不同），测试集只评一次。网络输出先取 (概率 / 最大概率)^(1/tau) 作为声学得分。
用法：python scripts/eval_earbud_fusion.py --feat feat_v3t --models "earbud_crnn_xs_v3feat"
输出：out/earbud_fusion.json、out/earbud_fusion.txt
"""
import argparse, glob, itertools, json, os, sys
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.nn_doa_bin import CRNN, SIZES, AZ_GRID, decode
from train_earbud_doa_net import predict, angerr, CONDS, WORK

LAM, MU, TAU = (0.05, 0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2.0), (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0), (1, 2, 4, 8, 16, 32)


def fuse(P, faces, peak, lam, mu, gate=8.0):
    """methods.fuse_soft 的批量版。P: N×72（峰值归一到 1）；faces: N×5×2，空位为 nan；peak: N，声学峰值方位。"""
    d = np.abs((AZ_GRID[None, None] - faces[..., :1] + 180) % 360 - 180)                 # N×5×72
    s = np.where(d <= gate, P[:, None], -np.inf).max(-1) + lam * (faces[..., 1] - 0.5)
    s = np.where(np.isnan(faces[..., 0]), -np.inf, s)
    k = s.argmax(1); i = np.arange(len(P))
    return np.where(s[i, k] > P.max(1) - mu, faces[i, k, 0], peak)


def acc(est, m, k=None):
    ok = angerr(est, m["az"]) <= 10
    return float(ok.mean() if k is None else ok[m["cond"] == k].mean())


def tune(Pf, peak, m, taus):
    return max(((acc(fuse(Pf(t), m["faces"], peak, l, u), m), l, u, t) for l, u, t in itertools.product(LAM, MU, taus)), key=lambda v: v[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default="feat_v3t"); ap.add_argument("--models", default="earbud_crnn_xs_v3feat", help="空格分隔，可用通配符")
    ap.add_argument("--device", default="cpu"); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--name", default="earbud_fusion")
    a = ap.parse_args(); torch.set_num_threads(a.threads)
    X, D = {}, {}
    for s in ("dev", "test"):
        X[s] = np.load(os.path.join(WORK, a.feat, s + ".npy"), mmap_mode="r"); D[s] = dict(np.load(os.path.join(WORK, a.feat, s + "_meta.npz")))
    rows = []

    def add(name, spec, peak, taus, extra):
        P = lambda s, t: (spec[s] / spec[s].max(1, keepdims=True)).clip(0) ** (1 / t)
        v, l, u, t = tune(lambda t: P("dev", t), peak["dev"], D["dev"], taus)
        e = fuse(P("test", t), D["test"]["faces"], peak["test"], l, u)
        rows.append({"name": name, **extra, "weights": {"lam": l, "mu": u, "tau": t}, "dev": round(v, 4),
                     "acoustic": [round(acc(peak["test"], D["test"], k), 4) for k in range(4)], "fused": [round(acc(e, D["test"], k), 4) for k in range(4)]})

    add("GEVD-MUSIC", {s: D[s]["gevd5_spec"] for s in D}, {s: D[s]["gevd5"] for s in D}, (1,), {"params": 0})
    names = [os.path.basename(f)[:-3] for p in a.models.split() for f in sorted(glob.glob(os.path.join(WORK, "models", p + ".pt")))]
    for n in names:
        st = torch.load(os.path.join(WORK, "models", n + ".pt"), map_location="cpu")
        size = n.split("_")[2] if n.startswith("earbud_crnn_") and n.split("_")[2] in SIZES else ("xs" if st["conv.0.weight"].shape[0] == 16 else "s")
        if st["conv.0.weight"].shape[1] != X["dev"].shape[1]:
            print("跳过（输入通道不同）：", n); continue
        m = CRNN(in_ch=X["dev"].shape[1], n_freq=X["dev"].shape[2], **SIZES[size]); m.load_state_dict(st); m.to(a.device)
        Z = {s: predict(m, X[s]) for s in X}
        add(n, {s: np.exp(z - z.max(1, keepdims=True)) for s, z in Z.items()}, {s: decode(z) for s, z in Z.items()}, TAU, {"params": sum(p.numel() for p in m.parameters())})
    f = lambda v: " / ".join(f"{x * 100:.1f}" for x in v) + f" | {np.mean(v) * 100:.1f}"
    L = [f"耳机定位对比：每个场景 {int((D['test']['cond'] == 0).sum())} 个测试样本，误差 ≤10° 的比例（%）", "场景顺序：" + "；".join(CONDS) + " | 平均", ""]
    for r in rows:
        L += [f"{r['name']}（{r['params'] / 1e6:.2f} M）", "  只用声音：" + f(r["acoustic"]), "  加上唇动：" + f(r["fused"])]
    s = "\n".join(L); print(s)
    open(os.path.join(ROOT, "out", a.name + ".txt"), "w", encoding="utf-8").write(s + "\n")
    json.dump(rows, open(os.path.join(ROOT, "out", a.name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
