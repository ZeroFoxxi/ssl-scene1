# -*- coding: utf-8 -*-
"""会议中屏两人版小网络：同时给出"新发言人"和"仍在说话的上一位"的方位（CPU 可跑）。

数据、特征、测试集与单人版（train_doa_net.py）完全相同，只多一个输出头（见 nn_doa.CRNN2）。
第二个人的标签：C2 抢话 = 上一位的方位；其余条件 = 没有第二个人（远端扬声器、空调不算人）。
挑模型只看验证集：新发言人正确率与第二个人判断正确率的平均；测试集只在最后评测一次。
指标：
  新发言人     误差 ≤10° 的比例（与单人版、经典方法同口径）；
  抢话两人都对 新发言人 ≤10°，且检出上一位并且误差 ≤10°；
  误报         不是抢话却报出第二个人的比例。
运行：python scripts/train_doa_2spk.py --epochs 20
输出：work/models/<name>.pt、out/nn_train_log_<name>.json、out/nn_test_results_<name>.json
"""
import argparse, json, os, sys, time
import numpy as np
import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from ssl_baseline.nn_doa import CRNN2, AZ_GRID, SIZES, count_macs, soft_label, decode
from ssl_baseline import metrics
from train_doa_net import build_features, CONDS

NONE = len(AZ_GRID)
OV = CONDS.index("C2 抢话")


def label2(az_prev, cond):
    y = np.zeros((len(cond), NONE + 1), np.float32)
    ov = cond == OV
    y[~ov, NONE] = 1.0
    y[ov, :NONE] = soft_label(az_prev[ov])
    return y


def predict(model, feat, bs=128):
    model.eval(); a, b = [], []; dev = next(model.parameters()).device
    with torch.no_grad():
        for i in range(0, len(feat), bs):
            l1, l2 = model(torch.from_numpy(feat[i:i + bs].astype(np.float32)).to(dev))
            a.append(l1.cpu().numpy()); b.append(torch.softmax(l2, 1).cpu().numpy())
    l1, p2 = np.concatenate(a), np.concatenate(b)
    return decode(l1), decode(np.log(p2[:, :NONE] + 1e-12)), p2[:, NONE] < 0.5      # 第二个人的总概率 > 0.5 才报出


def evaluate(d, est1, est2, has2, mask=None):
    m = np.ones(len(est1), bool) if mask is None else mask
    ok1 = metrics.angdiff(est1, d["az"]) <= 10
    ok2 = has2 & (metrics.angdiff(est2, d["az_prev"]) <= 10)
    r = {CONDS[c]: round(float(ok1[m & (d["cond"] == c)].mean()), 3) for c in range(4)}
    r["四种条件平均"] = round(float(np.mean(list(r.values()))), 3)
    ov = m & (d["cond"] == OV)
    r["抢话：检出第二个人"] = round(float(has2[ov].mean()), 3)
    r["抢话：上一位方位正确"] = round(float(ok2[ov].mean()), 3)
    r["抢话：两人都对"] = round(float((ok1 & ok2)[ov].mean()), 3)
    r["非抢话：误报第二个人"] = {CONDS[c]: round(float(has2[m & (d["cond"] == c)].mean()), 3) for c in range(4) if c != OV}
    second = np.where(d["cond"] == OV, ok2, ~has2)
    return r, float((ok1[m].mean() + second[m].mean()) / 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--w2", type=float, default=0.5, help="第二个人输出头的损失权重")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--size", choices=list(SIZES), default="s")
    ap.add_argument("--name", default="crnn_2spk")
    ap.add_argument("--data", default="train_data", help="work/ 下的会议室数据目录，如 train_data_60k（须为 6 麦线阵 17.5 cm）")
    ap.add_argument("--device", default="cpu", help="cpu / cuda / auto（有 GPU 就用）")
    ap.add_argument("--smoke", action="store_true", help="只用少量样本检查流程，不读测试集")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed); torch.set_num_threads(a.threads)
    dev = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if a.device == "auto" else a.device)
    print("设备：", dev, flush=True)
    va = build_features("val", a.data)
    if a.smoke:
        va = {k: v[:64] for k, v in va.items()}; tr = te = va
    else:
        tr, te = build_features("train", a.data), build_features("test")
    C, T = tr["feat"].shape[1], tr["feat"].shape[3]
    model = CRNN2(in_ch=C, **SIZES[a.size]).to(dev)
    n_params = sum(p.numel() for p in model.parameters())
    macs = count_macs(model, C, T) + model.att2.in_features * T + model.out2.in_features * model.out2.out_features
    print(f"参数量 {n_params}，每次判决乘加 {macs / 1e6:.0f} M", flush=True)
    y1, y2 = torch.from_numpy(soft_label(tr["az"])).to(dev), torch.from_numpy(label2(tr["az_prev"], tr["cond"])).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.epochs * int(np.ceil(len(y1) / a.bs)), pct_start=0.1)
    os.makedirs(os.path.join(ROOT, "work", "models"), exist_ok=True)
    ck = os.path.join(ROOT, "work", "models", f"{a.name}.pt"); best, log, t_all = -1.0, [], time.time()
    for ep in range(a.epochs):
        model.train(); t0 = time.time(); perm = np.random.permutation(len(y1)); tot = 0.0
        for i in range(0, len(perm), a.bs):
            idx = perm[i:i + a.bs]
            l1, l2 = model(torch.from_numpy(tr["feat"][idx].astype(np.float32)).to(dev))
            loss = -(y1[idx] * F.log_softmax(l1, 1)).sum(1).mean() - a.w2 * (y2[idx] * F.log_softmax(l2, 1)).sum(1).mean()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item() * len(idx)
        r, score = evaluate(va, *predict(model, va["feat"]))
        log.append({"epoch": ep + 1, "train_loss": round(tot / len(perm), 4), "val_score": round(score, 4), "val": r, "sec": round(time.time() - t0, 1)})
        print(log[-1], flush=True)
        if score > best:
            best = score; torch.save({k: v.cpu() for k, v in model.state_dict().items()}, ck)
    if a.smoke:
        print("流程检查通过"); return
    model.load_state_dict(torch.load(ck, map_location="cpu"))
    e = predict(model, te["feat"])
    res = {"平均": evaluate(te, *e)[0]}
    for rt in sorted(set(te["rt60"].tolist())):
        res[f"RT60={rt}"] = evaluate(te, *e, mask=te["rt60"] == rt)[0]
    out = {"model": a.name, "size": a.size, "data": a.data, "n_train": len(y1), "seed": a.seed, "epochs": a.epochs, "device": str(dev), "params": n_params, "macs_per_decision": macs, "best_val_score": round(best, 4),
           "train_minutes": round((time.time() - t_all) / 60, 1), "test": res}
    json.dump(log, open(os.path.join(ROOT, "out", f"nn_train_log_{a.name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(out, open(os.path.join(ROOT, "out", f"nn_test_results_{a.name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
