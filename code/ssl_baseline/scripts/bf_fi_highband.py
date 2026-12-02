# -*- coding: utf-8 -*-
"""验证"4–8 kHz 用等宽波束可以保持 5–6 个预设波束"（自由场计算）。
等宽设计：在 4–8 kHz 每个频点求权重，使水平面方向图（−180…180°，1° 步进）尽量接近参考频率 f_ref（2 / 3 kHz）的稳健超指向方向图；
  最小二乘 + 对角加载，再归一化为对指向方向无失真；加载取满足白噪声增益 ≥ 0 dB 的最小值。
比较：普通稳健超指向（各频点独立设计，波束随频率变窄）vs 等宽设计。指标同 bf_beam_count.py：4–8 kHz 频带平均阵列增益，
  需要几个预设波束（±60°，最差损失 ≤1 dB）、正对说话人的阵列增益、方向图与参考的偏差、主瓣外最高旁瓣（转到 60°）。
运行：python scripts/bf_fi_highband.py → out/bf_fi_highband.json / .txt
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bf_array_geometry as G
from run_beam_steering import robust_mvdr
from bf_beam_count import A_of, Gam, TALK, KMAX

F_HI = np.arange(4000, 8001, 250)
TH = np.arange(-180.0, 180.0, 1.0)


def sd0(pos, th, F):
    return robust_mvdr(Gam(pos, F), A_of(pos, th, F), 0.0)


def fi_weights(pos, th, F, f_ref):
    """等宽：每个频点拟合 f_ref 的 SD0 方向图（复数响应），加载二分到 WNG ≥ 0 dB。返回 F × M。"""
    w_ref = sd0(pos, th, np.array([float(f_ref)]))[0]
    Aref = np.stack([A_of(pos, t, np.array([float(f_ref)]))[0] for t in TH], 1)    # M × Θ
    target = (w_ref.conj() @ Aref)                                                 # Θ
    W = []
    for f in F:
        A = np.stack([A_of(pos, t, np.array([float(f)]))[0] for t in TH], 1)       # M × Θ
        a0 = A_of(pos, th, np.array([float(f)]))[0]
        Q = A @ A.conj().T; b = A @ target.conj()
        sc = np.real(np.trace(Q)) / len(a0)
        def solve(mu):
            w = np.linalg.solve(Q + mu * sc * np.eye(len(a0)), b)
            return w / np.conj(w.conj() @ a0)                                       # 无失真：wᴴa0 = 1
        def wng(w):
            return 10 * np.log10(np.abs(w.conj() @ a0) ** 2 / np.real(w.conj() @ w))
        lo, hi = -8.0, 3.0
        if wng(solve(10 ** lo)) >= 0:
            W.append(solve(10 ** lo)); continue
        for _ in range(40):
            mid = (lo + hi) / 2
            if wng(solve(10 ** mid)) >= 0: hi = mid
            else: lo = mid
        W.append(solve(10 ** hi))
    return np.array(W)


def evaluate(pos, wfun):
    Gm = Gam(pos, F_HI); At = {t: A_of(pos, t, F_HI) for t in TALK}
    noise = lambda W: np.mean(np.real(np.einsum("fm,fmn,fn->f", W.conj(), Gm, W)))
    ag = lambda W, t: 10 * np.log10(np.mean(np.abs(np.einsum("fm,fm->f", W.conj(), At[t])) ** 2) / noise(W))
    ideal = np.array([ag(wfun(t), t) for t in TALK])
    cache, res = {}, {}
    for K in range(1, KMAX + 1):
        ctr = np.linspace(-60, 60, K) if K > 1 else np.array([0.0])
        for c in ctr:
            if round(c, 3) not in cache:
                W = wfun(c); cache[round(c, 3)] = np.array([ag(W, t) for t in TALK])
        res[K] = float(np.max(ideal - np.max(np.stack([cache[round(c, 3)] for c in ctr]), 0)))
    K1 = next((K for K in range(1, KMAX + 1) if res[K] <= 1.0), None)
    # 转到 60° 的方向图：主瓣外（第一个凹点之外，前半平面）最高旁瓣，各频点取最差
    W60 = wfun(60.0); worst = -99.0
    for i, f in enumerate(F_HI):
        p = np.array([10 * np.log10(np.abs(W60[i].conj() @ A_of(pos, t, np.array([float(f)]))[0]) ** 2 + 1e-15) for t in G.GRID])
        i0 = int(np.argmin(np.abs(G.GRID - 60.0))); ref = p[i0]; lo = i0
        while lo > 0 and p[lo - 1] <= p[lo] + 1e-9: lo -= 1
        hi = i0
        while hi < len(p) - 1 and p[hi + 1] <= p[hi] + 1e-9: hi += 1
        far = np.r_[p[:lo], p[hi + 1:]]
        if far.size: worst = max(worst, float(far.max() - ref))
    return {"K≤1dB": K1, "steer_gain_dB": round(float(np.mean(ideal)), 2), "worst_sidelobe_dB_at60": round(worst, 1), "loss_by_K": {k: round(v, 2) for k, v in res.items() if k <= 12}}


def main():
    out = {}
    arrs = {"6 麦环形 r5 cm": G.ring(6, 0.05), "6 麦环形 r4 cm": G.ring(6, 0.04), "4 麦小环 r5 cm": G.ring(4, 0.05, 45), "6 麦线阵 17.5 cm": G.lin_x(6, 0.175)}
    L = []
    for nm, pos in arrs.items():
        out[nm] = {"普通稳健超指向": evaluate(pos, lambda c: sd0(pos, c, F_HI))}
        for fr in (2000, 3000):
            out[nm][f"等宽（保持 {fr // 1000} kHz 宽度）"] = evaluate(pos, lambda c, fr=fr: fi_weights(pos, c, F_HI, fr))
        for k, v in out[nm].items():
            L.append(f"{nm} | {k}: 4–8 kHz 需要 {v['K≤1dB']} 个波束，正对增益 {v['steer_gain_dB']} dB，转到 60° 最高旁瓣 {v['worst_sidelobe_dB_at60']} dB")
    # 指向误差容忍度：稳健超指向指向 t+e，对 t 方向说话人的阵列增益损失（−60…60°，10° 步进），0.5–4 kHz 与 4–8 kHz
    out["_pointing"] = {}
    for nm, pos in arrs.items():
        for bn, F in (("0.5–4 kHz", np.arange(500, 4001, 125)), ("4–8 kHz", F_HI)):
            Gm = Gam(pos, F); noise = lambda W: np.mean(np.real(np.einsum("fm,fmn,fn->f", W.conj(), Gm, W)))
            ag = lambda W, t: 10 * np.log10(np.mean(np.abs(np.einsum("fm,fm->f", W.conj(), A_of(pos, t, F))) ** 2) / noise(W))
            for e in (5, 10, 20):
                Ls = [ag(sd0(pos, t, F), t) - ag(sd0(pos, t + e, F), t) for t in np.arange(-60, 60.1, 10)]
                out["_pointing"][f"{nm}|{bn}|{e}"] = {"mean": round(float(np.mean(Ls)), 2), "max": round(float(np.max(Ls)), 2)}
                L.append(f"{nm} {bn} 指向偏 {e}°：平均少 {np.mean(Ls):.2f} dB，最大 {np.max(Ls):.2f} dB")
    json.dump(out, open(os.path.join(ROOT, "out", "bf_fi_highband.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "out", "bf_fi_highband.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
