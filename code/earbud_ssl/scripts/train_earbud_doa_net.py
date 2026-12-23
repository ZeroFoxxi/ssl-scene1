# -*- coding: utf-8 -*-
"""训练耳机双耳定位小网络第一版（CPU 可跑），并在测试集 S1–S4 上与同一批样本的 GEVD-MUSIC 对比。

训练方式沿用会议中屏小网络：AdamW、OneCycle 学习率、软标签交叉熵；每轮在验证集上算误差 ≤ 10° 的比例，
保留验证集最好的模型；**只用验证集挑模型，测试集只在最后评一次**。
特征先由 scripts/gen_earbud_train_data.py 生成到 work/feat/。
用法：python scripts/train_earbud_doa_net.py --size s --epochs 20
输出：work/models/earbud_crnn_<size>.pt、out/earbud_nn_train_log_<size>.json、out/earbud_nn_test_<size>.json
"""
import argparse, json, os, sys, time
import numpy as np
import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.nn_doa_bin import CRNN, SIZES, soft_label, decode, count_macs, wrap180

WORK = os.path.join(ROOT, "work")
CONDS = ["S1 混响，无干扰说话人", "S2 混响 + 2 个干扰（SIR 6 dB）", "S3 强混响 + 嘈杂 + 2 个干扰（SIR 6 dB）", "S4 混响 + 2 个干扰（SIR 0 dB）"]


def load(split, chans=None, feat="feat"):
    """读 work/<feat>/ 下的特征；训练集会把追加生成的 train_<offset>.npy 一起读进来。"""
    d = os.path.join(WORK, feat)
    tags = [split] + (sorted([f[:-4] for f in os.listdir(d) if f.startswith(split + "_") and f.endswith(".npy")]) if split == "train" else [])
    xs, ms = [], []
    for tg in tags:
        x = np.load(os.path.join(d, f"{tg}.npy"), mmap_mode="r")
        xs.append(np.ascontiguousarray(x[:, chans] if chans is not None else x))
        ms.append(dict(np.load(os.path.join(d, f"{tg}_meta.npz"))))
    keys = set.intersection(*[set(m) for m in ms])
    return (xs[0] if len(xs) == 1 else np.concatenate(xs)), {k: np.concatenate([m[k] for m in ms]) for k in keys}


def angerr(est, az):
    return np.abs(wrap180(np.asarray(est) - np.asarray(az)))


def stats(est, az):
    e = angerr(est, az)
    return {"acc10": round(float((e <= 10).mean()), 4), "acc5": round(float((e <= 5).mean()), 4),
            "gross30": round(float((e > 30).mean()), 4), "mae": round(float(e.mean()), 2), "n": int(len(e))}


def predict(model, x, bs=256):
    model.eval(); outs = []; dev = next(model.parameters()).device
    with torch.no_grad():
        for i in range(0, len(x), bs):
            outs.append(model(torch.from_numpy(x[i:i + bs].astype(np.float32)).to(dev)).cpu().numpy())
    return np.concatenate(outs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", choices=list(SIZES), default="s")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--feat", default="feat", help="work/ 下的特征目录")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--limit", type=int, default=0, help="只用前若干个训练样本（比较数据量用；同一份数据取前 N 个）")
    ap.add_argument("--tag", default="", help="模型名后缀，区分不同实验")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed); torch.set_num_threads(a.threads)
    name = f"earbud_crnn_{a.size}" + (f"_{a.tag}" if a.tag else "")
    chans = None
    tr, mtr = load("train", chans, a.feat); va, mva = load("val", chans, a.feat); te, mte = load("test", chans, a.feat)
    if a.limit:
        tr = tr[:a.limit]; mtr = {k: v[:a.limit] for k, v in mtr.items()}
    dev = torch.device(a.device)
    print(f"设备 {dev}；训练 {tr.shape}，验证 {va.shape}，测试 {te.shape}", flush=True)
    model = CRNN(in_ch=tr.shape[1], n_freq=tr.shape[2], **SIZES[a.size]).to(dev)
    n_params = sum(p.numel() for p in model.parameters()); macs = count_macs(model, tr.shape[1], tr.shape[3])
    print(f"{name}：参数 {n_params}，每次判决乘加 {macs / 1e6:.0f} M", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-3)
    steps = a.epochs * int(np.ceil(len(tr) / a.bs))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1)
    ylab = torch.from_numpy(soft_label(mtr["az"])).to(dev)
    os.makedirs(os.path.join(WORK, "models"), exist_ok=True); os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    ck = os.path.join(WORK, "models", f"{name}.pt")
    best, log, t_all = -1.0, [], time.time()
    for ep in range(a.epochs):
        model.train(); t0 = time.time(); perm = np.random.permutation(len(tr)); tot = 0.0
        for i in range(0, len(perm), a.bs):
            idx = np.sort(perm[i:i + a.bs])
            out = model(torch.from_numpy(tr[idx].astype(np.float32)).to(dev))
            loss = -(ylab[idx] * F.log_softmax(out, dim=1)).sum(1).mean()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item() * len(idx)
        va_s = stats(decode(predict(model, va)), mva["az"])
        log.append({"epoch": ep + 1, "train_loss": round(tot / len(perm), 4), "val": va_s, "sec": round(time.time() - t0, 1)})
        print(log[-1], flush=True)
        if va_s["acc10"] > best:
            best = va_s["acc10"]; torch.save({k: v.cpu() for k, v in model.state_dict().items()}, ck)
    model.load_state_dict(torch.load(ck, map_location="cpu"))
    t1 = time.time(); est = decode(predict(model, te)); ms = (time.time() - t1) / len(te) * 1000
    res = {"model": name, "feat": a.feat, "n_train": int(len(tr)), "seed": a.seed, "device": str(dev), "epochs": a.epochs, "params": n_params, "macs_per_decision": macs, "best_val_acc10": best,
           "train_minutes": round((time.time() - t_all) / 60, 1), "cpu_ms_per_decision_batched": round(ms, 2), "by_cond": {}}
    for c, cname in enumerate(CONDS):
        k = mte["cond"] == c
        res["by_cond"][cname] = {"小网络（纯声学）": stats(est[k], mte["az"][k]),
                                 "GEVD-MUSIC 5° 网格（纯声学）": stats(mte["gevd5"][k], mte["az"][k]),
                                 "GEVD-MUSIC 5° + 视觉软融合": stats(mte["gevd5_soft"][k], mte["az"][k])}
    json.dump(log, open(os.path.join(ROOT, "out", f"earbud_nn_train_log_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(res, open(os.path.join(ROOT, "out", f"earbud_nn_test_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
