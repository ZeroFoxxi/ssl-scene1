# -*- coding: utf-8 -*-
"""IPDnet2 已训好的模型换用"按轨迹"的判决规则重新评测（不重新训练）。

原规则把两条轨迹的谱相加，并要求第二个人离新发言人 >15°，相邻而坐的两人会被直接排除（仿真抢话样本中 56% 夹角 <20°），
即使网络输出完美，抢话两人都对也只能到约 83%。
新规则：新发言人的求法不变；开口后每一帧，把离新发言人较近的轨迹当作新发言人，另一条轨迹若有声源（与模板相似度 >0.4）就是第二个人，
第二个人得分 = 另一条轨迹的峰值在开口后 5 帧上的平均，超过门限才报出；方位取这些帧谱之和的峰。
λ、门限只在验证集上选（得分与训练时挑模型的相同），测试集只评一次。两种规则的结果同时列出。
运行（在 code/ssl_baseline 下）：python3 server_kit/redecide_ipdnet2.py      结果：out/ipdnet2_redecide.txt"""
import argparse, glob, json, os, sys
import numpy as np
import torch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import train_ipdnet2 as T
from ssl_baseline import ipdnet2 as I


def spec_all(model, d, tmpl, dev, bs=32):
    model.eval(); o = []
    with torch.no_grad():
        for i in range(0, len(d["x"]), bs):
            x = torch.from_numpy(d["x"][i:i + bs].astype(np.float32) / 32768).to(dev)
            o.append(I.spectrum(model(I.net_input(x)), tmpl).clamp(min=0).cpu().numpy())
    return np.concatenate(o)                                                       # N x 15 x 2 x 181


def rule_a(R):
    S = (R * (R.max(-1, keepdims=True) > 0.4)).sum(2); pre, post = S[:, :10].mean(1), S[:, 10:].mean(1)
    return lambda lam, th: T.decide(pre, post, lam, th)


def rule_b(R):
    G = R * (R.max(-1, keepdims=True) > 0.4); S = G.sum(2); pre, post = S[:, :10].mean(1), S[:, 10:].mean(1)
    P = G[:, 10:]; pk = P.max(-1); az = T.AZ[P.argmax(-1)]                         # N x 5 x 2
    cache = {}

    def f(lam, th):
        if lam not in cache:
            e1 = T.AZ[(post - lam * pre).argmax(1)]
            d = np.where(pk > 0, np.abs(az - e1[:, None, None]), -1.0)            # 没有声源的轨迹距离记 -1，不会被当成新发言人之外的人
            both = (pk > 0).all(-1)
            k = d.argmax(-1)                                                       # 离新发言人较远的那条轨迹
            v = np.take_along_axis(pk, k[..., None], -1)[..., 0] * both
            Q = (np.take_along_axis(P, k[..., None, None], 2)[:, :, 0] * both[..., None]).sum(1)
            cache[lam] = e1, T.AZ[Q.argmax(1)], v.mean(1)
        e1, e2, v = cache[lam]
        return e1, e2, v > th
    return f


def tune(d, f):
    return max(((T.evaluate(d, *f(l, t))[1], l, t) for l in (0.0, 0.25, 0.5, 0.75, 1.0) for t in (0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6)), key=lambda v: v[0])


def line(r):
    e = r["非抢话：误报第二个人"]
    return f"新发言人 {r['四种条件平均'] * 100:.1f}%  两人都对 {r['抢话：两人都对'] * 100:.1f}%  误报 {np.mean(list(e.values())) * 100:.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu"); ap.add_argument("--models", default="ipdnet2_tiny*seed*"); ap.add_argument("--name", default="ipdnet2_redecide", help="结果文件名 out/<name>.txt")
    a = ap.parse_args(); tmpl = I.templates(T.MIC_Y, T.AZ).to(a.device); te = T.load_test(); L, out = [], {}
    for ck in sorted(glob.glob(f"work/models/{a.models}.pt")):
        n = os.path.basename(ck)[:-3]
        if not os.path.exists(f"out/nn_test_results_{n}.json"):
            print(f"{n}：还没训完，跳过", flush=True); continue
        va = T.load("train_data_60k_act" if "60k" in n else "train_data_act", "val")
        c = torch.load(ck, map_location="cpu"); m = I.IPDnet2(n_mic=6, size=c["size"]); m.load_state_dict(c["state"]); m.to(a.device)
        V, E = spec_all(m, va, tmpl, a.device), spec_all(m, te, tmpl, a.device)
        for name, rule in (("原规则", rule_a), ("按轨迹", rule_b)):
            s, l, t = tune(va, rule(V)); rv, rt = T.evaluate(va, *rule(V)(l, t))[0], T.evaluate(te, *rule(E)(l, t))[0]
            out[f"{n} | {name}"] = {"lam": l, "th": t, "val": rv, "test": rt}
            L.append(f"{n} | {name}（λ {l}，门限 {t}）\n  验证：{line(rv)}\n  测试：{line(rt)}"); print(L[-1], flush=True)
    open(f"out/{a.name}.txt", "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump(out, open(f"out/{a.name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
