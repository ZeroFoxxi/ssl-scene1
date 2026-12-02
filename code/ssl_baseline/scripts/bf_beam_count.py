# -*- coding: utf-8 -*-
"""麦克风数量 × 摆放（孔径 / 间距 / 形态）与波束个数的关系（自由场计算，mentor 12-02 补充问题）。
"波束个数" = 用 K 个预设波束（±60° 均匀）覆盖 ±60° 的说话人时，最差位置比"正对说话人的波束"损失 ≤1 dB（或 ≤3 dB）所需的最少 K。
指标与 bf_array_geometry.py 的 fixed_vs_steer 相同：对说话人方向的阵列增益（频带平均目标增益 / 频带平均扩散噪声增益）。
波束：延迟求和 DS、稳健超指向 SD0（白噪声增益 ≥ 0 dB）。频带：0.5–4 kHz、4–8 kHz。
三组扫描：
  ① 线阵、间距固定 4.3 cm（4 kHz 半波长）：N = 2…8（孔径随 N 增大）；
  ② 线阵、孔径固定 17.5 cm：N = 2…8（间距随 N 减小）；
  ③ 环形、半径固定 5 cm：N = 3…8；④ 6 麦环形半径 3–5 cm（栅瓣与低频指向性的取舍）；
另算：正对说话人时的阵列增益（判断波束本身有没有用）、转到 ±60° 不出栅瓣的最高频率（DS，旁瓣比主瓣低 1 dB 以内即视为栅瓣）、
自由度（N 个麦克风最多 N 个线性独立的波束；自适应最多压 N−1 个干扰方向）。
运行：python scripts/bf_beam_count.py → out/bf_beam_count.json / .txt
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bf_array_geometry as G
from run_beam_steering import robust_mvdr

TALK = np.arange(-60.0, 60.01, 2.5)
BANDS = {"0.5–4 kHz": np.arange(500, 4001, 125), "4–8 kHz": np.arange(4000, 8001, 250)}
KMAX = 16


def A_of(pos, th, F):
    u = np.array([np.sin(np.deg2rad(th)), np.cos(np.deg2rad(th)), 0.0])
    return np.exp(2j * np.pi * F[:, None] * (pos @ u)[None, :] / G.C)              # F × M


def Gam(pos, F):
    d = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
    return np.sinc(2 * F[:, None, None] * d[None] / G.C)                           # F × M × M


def W_of(pos, th, F, beam, Gm):
    A = A_of(pos, th, F)
    return A / A.shape[1] if beam == "DS" else robust_mvdr(Gm, A, 0.0)


def beam_count(pos, beam, F):
    Gm = Gam(pos, F)
    At = {t: A_of(pos, t, F) for t in TALK}
    noise = lambda W: np.mean(np.real(np.einsum("fm,fmn,fn->f", W.conj(), Gm, W)))
    def ag(W, t):
        return 10 * np.log10(np.mean(np.abs(np.einsum("fm,fm->f", W.conj(), At[t])) ** 2) / noise(W))
    ideal = np.array([ag(W_of(pos, t, F, beam, Gm), t) for t in TALK])
    cache, res = {}, {}
    for K in range(1, KMAX + 1):
        ctr = np.linspace(-60, 60, K) if K > 1 else np.array([0.0])
        for c in ctr:
            if round(c, 3) not in cache:
                W = W_of(pos, c, F, beam, Gm); cache[round(c, 3)] = np.array([ag(W, t) for t in TALK])
        best = np.max(np.stack([cache[round(c, 3)] for c in ctr]), 0)
        res[K] = float(np.max(ideal - best))
    need = lambda thr: next((K for K in range(1, KMAX + 1) if res[K] <= thr), None)
    return {"K≤1dB": need(1.0), "K≤3dB": need(3.0), "steer_gain_dB": round(float(np.mean(ideal)), 2), "loss_by_K": {k: round(v, 2) for k, v in res.items()}}


def grating_free(pos):
    """延迟求和转到 ±60° 时不出现栅瓣的最高频率（Hz，125 Hz 步进到 8 kHz；到 8 kHz 都没有记 8000）。
    栅瓣判定：从主瓣往两侧走到第一个凹点（方向图开始回升处），凹点之外若有比主瓣低不到 1 dB 的峰即为栅瓣；
    低频方向图接近全向、两侧没有凹点时不算栅瓣。"""
    last = None
    for f in np.arange(500, 8001, 125):
        bad = False
        for th in (60.0, -60.0):
            p = G.pattern(pos, G.weights(pos, th, f, "DS"), f)
            i0 = int(np.argmin(np.abs(G.GRID - th))); ref = p[i0]
            lo = i0
            while lo > 0 and p[lo - 1] <= p[lo] + 1e-9: lo -= 1
            hi = i0
            while hi < len(p) - 1 and p[hi + 1] <= p[hi] + 1e-9: hi += 1
            far = np.r_[p[:lo], p[hi + 1:]]
            if far.size and far.max() >= ref - 1:
                bad = True
        if bad:
            return last
        last = int(f)
    return last


def row(name, pos, kind):
    r = {"name": name, "kind": kind, "N": int(pos.shape[0]), "aperture_cm": round(float(np.ptp(pos[:, 0]) * 100 if kind == "线阵" else 2 * np.max(np.abs(pos[:, 0])) * 100), 1),
         "spacing_cm": round(float(np.min([np.linalg.norm(pos[i] - pos[j]) for i in range(len(pos)) for j in range(i + 1, len(pos))]) * 100), 2),
         "grating_free_hz": grating_free(pos), "nulls": int(pos.shape[0]) - 1}
    for beam in ("DS", "SD0"):
        for bn, F in BANDS.items():
            r[f"{beam}|{bn}"] = beam_count(pos, beam, F)
    return r


def main():
    out = {"fixed_spacing": [], "fixed_aperture": [], "ring_r5": [], "ring6_radius": [], "candidates": []}
    for r in (0.03, 0.035, 0.04, 0.045, 0.05):
        out["ring6_radius"].append(row(f"6 麦环形 r{r * 100:g} cm", G.ring(6, r), "环形"))
    for N in range(2, 9):
        out["fixed_spacing"].append(row(f"{N} 麦线阵 间距 4.3 cm", G.lin_x(N, 0.043 * (N - 1)), "线阵"))
        out["fixed_aperture"].append(row(f"{N} 麦线阵 17.5 cm", G.lin_x(N, 0.175), "线阵"))
        if N >= 3:
            out["ring_r5"].append(row(f"{N} 麦环形 r5 cm", G.ring(N, 0.05, 45 if N == 4 else 0.0), "环形"))
    for nm in ("2 麦侧射 6 cm", "4 麦小环 r5 cm", "4 麦线阵 17.5 cm", "6 麦环形 r5 cm", "6 麦线阵 17.5 cm"):
        out["candidates"].append(row(nm, G.ARRAYS[nm][1], "环形" if "环" in nm else "线阵"))
    # 与 bf_array_geometry.py 已有结果核对（SD0，0.5–4 kHz，≤1 dB）
    old = json.load(open(os.path.join(ROOT, "out", "bf_array_geometry.json"), encoding="utf-8"))["results"]
    chk = {r["name"]: (r["SD0|0.5–4 kHz"]["K≤1dB"], old[r["name"]]["SD0_beams_for_1dB"]) for r in out["candidates"]}
    out["check_vs_bf_array_geometry"] = chk
    json.dump(out, open(os.path.join(ROOT, "out", "bf_beam_count.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["核对（本脚本 vs bf_array_geometry，SD0 0.5–4 kHz ≤1 dB 所需个数）：" + "；".join(f"{k} {a} vs {b}" for k, (a, b) in chk.items())]
    for grp in ("candidates", "fixed_spacing", "fixed_aperture", "ring_r5", "ring6_radius"):
        L.append(f"\n== {grp}（K≤1dB / K≤3dB；DS 与 SD0；0.5–4 kHz | 4–8 kHz；正对增益 dB；不出栅瓣到 Hz；零陷数）")
        for r in out[grp]:
            f = lambda b, bn: r[f"{b}|{bn}"]
            L.append(f"{r['name']:<18s} 孔径 {r['aperture_cm']:>5} cm 间距 {r['spacing_cm']:>5} cm | "
                     + " | ".join(f"{b} {bn}: {f(b, bn)['K≤1dB']}/{f(b, bn)['K≤3dB']} 增益 {f(b, bn)['steer_gain_dB']}" for b in ("DS", "SD0") for bn in BANDS)
                     + f" | 栅瓣前 {r['grating_free_hz']} Hz | 零陷 {r['nulls']}")
    open(os.path.join(ROOT, "out", "bf_beam_count.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
