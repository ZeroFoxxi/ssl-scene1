# -*- coding: utf-8 -*-
"""会议中屏：阵列形态 × 麦克风数量 → 波束聚焦；固定波束与可转向波束；麦克风误差的影响（自由场计算）。

回答 mentor 12-01 / 12-02 的问题（只看 2 / 4 / 6 麦；规划第 8 页"形态与聚焦"、第 7 页"可转向 / 不可转向""双麦差分"）。
坐标：屏幕 / 前墙沿 x 轴，房间在 +y（正前方），z 向上；说话人在水平面内，方位 θ 从正前方算起，向右为正。
阵列（ARRAYS）：
  侧射（沿屏幕排列）：2 麦 6 / 10.5 cm；4 麦线阵 10.5 / 17.5 cm；6 麦线阵 10.5 / 17.5 cm
  环形（水平放置，如摄像头模组顶部）：4 麦 r3 / r5 cm；6 麦 r4 / r5 cm
  端射（垂直于屏幕、朝房间排列，差分式）：2 麦 1.5 / 2.5 cm；4 麦 4.5 cm（Neat 一类）——只能固定朝前，不能左右转向
波束：
  DS   延迟求和
  SD   超指向：扩散噪声下的 MVDR（差分阵列是它在端射小间距下的特例），对角加载使白噪声增益 WNG ≥ 门限；
       门限取 −10 dB（激进）与 0 dB（稳健）两档
指标（0.5–4 kHz 语音频带；单频点另给 250–4000 Hz）：
  1. 聚焦：−3 dB 主瓣宽度（前方半平面）、指向性指数 DI、白噪声增益 WNG；
  2. 麦克风误差：各麦增益误差 N(0, σg) dB、相位误差 N(0, σp)°，σ =（0.5 dB, 2°）与（1 dB, 5°）两档，300 次抽样，
     报告实际 DI 的中位数（权重按无误差设计，误差只存在于真实麦克风）；
  3. 可转向：指向 0° / 30° / 60° 的主瓣宽度；端射阵列不可转向；
  4. 固定还是可转向：说话人在 ±60° 内时，"对说话人方向的阵列增益"（目标增益 / 扩散噪声增益，频带平均）
     ——可转向 = 每个说话人用正对他的波束；固定 K 个 = K 个波束均匀分布在 ±60°，取最好的一个；
     报告固定比可转向平均 / 最坏低多少，以及最坏 ≤1 dB 需要几个固定波束；
  5. 测向偏 10° 的目标损失（DS）；空间混叠起始频率。
不含混响、机身遮挡与安装面反射、仰角（说话人比阵列低）——这些在房间仿真（run_screen_placement.py）里看。
运行：python scripts/bf_array_geometry.py  →  out/bf_array_geometry.json、figures/fig_bf_*.png
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = 343.0
FREQS = [250, 500, 1000, 2000, 4000]
FB = np.arange(500, 4001, 125)                                       # 语音频带
GRID = np.arange(-90.0, 90.01, 0.5)                                  # 前方半平面
TOL = {"0.5dB2°": (0.5, 2.0), "1dB5°": (1.0, 5.0)}
N_MC = 300
BEAMS = {"DS": None, "SD−10": -10.0, "SD0": 0.0}                     # 波束名 → WNG 门限（dB）


def lin_x(n, ap):                                                    # 沿屏幕（侧射）
    x = (np.arange(n) - (n - 1) / 2) * (ap / (n - 1))
    return np.stack([x, np.zeros(n), np.zeros(n)], 1)


def lin_y(n, ap):                                                    # 垂直于屏幕、朝房间（端射）
    y = (np.arange(n) - (n - 1) / 2) * (ap / (n - 1))
    return np.stack([np.zeros(n), y, np.zeros(n)], 1)


def ring(n, r, rot=0.0):
    t = np.deg2rad(rot + 360.0 * np.arange(n) / n)
    return np.stack([r * np.sin(t), r * np.cos(t), np.zeros(n)], 1)


ARRAYS = {
    "2 麦侧射 6 cm": ("侧射", lin_x(2, 0.06)), "2 麦侧射 10.5 cm": ("侧射", lin_x(2, 0.105)),
    "2 麦端射 1.5 cm": ("端射", lin_y(2, 0.015)), "2 麦端射 2.5 cm": ("端射", lin_y(2, 0.025)),
    "4 麦线阵 10.5 cm": ("侧射", lin_x(4, 0.105)), "4 麦线阵 17.5 cm": ("侧射", lin_x(4, 0.175)),
    "4 麦小环 r3 cm": ("环形", ring(4, 0.03, 45)), "4 麦小环 r5 cm": ("环形", ring(4, 0.05, 45)),
    "4 麦端射 4.5 cm": ("端射", lin_y(4, 0.045)),
    "6 麦线阵 10.5 cm": ("侧射", lin_x(6, 0.105)), "6 麦线阵 17.5 cm": ("侧射", lin_x(6, 0.175)),
    "6 麦环形 r4 cm": ("环形", ring(6, 0.04)), "6 麦环形 r5 cm": ("环形", ring(6, 0.05)),
}


def steer(pos, th, f):
    u = np.array([np.sin(np.deg2rad(th)), np.cos(np.deg2rad(th)), 0.0])
    return np.exp(2j * np.pi * f * (pos @ u) / C)


def diffuse(pos, f):
    d = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
    return np.sinc(2 * f * d / C)                                    # 球面各向同性扩散噪声；np.sinc(x) = sin(πx)/(πx)


def di_wng(w, a, G, g=None):
    """指向性指数与白噪声增益（dB）。g：各麦实际复响应（误差）；权重 w 按无误差设计。"""
    if g is not None:
        a, G = g * a, G * np.outer(g, g.conj())
    num = np.abs(w.conj() @ a) ** 2
    return 10 * np.log10(num / np.real(w.conj() @ G @ w)), 10 * np.log10(num / np.real(w.conj() @ w))


def weights(pos, th, f, beam):
    a = steer(pos, th, f)
    lim = BEAMS[beam]
    if lim is None:
        return a / len(a)
    G = diffuse(pos, f)
    for mu in np.r_[0.0, np.logspace(-8, 2, 201)]:                   # 加载从小到大，取第一个满足 WNG 门限的（指向性最高）
        Gi = np.linalg.solve(G + mu * np.eye(len(a)), a)
        w = Gi / (a.conj() @ Gi)
        if di_wng(w, a, G)[1] >= lim - 1e-9:
            return w
    return a / len(a)


def pattern(pos, w, f):
    A = np.stack([steer(pos, t, f) for t in GRID])
    return 10 * np.log10(np.abs(A @ w.conj()) ** 2 + 1e-15)


def beamwidth(pos, th, f, beam):
    """−3 dB 主瓣宽度（°），相对指向方向的增益；在 ±90° 内找不到边界的一侧记到边界（返回 True）。"""
    p = pattern(pos, weights(pos, th, f, beam), f)
    i0 = int(np.argmin(np.abs(GRID - th))); ref = p[i0]
    lo = i0
    while lo > 0 and p[lo] > ref - 3: lo -= 1
    hi = i0
    while hi < len(GRID) - 1 and p[hi] > ref - 3: hi += 1
    return float(GRID[hi] - GRID[lo]), bool(lo == 0 or hi == len(GRID) - 1)


def array_gain(pos, w_of_f, th):
    """对方位 th 的说话人：频带平均的目标功率增益 / 频带平均的扩散噪声功率增益（dB）。"""
    t = np.mean([np.abs(w_of_f(f).conj() @ steer(pos, th, f)) ** 2 for f in FB])
    n = np.mean([np.real(w_of_f(f).conj() @ diffuse(pos, f) @ w_of_f(f)) for f in FB])
    return 10 * np.log10(t / n)


def fixed_vs_steer(pos, kind, beam, K, span=60.0):
    talkers = np.arange(-span, span + 0.01, 2.5)
    Wt = {t: {f: weights(pos, t, f, beam) for f in FB} for t in talkers}
    ideal = np.array([array_gain(pos, lambda f, t=t: Wt[t][f], t) for t in talkers])
    if kind == "端射":                                                # 端射：只有朝正前方一个固定波束
        W0 = {f: weights(pos, 0.0, f, beam) for f in FB}
        fixed = np.array([array_gain(pos, lambda f: W0[f], t) for t in talkers])
    else:
        centers = np.linspace(-span, span, K) if K > 1 else np.array([0.0])
        Wc = {c: {f: weights(pos, c, f, beam) for f in FB} for c in centers}
        fixed = np.array([max(array_gain(pos, lambda f, c=c: Wc[c][f], t) for c in centers) for t in talkers])
    return talkers, ideal, fixed


def mc_di(pos, f, beam, sg, sp, rng):
    a, G = steer(pos, 0.0, f), diffuse(pos, f)
    w = weights(pos, 0.0, f, beam)
    v = []
    for _ in range(N_MC):
        g = 10 ** (rng.normal(0, sg, len(a)) / 20) * np.exp(1j * np.deg2rad(rng.normal(0, sp, len(a))))
        v.append(di_wng(w, a, G, g)[0])
    return float(np.median(v))


def alias_freq(pos):
    for f in np.arange(250, 8001, 125):
        p = pattern(pos, weights(pos, 0.0, f, "DS"), f); ref = p[np.argmin(np.abs(GRID))]
        bw, _ = beamwidth(pos, 0.0, f, "DS")
        far = np.abs(GRID) > max(bw, 20)
        if far.any() and p[far].max() >= ref - 1:
            return int(f)
    return None


def main():
    rng = np.random.default_rng(0)
    res = {}
    for name, (kind, pos) in ARRAYS.items():
        r = {"form": kind, "n": len(pos), "size_cm": round(100 * float(np.max(np.linalg.norm(pos[:, None] - pos[None], axis=-1))), 1)}
        for beam in BEAMS:
            q = {}
            for f in FREQS:
                a, G = steer(pos, 0.0, f), diffuse(pos, f)
                di, wng = di_wng(weights(pos, 0.0, f, beam), a, G)
                q[f] = {"DI_dB": round(float(di), 2), "WNG_dB": round(float(wng), 2),
                        "DI_err": {k: round(mc_di(pos, f, beam, *v, rng), 2) for k, v in TOL.items()},
                        "BW": {th: beamwidth(pos, th, f, beam) for th in ((0,) if kind == "端射" else (0, 30, 60))}}
            r[beam] = q
            fv = {}
            for K in ((1,) if kind == "端射" else (3, 5, 7)):
                t, ideal, fixed = fixed_vs_steer(pos, kind, beam, K)
                fv[K] = {"mean_loss": round(float(np.mean(ideal - fixed)), 2), "max_loss": round(float(np.max(ideal - fixed)), 2)}
            r[beam + "_fixed"] = fv
            if kind != "端射":
                r[beam + "_beams_for_1dB"] = next((K for K in range(2, 14) if np.max(np.subtract(*fixed_vs_steer(pos, kind, beam, K)[1:])) <= 1.0), None)
            t, ideal, fixed = fixed_vs_steer(pos, kind, beam, 5)
            r[beam + "_AG_vs_angle"] = {"angles": t.tolist(), "steered": np.round(ideal, 2).tolist(), "fixed5": np.round(fixed, 2).tolist()}
        g = [np.abs((steer(pos, 10.0, f) / len(pos)).conj() @ steer(pos, 0.0, f)) ** 2 for f in FB]
        r["DS_err10_loss_dB"] = round(float(-10 * np.log10(np.mean(g))), 2)
        r["alias_hz"] = alias_freq(pos)
        res[name] = r
        print(f"{name}: DI 1k DS/SD−10/SD0 {r['DS'][1000]['DI_dB']}/{r['SD−10'][1000]['DI_dB']}/{r['SD0'][1000]['DI_dB']}，"
              f"误差(1dB5°)后 {r['DS'][1000]['DI_err']['1dB5°']}/{r['SD−10'][1000]['DI_err']['1dB5°']}/{r['SD0'][1000]['DI_err']['1dB5°']}；"
              f"2k 主瓣 DS {r['DS'][2000]['BW'][0][0]:.0f}°；固定≤1dB 需 DS {r.get('DS_beams_for_1dB')} / SD0 {r.get('SD0_beams_for_1dB')}", flush=True)
    out = {"setup": {"what": "阵列形态 × 麦克风数量 → 波束聚焦；固定 / 可转向；麦克风误差（自由场、远场、各向同性扩散噪声）",
                     "freqs_hz": FREQS, "band_hz": [int(FB[0]), int(FB[-1])], "beams": {k: v for k, v in BEAMS.items()},
                     "tolerances": TOL, "n_mc": N_MC, "fixed_span_deg": 60, "c": C,
                     "geometry": "屏幕沿 x，房间在 +y；侧射沿屏幕，端射垂直于屏幕朝房间，环形水平",
                     "note": "主瓣宽度只在前方半平面量，超出 ±90° 记到边界（True）；不含混响、遮挡、安装面反射与仰角"},
           "results": res}
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "out", "bf_array_geometry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
