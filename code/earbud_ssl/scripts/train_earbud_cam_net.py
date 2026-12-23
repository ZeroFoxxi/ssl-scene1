# -*- coding: utf-8 -*-
"""耳机定位：网络 + 摄像头一起训练（人脸方位与唇动分数直接作为网络输入），与 GEVD-MUSIC + 唇动同口径对比。

之前的做法：网络只听声音，输出 72 个方位的得分，再按人工规则与人脸加权合并（后融合，权重在开发集上选）。
这里让网络在训练时就看到摄像头信息，自己学怎么结合：
  声音部分：与 v3/v4 小网络相同（CRNN，输出 72 个方位得分）；
  摄像头部分：把每张看到的人脸画成 72 个方位上的高斯小包（σ = 5°），得到两条 72 维曲线：
    ① 按唇动分数加权（谁在动嘴）；② 不加权（哪里有人脸）；
  合并：声音得分（log-softmax）与这两条曲线一起送进 3 层环形一维卷积，输出加回声音得分。
训练时每批随机抽取摄像头质量（人脸方位误差 1–6°、检测率 70–100%、嘴动判错 0–30%、前方 0–3 个不说话的人），
15% 的批次完全没有摄像头，让网络在没有人脸时也能只靠声音工作。
摄像头仍是模拟的（同 eval_lip_sensitivity.py 的规则），不是真实摄像头数据。

挑模型只用验证集（固定一组人脸抽样）；测试集最后评一次，与 GEVD-MUSIC + 唇动用同一批人脸抽样比较
（GEVD-MUSIC 的融合权重在开发集上选，同 eval_lip_sensitivity.py）。
用法：python scripts/train_earbud_cam_net.py --feat feat_v4 --size xs --limit 60000 --seed 0 --device cuda
输出：work/models/earbud_cam_<size>_<tag>.pt、out/earbud_cam_<size>_<tag>.json
"""
import argparse, itertools, json, os, sys, time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.nn_doa_bin import CRNN, SIZES, AZ_GRID, soft_label, decode, count_macs
from train_earbud_doa_net import stats, angerr, CONDS, WORK
from eval_lip_sensitivity import draw_faces, BASE, CROWD
from eval_earbud_fusion import fuse, acc, LAM, MU

SIG = 5.0
TEST_LEVELS = [("基准（方位误差 2°、检测 95%、嘴动判错 10%）", {}), ("人脸方位误差 5°", {"az_sigma": 5.0}), ("人脸方位误差 10°", {"az_sigma": 10.0}),
               ("检测率 80%", {"p_detect": 0.8}), ("检测率 60%", {"p_detect": 0.6}), ("嘴动判错 30%", {"lip_err": 0.3}),
               ("嘴动判错 50%", {"lip_err": 0.5}), ("前方 3 个不说话的人、最近相隔 12°", dict(CROWD))]


class CamCRNN(nn.Module):
    def __init__(self, in_ch, n_freq, size="xs", hid=32):
        super().__init__()
        self.audio = CRNN(in_ch=in_ch, n_freq=n_freq, **SIZES[size])
        k = 5
        self.head = nn.Sequential(nn.Conv1d(3, hid, k, padding=k // 2, padding_mode="circular"), nn.ReLU(),
                                  nn.Conv1d(hid, hid, k, padding=k // 2, padding_mode="circular"), nn.ReLU(),
                                  nn.Conv1d(hid, 1, k, padding=k // 2, padding_mode="circular"))

    def forward(self, x, cam):                                  # x: B×C×F×T；cam: B×2×72
        za = self.audio(x)
        return za + self.head(torch.cat([F.log_softmax(za, 1)[:, None], cam], 1))[:, 0]


def cam_map(faces):
    """faces: N×K×2（方位、唇动分数），没看到的为 nan → N×2×72：按唇动加权、不加权的高斯小包之和。"""
    az, lip = faces[..., 0], faces[..., 1]
    seen = ~np.isnan(az)
    d = np.abs((AZ_GRID[None, None] - np.nan_to_num(az)[..., None] + 180) % 360 - 180)
    g = np.exp(-0.5 * (d / SIG) ** 2) * seen[..., None]
    return np.stack([(g * np.nan_to_num(lip)[..., None]).sum(1), g.sum(1)], 1).astype(np.float32)


def no_cam(n):
    return np.full((n, 4, 2), np.nan)


def rand_faces(m, rng):
    """训练用：每批随机抽一种摄像头质量；15% 没有摄像头。"""
    n = len(m["az"])
    if rng.random() < 0.15:
        return no_cam(n)
    return draw_faces(m, rng, lip_err=rng.uniform(0, 0.3), az_sigma=rng.uniform(1, 6), p_detect=rng.uniform(0.7, 1.0),
                      n_by=int(rng.integers(0, 4)), sep=float(rng.choice([12.0, 20.0])))


class Feats:
    """按需从硬盘读特征（不整份读进内存；同一台机器上的多个训练共用系统缓存）。"""
    def __init__(self, feat, split):
        d = os.path.join(WORK, feat)
        tags = [split] + (sorted(f[:-4] for f in os.listdir(d) if f.startswith(split + "_") and f.endswith(".npy") and not f.endswith("_meta.npy")) if split == "train" else [])
        self.parts = [np.load(os.path.join(d, t + ".npy"), mmap_mode="r") for t in tags]
        ms = [dict(np.load(os.path.join(d, t + "_meta.npz"))) for t in tags]
        keys = set.intersection(*[set(x) for x in ms])
        self.meta = {k: np.concatenate([x[k] for x in ms]) for k in keys}
        self.off = np.cumsum([0] + [len(p) for p in self.parts]); self.n = int(self.off[-1])
        self.shape = (self.n,) + self.parts[0].shape[1:]

    def limit(self, n):
        if n and n < self.n:
            self.n = n; self.meta = {k: v[:n] for k, v in self.meta.items()}; self.shape = (n,) + self.shape[1:]
        return self

    def __getitem__(self, idx):                                 # idx：升序整数数组
        out = []
        for p, (a, b) in enumerate(zip(self.off[:-1], self.off[1:])):
            k = idx[(idx >= a) & (idx < b)]
            if len(k):
                out.append(np.asarray(self.parts[p][k - a], dtype=np.float32))
        return np.concatenate(out)


def predict(model, X, faces, bs=256, audio_only=False):
    model.eval(); dev = next(model.parameters()).device; outs = []
    with torch.no_grad():
        for i in range(0, X.n, bs):
            idx = np.arange(i, min(i + bs, X.n)); x = torch.from_numpy(X[idx]).to(dev)
            outs.append((model.audio(x) if audio_only else model(x, torch.from_numpy(cam_map(faces[idx])).to(dev))).cpu().numpy())
    return np.concatenate(outs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default="feat_v4", help="work/ 下的特征目录（训练、验证）")
    ap.add_argument("--feat-eval", default="", help="开发集、测试集所在目录，默认同 --feat")
    ap.add_argument("--size", choices=list(SIZES), default="xs")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--tag", default="")
    ap.add_argument("--limit-eval", type=int, default=0, help="只评开发集、测试集的前若干个（只用于检查流程）")
    a = ap.parse_args()
    torch.manual_seed(a.seed); torch.set_num_threads(a.threads); rng = np.random.default_rng(1000 + a.seed)
    name = f"earbud_cam_{a.size}" + (f"_{a.tag}" if a.tag else "")
    fe = a.feat_eval or a.feat
    tr = Feats(a.feat, "train").limit(a.limit); va = Feats(a.feat, "val"); dv = Feats(fe, "dev").limit(a.limit_eval); te = Feats(fe, "test").limit(a.limit_eval)
    dev = torch.device(a.device)
    print(f"设备 {dev}；训练 {tr.shape}，验证 {va.shape}，开发 {dv.shape}，测试 {te.shape}", flush=True)
    model = CamCRNN(tr.shape[1], tr.shape[2], a.size).to(dev)
    n_params = sum(p.numel() for p in model.parameters()); macs = count_macs(model.audio, tr.shape[1], tr.shape[3])
    print(f"{name}：参数 {n_params}（摄像头部分 {sum(p.numel() for p in model.head.parameters())}），声音部分每次判决乘加 {macs / 1e6:.0f} M", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-3)
    steps = a.epochs * int(np.ceil(tr.n / a.bs))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1)
    ylab = soft_label(tr.meta["az"])
    va_faces = draw_faces(va.meta, np.random.default_rng(7), **BASE)
    os.makedirs(os.path.join(WORK, "models"), exist_ok=True); os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    ck = os.path.join(WORK, "models", f"{name}.pt")
    best, log, t_all = -1.0, [], time.time()
    for ep in range(a.epochs):
        model.train(); t0 = time.time(); perm = np.random.default_rng(a.seed * 100 + ep).permutation(tr.n); tot = 0.0
        for i in range(0, len(perm), a.bs):
            idx = np.sort(perm[i:i + a.bs])
            faces = rand_faces({k: v[idx] for k, v in tr.meta.items()}, rng)
            out = model(torch.from_numpy(tr[idx]).to(dev), torch.from_numpy(cam_map(faces)).to(dev))
            loss = -(torch.from_numpy(ylab[idx]).to(dev) * F.log_softmax(out, 1)).sum(1).mean()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item() * len(idx)
        v_cam = stats(decode(predict(model, va, va_faces)), va.meta["az"])
        v_no = stats(decode(predict(model, va, no_cam(va.n))), va.meta["az"])
        log.append({"epoch": ep + 1, "train_loss": round(tot / len(perm), 4), "val_cam": v_cam, "val_no_cam": v_no, "sec": round(time.time() - t0, 1)})
        print(log[-1], flush=True)
        if v_cam["acc10"] > best:
            best = v_cam["acc10"]; torch.save({k: v.cpu() for k, v in model.state_dict().items()}, ck)
    model.load_state_dict(torch.load(ck, map_location="cpu"))

    # 测试：与 GEVD-MUSIC + 唇动用同一批人脸抽样（每个水平 5 次），GEVD 的融合权重在开发集上选
    D = {"dev": dv.meta, "test": te.meta}
    G = {s: (D[s]["gevd5_spec"] / D[s]["gevd5_spec"].max(1, keepdims=True), D[s]["gevd5"]) for s in D}
    res = {"model": name, "feat": a.feat, "n_train": tr.n, "seed": a.seed, "epochs": a.epochs, "params": n_params, "macs_audio": macs,
           "best_val_acc10_cam": best, "train_minutes": round((time.time() - t_all) / 60, 1)}
    z_no = predict(model, te, no_cam(te.n))
    res["只用声音"] = {"本网络（不给摄像头）": round(acc(decode(z_no), D["test"]), 4), "本网络的声音部分": round(acc(decode(predict(model, te, None, audio_only=True)), D["test"]), 4),
                   "GEVD-MUSIC": round(acc(G["test"][1], D["test"]), 4)}
    res["加摄像头"] = {}
    for lname, chg in TEST_LEVELS:
        prm = {**BASE, **chg}
        fd = [draw_faces(D["dev"], np.random.default_rng(10 + i), **prm) for i in range(2)]
        l, u = max(itertools.product(LAM, MU), key=lambda w: np.mean([acc(fuse(G["dev"][0], f, G["dev"][1], *w), D["dev"]) for f in fd]))
        ft = [draw_faces(D["test"], np.random.default_rng(100 + i), **prm) for i in range(5)]
        net = [decode(predict(model, te, f)) for f in ft]; gev = [fuse(G["test"][0], f, G["test"][1], l, u) for f in ft]
        r = {"本网络": round(float(np.mean([acc(e, D["test"]) for e in net])), 4), "GEVD-MUSIC + 唇动": round(float(np.mean([acc(e, D["test"]) for e in gev])), 4)}
        if not chg:
            r["分场景"] = {c: {"本网络": round(float(np.mean([acc(e, D["test"], k) for e in net])), 4),
                              "GEVD-MUSIC + 唇动": round(float(np.mean([acc(e, D["test"], k) for e in gev])), 4)} for k, c in enumerate(CONDS)}
        res["加摄像头"][lname] = r
        print(lname, {k: v for k, v in r.items() if k != "分场景"}, flush=True)
    json.dump({"log": log, "result": res}, open(os.path.join(ROOT, "out", f"{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
