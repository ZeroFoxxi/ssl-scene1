# -*- coding: utf-8 -*-
"""会议中屏方案 3：IPDnet2-Tiny 按 6 麦线阵（17.5 cm）从零训练，与小网络在同一批样本、同一判决窗口上比较。

数据：与小网络相同的会议室仿真（gen_meeting_train_data.py，须含逐帧说话标记 act），1.5 s 片段（开口前 1.0 s + 后 0.5 s）。
目标：每 0.1 s 一帧、2 条轨迹的直达声相位差；没有声源的轨迹为扩散场相干函数；逐帧取较小误差的配对（论文做法）。
      上一位与新发言人算声源；远端扬声器是设备自己的声音，与空调一样不算（网络要学会忽略）。
判决（把逐帧结果变成"谁新开口"）：
      每帧每条轨迹与方位模板求相似度，最大值不到 0.4 的轨迹视为没有声源（论文的门限）；
      post(θ) = 开口后 5 帧、2 条轨迹相似度之和的平均；pre(θ) = 开口前 10 帧（1.0 s）同样计算；
      新发言人 = argmax post − λ·pre；第二个人 = 离新发言人 >15° 处 min(post, pre) 的峰，超过门限才报出。λ 与门限只在验证集上选。
挑模型只看验证集；测试集只在最后评测一次。指标与 train_doa_2spk.py 相同。
运行：python scripts/train_ipdnet2.py --data train_data_act --device cuda --epochs 30 --name ipdnet2_tiny
"""
import argparse, glob, json, os, sys, time
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from ssl_baseline import ipdnet2 as I
from train_doa_2spk import evaluate

WORK = os.path.join(ROOT, "work"); FS = 16000
MIC_Y = (np.arange(6) - 2.5) * 0.175 / 5
AZ = np.arange(-90.0, 91.0)
KEYS = ["az", "az_prev", "cond", "rt60", "room", "act"]


def load(data, split):
    xs, meta = [], {k: [] for k in KEYS}
    for f in sorted(glob.glob(os.path.join(WORK, data, split, "shard_*.npz"))):
        d = np.load(f)
        if "act" not in d.files:
            raise SystemExit(f"{f} 没有逐帧说话标记 act，请用新版 gen_meeting_train_data.py 重新生成")
        xs.append(d["x"])
        for k in KEYS:
            meta[k].append(d[k])
    if not xs:
        raise SystemExit(f"没有数据：work/{data}/{split}")
    return {"x": np.concatenate(xs), **{k: np.concatenate(v) for k, v in meta.items()}}


def load_test():
    d = np.load(os.path.join(WORK, "train_data", "test", "test.npz")); on = int(d["onset"])
    return {"x": d["x"][:, :, on - FS: on + FS // 2], **{k: d[k] for k in ["az", "az_prev", "cond", "rt60", "room"]}}


def make_target(d, idx, silent, dev):
    """idx 个样本的目标：B x 15 x 2 x 2 x F x P。轨迹 0 = 上一位 A、轨迹 1 = 新发言人 B，没在说话的帧用"无声源"目标。"""
    act = torch.from_numpy(d["act"][idx][:, :2].astype(bool)).to(dev).transpose(1, 2)            # B x 15 x 2
    az = np.stack([d["az_prev"][idx], d["az"][idx]], 1)                                          # B x 2
    T = I.templates(MIC_Y, az.reshape(-1)).to(dev).reshape(len(idx), 1, 2, 2, I.NF, -1)
    return torch.where(act[..., None, None, None], T, silent.to(dev))


def pool_tracks(S, th=0.4):
    """S: B x T x K x A → B x T x A；没有声源的轨迹不计。"""
    return (S.clamp(min=0) * (S.max(-1, keepdim=True).values > th)).sum(2)


def spectra(model, d, tmpl, dev, bs):
    """开口前 10 帧、开口后 5 帧的平均空间谱：N x 181。"""
    model.eval(); pre, post = [], []
    with torch.no_grad():
        for i in range(0, len(d["x"]), bs):
            x = torch.from_numpy(d["x"][i:i + bs].astype(np.float32) / 32768).to(dev)
            S = pool_tracks(I.spectrum(model(I.net_input(x)), tmpl))                 # B x 15 x 181
            pre.append(S[:, :10].mean(1).cpu().numpy()); post.append(S[:, 10:15].mean(1).cpu().numpy())
    return np.concatenate(pre), np.concatenate(post)


def decide(pre, post, lam, th):
    est1 = AZ[(post - lam * pre).argmax(1)]
    keep = np.minimum(pre, post); keep[np.abs(AZ[None] - est1[:, None]) <= 15] = 0
    return est1, AZ[keep.argmax(1)], keep.max(1) > th


def tune(d, pre, post):
    best = (-1, None)
    for lam in (0.0, 0.25, 0.5, 0.75, 1.0):
        for th in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6):
            r, s = evaluate(d, *decide(pre, post, lam, th))
            if s > best[0]:
                best = (s, (lam, th), r)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_data_act")
    ap.add_argument("--size", choices=list(I.HIDDEN), default="tiny")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--name", default="ipdnet2_tiny")
    ap.add_argument("--limit", type=int, default=0, help="只用前若干个训练样本（检查流程用）")
    ap.add_argument("--no-test", action="store_true")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed); torch.set_num_threads(a.threads)
    dev = torch.device(a.device)
    va, tr = load(a.data, "val"), load(a.data, "train")
    if a.limit:
        tr = {k: v[:a.limit] for k, v in tr.items()}
    model = I.IPDnet2(n_mic=6, size=a.size).to(dev)
    n_params = sum(p.numel() for p in model.parameters()); n = len(tr["az"])
    print(f"设备 {dev}；参数量 {n_params}；训练 {n}，验证 {len(va['az'])}", flush=True)
    tmpl = I.templates(MIC_Y, AZ).to(dev); silent = I.silent_target(MIC_Y)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.epochs * int(np.ceil(n / a.bs)), pct_start=0.1)
    os.makedirs(os.path.join(WORK, "models"), exist_ok=True)
    ck = os.path.join(WORK, "models", f"{a.name}.pt"); best, log, t_all = -1.0, [], time.time()
    for ep in range(a.epochs):
        model.train(); t0 = time.time(); perm = np.random.permutation(n); tot = 0.0
        for it, i in enumerate(range(0, n, a.bs)):
            idx = np.sort(perm[i:i + a.bs])
            x = torch.from_numpy(tr["x"][idx].astype(np.float32) / 32768).to(dev)
            loss = I.pit_mse(model(I.net_input(x)), make_target(tr, idx, silent, dev))
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0); opt.step(); sched.step()
            tot += loss.item() * len(idx)
            if ep == 0 and it == 20:
                print(f"速度：每步 {(time.time() - t0) / 21:.2f} s，每轮约 {(time.time() - t0) / 21 * n / a.bs / 60:.1f} 分钟", flush=True)
        s, prm, r = tune(va, *spectra(model, va, tmpl, dev, a.bs))
        log.append({"epoch": ep + 1, "train_loss": round(tot / n, 5), "val_score": round(s, 4), "lam_th": prm, "val": r, "sec": round(time.time() - t0, 1)})
        print(log[-1], flush=True)
        if s > best:
            best = s; torch.save({"state": {k: v.cpu() for k, v in model.state_dict().items()}, "lam_th": prm, "size": a.size}, ck)
    json.dump(log, open(os.path.join(ROOT, "out", f"nn_train_log_{a.name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.no_test:
        return
    c = torch.load(ck, map_location="cpu"); model.load_state_dict(c["state"]); te = load_test()
    e = decide(*spectra(model, te, tmpl, dev, a.bs), *c["lam_th"])
    res = {"平均": evaluate(te, *e)[0]}
    for rt in sorted(set(te["rt60"].tolist())):
        res[f"RT60={rt}"] = evaluate(te, *e, mask=te["rt60"] == rt)[0]
    out = {"model": a.name, "size": a.size, "data": a.data, "n_train": n, "seed": a.seed, "epochs": a.epochs, "device": str(dev), "params": n_params,
           "lam_th": c["lam_th"], "best_val_score": round(best, 4), "train_minutes": round((time.time() - t_all) / 60, 1), "test": res}
    json.dump(out, open(os.path.join(ROOT, "out", f"nn_test_results_{a.name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
