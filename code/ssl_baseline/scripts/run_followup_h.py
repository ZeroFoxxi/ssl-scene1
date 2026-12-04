# -*- coding: utf-8 -*-
"""会议中屏：研究 H——三项补充仿真（学术调研 PPT“下一步仿真”）。

房间、屏幕、人、空调、扬声器、麦克风失配（增益 σ 1 dB、相位 σ 5°）与研究 A（run_beam_steering.py）相同，
种子公式也相同（默认 --seed 2027），所以房间与座位和研究 A 一致。频带 300–4000 Hz，波束按水平面设计。

H1 两人同时说（相隔多少度时固定波束还够用）
  每个目标人随机配 2 位干扰人；干扰人从头说到尾，目标人在 T_PRE = 1.2 s 开口、说 2.0 s；
  评估段 = 开口后 0.5–2.0 s（决策之后）。输入 SIR 0 dB（评估段带内功率相等），另加空调 15 dB、自噪声 30 dB（相对目标）。
  测向（开口后 0.5 s）：GEVD-MUSIC（背景 = 开口前，只有干扰人 + 噪声）与 SRP-PHAT（不用背景）。
  波束：
    固定5 · 理想 / GEVD / SRP   ±60° 5 个稳健超指向（SD0，白噪声增益 ≥ 0 dB）预设波束，按真实方位 / 两种测向选最近的
    可转向 · 真实               SD0 指向真实方位
    MVDR · 开口前               稳健 MVDR（白噪声增益 ≥ 0 dB），协方差 = 开口前 1.1 s 混合信号（干扰人 + 噪声），指向真实方位
    MVDR · 开口前 · GEVD        同上，指向 GEVD-MUSIC 测向方位（实际可实现）
    MVDR · 上限                 协方差 = 评估段真实的干扰 + 噪声（白噪声增益 ≥ 0 dB）
    LCMV · 零点                 扩散场 + 对角加载（白噪声增益 ≥ 0 dB），约束目标 1、干扰人真实方位 0
  指标：gi（对干扰人的 SIR 提升）、g（对干扰人 + 空调 + 自噪声合计）、tle（早期语音损失，相对“可转向 · 真实”）。按两人相隔分组。

H2 前墙反射
  a. 影响：同一房间再算一次前墙（x = 0，即 pyroomacoustics 的 west 面）吸声系数 0.99 的冲激响应（其余面不变），
     比较测向（SRP-PHAT，空调条件）与固定 5 波束的拾音。注意：前墙吸声后整体 RT60 略降。
  b. 含镜像项的导向矢量：a(θ) = e^{jk u·r} + β e^{jk (Mu)·r}（r 为相对前墙平面的绝对坐标，M 为 x 取反），
     稳健超指向按此设计（扩散场相干矩阵不变），每个频点再乘一个复数，使它对该模型的响应与普通 SD0 相同（每频点信噪比不变，目标频谱加权一致）。
     β：房间真值 √(1 − α_前墙) 或固定设计值 0.7。
  指标：空调、回声下方 / 两侧，合计（空调 15 dB + 回声 0 dB + 自噪声 30 dB），tle（相对普通 SD0）。

H3 环形差分（频率不变）设计 vs 稳健超指向（只做 6 麦环形 r5）
  目标方向图：1 阶超心形 (1 + 3cosθ)/4、2 阶超心形 (−1 + 2cosθ + 5cos²θ)/6；水平面 0–358°（每 2°）最小二乘拟合 + 对角正则，
  无失真归一，正则取满足白噪声增益 ≥ 0 dB 或 ≥ −10 dB 的最小值。对照：SD0、超指向白噪声增益 ≥ −10 dB（SD−10）。
  房间指标同 H2；自由场另算指向性 DI、白噪声增益 WNG、转向 0 / 30 / 60° 的 −3 dB 波束宽度（out/followup_h_free.json）。

运行：OMP_NUM_THREADS=1 python scripts/run_followup_h.py --rooms 30 --workers 4
输出：out/followup_h{tag}.json、out/followup_h_free.json
"""
import argparse, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import scipy.signal as sps
import pyroomacoustics as pra

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_meeting_eval as R
import run_screen_placement as P
import run_beam_steering as B
from ssl_baseline import metrics
from ssl_baseline.sim import make_room
from ssl_baseline.wake import WakeDOA, WakeDOAConfig
from ssl_baseline.doa import SRPConfig

FS, HOP, NFFT = P.FS, P.HOP, P.NFFT
FB = B.FB
RING6, RING4, LIN6 = "摄像头模组 · 6 麦环形 r5 cm", "摄像头模组 · 4 麦小环 r5 cm", "下边框 · 6 麦线阵 17.5 cm"
H1_ARRAYS = [RING6, RING4, LIN6]
H2_ARRAYS = [RING6, LIN6]
T_PRE, T_SP, T_DEC = 1.2, 2.0, 0.5
CTR5 = np.linspace(-60, 60, 5)
SEP_BINS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 90), (90, 180)]
BETA_FIX = 0.7
PATTERNS = {"CDMA1": np.array([0.25, 0.75]), "CDMA2": np.array([-1 / 6, 2 / 6, 5 / 6])}   # Σ a_n cos^n θ


# ---------------- 波束设计 ----------------
def lcmv_null(G, A_t, A_i, wng_min=0.0):
    """w = R⁻¹C(CᴴR⁻¹C)⁻¹g，R = Γ + μI（μ 相对 tr(Γ)/M，取满足 WNG ≥ wng_min 的最小值），C = [a_t, a_i]，g = [1, 0]。"""
    F, M = A_t.shape
    sc = np.real(np.trace(G, axis1=1, axis2=2)) / M
    Cm = np.stack([A_t, A_i], 2)                                     # F × M × 2
    g = np.array([1.0, 0.0])

    def w_of(mu):
        Rm = G / sc[:, None, None] + mu[:, None, None] * np.eye(M)[None]
        RiC = np.linalg.solve(Rm, Cm)                                # F × M × 2
        Q = np.einsum("fmk,fml->fkl", Cm.conj(), RiC) + 1e-12 * np.eye(2)[None]
        return np.einsum("fmk,fk->fm", RiC, np.linalg.solve(Q, np.broadcast_to(g, (F, 2))[..., None])[..., 0])

    def wng(w):
        return 10 * np.log10(np.abs(np.einsum("fm,fm->f", w.conj(), A_t)) ** 2 / np.real(np.einsum("fm,fm->f", w.conj(), w)))

    lo, hi = np.full(F, -9.0), np.full(F, 4.0)
    w0 = w_of(10 ** lo); ok = wng(w0) >= wng_min
    for _ in range(36):
        mid = (lo + hi) / 2
        good = wng(w_of(10 ** mid)) >= wng_min
        hi = np.where(good, mid, hi); lo = np.where(good, lo, mid)
    return np.where(ok[:, None], w0, w_of(10 ** hi))


def steer_wall(pos3, az, D, beta):
    """含前墙镜像项的导向矢量。pos3：相对阵列中心；D：阵列中心到前墙的距离。"""
    r = pos3 + np.array([[D], [0.0], [0.0]])
    rm = r * np.array([[-1.0], [1.0], [1.0]])
    return P.steer(r, az, FB) + beta * P.steer(rm, az, FB)


def sd_wall(pos3, az, D, beta, W_ref, wng_min=0.0):
    """含镜像项的稳健超指向。再乘每个频点一个复数，使它对“直达 + 镜像”模型的响应与普通 SD0（W_ref）相同：
    每个频点的信噪比不变，只是让两者的目标频谱加权一致，带内合计的比较才公平。"""
    G = P.diffuse(pos3, FB)
    Aw = steer_wall(pos3, az, D, beta)
    W = B.robust_mvdr(G, Aw, wng_min)
    s_ref = np.einsum("fm,fm->f", W_ref.conj(), Aw); s = np.einsum("fm,fm->f", W.conj(), Aw)
    return W * np.conj(s_ref / s)[:, None]


def cdma(pos3, az, coef, wng_min):
    """最小二乘频率不变设计：min Σ_θ |wᴴa(θ) − b(θ − az)|² + μ‖w‖²，无失真归一，μ 取满足 WNG ≥ wng_min 的最小值。"""
    th = np.arange(0, 360, 2.0)
    b = np.polynomial.polynomial.polyval(np.cos(np.deg2rad(th - az)), coef)        # G
    Ag = np.stack([P.steer(pos3, t, FB) for t in th], 1)              # F × G × M
    As = P.steer(pos3, az, FB)                                       # F × M
    M = pos3.shape[1]
    AhA = np.einsum("fgm,fgn->fmn", Ag, Ag.conj())                    # Σ a aᴴ
    rhs = np.einsum("fgm,g->fm", Ag, b)                              # Σ a b
    sc = np.real(np.trace(AhA, axis1=1, axis2=2)) / M

    def w_of(mu):
        w = np.linalg.solve(AhA + (mu * sc)[:, None, None] * np.eye(M)[None], rhs[..., None])[..., 0]
        return w / np.einsum("fm,fm->f", w.conj(), As).conj()[:, None]

    def wng(w):
        return 10 * np.log10(1.0 / np.real(np.einsum("fm,fm->f", w.conj(), w)))

    lo, hi = np.full(len(FB), -9.0), np.full(len(FB), 4.0)
    w0 = w_of(10 ** lo); ok = wng(w0) >= wng_min
    for _ in range(36):
        mid = (lo + hi) / 2
        good = wng(w_of(10 ** mid)) >= wng_min
        hi = np.where(good, mid, hi); lo = np.where(good, lo, mid)
    return np.where(ok[:, None], w0, w_of(10 ** hi))


def h3_designs(pos3, az):
    out = {"SD0": B.robust_mvdr(P.diffuse(pos3, FB), P.steer(pos3, az, FB), 0.0),
           "SD−10": B.robust_mvdr(P.diffuse(pos3, FB), P.steer(pos3, az, FB), -10.0)}
    for nm, cf in PATTERNS.items():
        for wm in (0.0, -10.0):
            out[f"{nm} WNG≥{int(wm)}"] = cdma(pos3, az, cf, wm)
    return out


# ---------------- 自由场（H3） ----------------
def free_field():
    pos3 = P.ring(6, 0.05)
    th = np.arange(-180, 180, 1.0)
    G = P.diffuse(pos3, FB)
    res = {}
    for az in (0.0, 30.0, 60.0):
        for nm, W in h3_designs(pos3, az).items():
            As = P.steer(pos3, az, FB)
            num = np.abs(np.einsum("fm,fm->f", W.conj(), As)) ** 2
            di = 10 * np.log10(num / np.real(np.einsum("fm,fmn,fn->f", W.conj(), G, W)))
            wn = 10 * np.log10(num / np.real(np.einsum("fm,fm->f", W.conj(), W)))
            resp = np.abs(np.einsum("fm,tfm->tf", W.conj(), np.stack([P.steer(pos3, t, FB) for t in th], 0))) ** 2
            resp = resp / resp[np.argmin(np.abs(th - az))][None]
            bw = []
            for k in range(len(FB)):
                above = np.abs(B.wrap(th[resp[:, k] >= 0.5] - az))
                bw.append(float(2 * above.max()) if len(above) else 0.0)
            pick = {f"{int(f)}": i for f in (500, 1000, 2000, 4000) for i in [int(np.argmin(np.abs(FB - f)))]}
            res.setdefault(nm, {})[f"{int(az)}"] = {
                "DI_dB": {k: round(float(di[i]), 2) for k, i in pick.items()},
                "WNG_dB": {k: round(float(wn[i]), 2) for k, i in pick.items()},
                "BW3_deg": {k: bw[i] for k, i in pick.items()},
                "DI_mean_dB": round(float(np.mean(di)), 2), "WNG_min_dB": round(float(np.min(wn)), 2),
                "BW3_std_deg_0.5-4k": round(float(np.std([b for b, f in zip(bw, FB) if f >= 500])), 1)}
    json.dump(res, open(os.path.join(ROOT, "out", "followup_h_free.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


# ---------------- 冲激响应（前墙吸声对照） ----------------
def rirs_absorbing_front(sc, cfgs):
    e_abs, mo = pra.inverse_sabine(sc["rt60"], sc["dims"])
    mats = {w: pra.Material(e_abs) for w in ["east", "west", "north", "south", "floor", "ceiling"]}
    mats["west"] = pra.Material(0.99)
    blocks, idx, k = [], {}, 0
    for nm, (loc, form, rel) in cfgs.items():
        blocks.append(rel + sc["centers"][loc][:, None]); idx[nm] = np.arange(k, k + rel.shape[1]); k += rel.shape[1]
    mics = np.hstack(blocks)
    srcs = {f"人{i}": p for i, p in enumerate(sc["people"])}
    for s in P.SPEAKERS:
        for j, p in enumerate(sc["spk"][s]):
            srcs[f"扬声器{s}{j}"] = p
    srcs["空调"] = sc["vent"]
    for mo_try in (min(mo, 40), min(mo, 40) - 1, min(mo, 40) - 2):
        try:
            room = pra.ShoeBox(sc["dims"], fs=FS, materials=mats, max_order=mo_try)
            for p in srcs.values():
                room.add_source(list(p))
            room.add_microphone_array(pra.MicrophoneArray(mics, FS)); room.compute_rir()
            out = {}
            for si, nm in enumerate(srcs):
                n = max(len(room.rir[m][si]) for m in range(mics.shape[1]))
                h = np.zeros((mics.shape[1], n))
                for m in range(mics.shape[1]):
                    h[m, :len(room.rir[m][si])] = room.rir[m][si]
                out[nm] = h
            return out, idx
        except RuntimeError:
            continue
    return None, idx


# ---------------- 一个房间 ----------------
def early_rir(h):
    he = np.zeros_like(h)
    for m in range(h.shape[0]):
        k1 = int(np.argmax(np.abs(h[m]) >= 0.3 * np.abs(h[m]).max())) + int(B.EARLY * FS); he[m, :k1] = h[m, :k1]
    return he


def gains(row, bn, W, Z, frames, noise_keys, ref=None, tag=""):
    """W: Fb × M。noise_keys: {名字: [分量...]}。返回目标输出功率（全部 / 早期）。"""
    pt_o = B.pw(W, Z["t"][..., frames]).sum(); pt_i = np.mean(np.abs(Z["t"][..., frames]) ** 2)
    pte_o = B.pw(W, Z["te"][..., frames]).sum()
    for nk, comps in noise_keys.items():
        Zn = sum(Z[c] for c in comps)
        pn_o = B.pw(W, Zn[..., frames]).sum(); pn_i = np.mean(np.abs(Zn[..., frames]) ** 2)
        row[f"{tag}g[{bn}][{nk}]"] = round(float(10 * np.log10(pt_o / pn_o) - 10 * np.log10(pt_i / pn_i)), 2)
    if ref is not None:
        row[f"{tag}tle[{bn}]"] = round(float(10 * np.log10(pte_o / ref[1])), 2)
        row[f"{tag}tl[{bn}]"] = round(float(10 * np.log10(pt_o / ref[0])), 2)
    return pt_o, pte_o


def run_room(args):
    seed, size, layout = args
    rng = np.random.default_rng(seed)
    sp, en = R.load("speech_zh.wav"), R.load("tv_en.wav")
    sc = P.make_scene(rng, size) if layout == "长桌" else B.make_small(rng, size)
    cfgs_all = P.mic_configs(sc["sw"])
    cfgs = {k: cfgs_all[k] for k in H1_ARRAYS}
    H, idx, _ = P.all_rirs(sc, cfgs)
    cfg2 = {k: cfgs_all[k] for k in H2_ARRAYS}
    Ha, idxa = rirs_absorbing_front(sc, cfg2)
    conv = lambda h, s, n: np.stack([sps.fftconvolve(s, hm)[:n] for hm in h], 0)
    banks = {nm: B.Bank(cfgs[nm][2]) for nm in cfgs}
    mis = {nm: B.mismatch(rng, len(idx[nm])) for nm in cfgs}
    e_abs = pra.inverse_sabine(sc["rt60"], sc["dims"])[0]
    beta_room = float(np.sqrt(1 - e_abs))
    n = int((T_PRE + T_SP) * FS); s0 = int(T_PRE * FS)
    tfr = (np.arange(1 + (n - NFFT) // HOP) * HOP + NFFT / 2) / FS
    fe = tfr >= T_PRE + T_DEC; fpre = tfr < T_PRE - 0.05
    gevd = {nm: WakeDOA(cfgs[nm][2][:2], FS, WakeDOAConfig(method="gevd_music", pad_pre=0.0, pad_post=0.0, bg_len=1.0, bg_gap=0.05,
                                                            exclude=P.FRONT, srp=SRPConfig(fmin=P.BAND[0], fmax=P.BAND[1]))) for nm in cfgs}
    srp = {nm: B.doa_est(cfgs[nm][2]) for nm in cfgs}
    ac = R.ac_noise(n, rng)
    far = sp[(st := rng.integers(0, len(sp) - n)): st + n]
    out = {"H1": [], "H2": [], "H3": [], "room": {"seed": seed, "size": size, "layout": layout, "rt60": sc["rt60"], "beta": beta_room,
                                                     "absorbing_ok": Ha is not None}}
    wall_banks, h3_banks = {}, {}
    for ti, p in enumerate(sc["people"]):
        on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
        seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + int(T_SP * FS)]
        tgt = np.zeros(n); tgt[s0:s0 + len(seg)] = seg
        Y_t, Y_te = conv(H[f"人{ti}"], tgt, n), conv(early_rir(H[f"人{ti}"]), tgt, n)
        others = [j for j in range(6) if j != ti]
        jis = [others[k] for k in rng.choice(len(others), 2, replace=False)]
        Y_int = {ji: conv(H[f"人{ji}"], en[(st2 := rng.integers(0, len(en) - n)): st2 + n], n) for ji in jis}
        Y_ac = conv(H["空调"], ac, n)
        Y_echo = {s: sum(conv(H[f"扬声器{s}{j}"], far, n) for j in range(2)) for s in P.SPEAKERS}
        white = rng.normal(0, 1, (6, n))
        for nm, (loc, form, pos3) in cfgs.items():
            ii, c, bk, g = idx[nm], sc["centers"][loc], banks[nm], mis[nm]
            az_t = float(np.rad2deg(np.arctan2(p[1] - c[1], p[0] - c[0])))
            yt = Y_t[ii]; pt = R.band_power(yt, s0, n)
            base = {"t": yt, "te": Y_te[ii], "空调": Y_ac[ii] * np.sqrt(pt / R.band_power(Y_ac[ii], s0, n) / 10 ** 1.5),
                    "自噪声": white[: len(ii)] * np.sqrt(np.mean(yt[:, s0:] ** 2) / 1e3)}
            for s in P.SPEAKERS:
                ye = Y_echo[s][ii]; base[f"回声{s}"] = ye * np.sqrt(pt / R.band_power(ye, s0, n))
            base = {k: B.apply_mis(v, g) for k, v in base.items()}
            Zb = {k: B.stft_b(v) for k, v in base.items()}
            ref_sd = bk.w(az_t)

            # ===== H1 =====
            for ji in jis:
                q = sc["people"][ji]
                az_i = float(np.rad2deg(np.arctan2(q[1] - c[1], q[0] - c[0])))
                yi = Y_int[ji][ii]; yi = yi * np.sqrt(pt / R.band_power(yi, s0, n))
                Z = dict(Zb); Z["人"] = B.stft_b(B.apply_mis(yi, g))
                mix = base["t"] + B.apply_mis(yi, g) + base["空调"] + base["自噪声"]
                row = {"seed": seed, "size": size, "layout": layout, "array": nm, "talker": ti, "interf": ji, "az": round(az_t, 1),
                       "az_i": round(az_i, 1), "sep": round(abs(az_t - az_i), 1), "dist": round(float(np.linalg.norm(p - c)), 2)}
                a_g = float(B.wrap(gevd[nm].localize(mix, s0, s0 + int(T_DEC * FS)).az))
                a_s = float(B.wrap(srp[nm].localize(mix, s0, s0 + int(T_DEC * FS)).az))
                row["err_gevd"] = round(float(metrics.angdiff(a_g, az_t)), 1); row["err_srp"] = round(float(metrics.angdiff(a_s, az_t)), 1)
                row["srp_to_interf"] = int(metrics.angdiff(a_s, az_i) < metrics.angdiff(a_s, az_t))
                row["gevd_to_interf"] = int(metrics.angdiff(a_g, az_i) < metrics.angdiff(a_g, az_t))
                nk = {"人": ["人"], "合计": ["人", "空调", "自噪声"]}
                ref = gains(row, "可转向 · 真实", ref_sd, Z, fe, nk)
                pick = lambda a: float(CTR5[np.argmin(np.abs(CTR5 - a))])
                gains(row, "固定5 · 理想", bk.w(pick(az_t)), Z, fe, nk, ref)
                gains(row, "固定5 · GEVD", bk.w(pick(a_g)), Z, fe, nk, ref)
                gains(row, "固定5 · SRP", bk.w(pick(a_s)), Z, fe, nk, ref)
                Zmix = Z["t"] + Z["人"] + Z["空调"] + Z["自噪声"]
                Rpre = B.cov(Zmix[..., fpre])
                gains(row, "MVDR · 开口前", B.robust_mvdr(Rpre, B.steer(pos3, az_t), 0.0), Z, fe, nk, ref)
                gains(row, "MVDR · 开口前 · GEVD", B.robust_mvdr(Rpre, B.steer(pos3, a_g), 0.0), Z, fe, nk, ref)
                Zn = Z["人"] + Z["空调"] + Z["自噪声"]
                gains(row, "MVDR · 上限", B.robust_mvdr(B.cov(Zn[..., fe]), B.steer(pos3, az_t), 0.0), Z, fe, nk, ref)
                gains(row, "LCMV · 零点", lcmv_null(P.diffuse(pos3, FB), B.steer(pos3, az_t), B.steer(pos3, az_i), 0.0), Z, fe, nk, ref)
                out["H1"].append(row)

            nk2 = {"空调": ["空调"], "回声下方": ["回声下方"], "回声两侧": ["回声两侧"],
                   "合计下方": ["空调", "回声下方", "自噪声"], "合计两侧": ["空调", "回声两侧", "自噪声"], "合计无回声": ["空调", "自噪声"]}
            pk = float(CTR5[np.argmin(np.abs(CTR5 - az_t))])
            # ===== H2 =====
            if nm in H2_ARRAYS:
                row = {"seed": seed, "size": size, "layout": layout, "array": nm, "talker": ti, "az": round(az_t, 1), "beta": round(beta_room, 3)}
                D = float(c[0])
                ref = gains(row, "SD0", bk.w(pk), Zb, fe, nk2)
                for bt_nm, bt in (("镜像·真值β", beta_room), ("镜像·β0.7", BETA_FIX)):
                    key = (nm, pk, bt_nm)
                    if key not in wall_banks:
                        wall_banks[key] = sd_wall(pos3, pk, D, bt, bk.w(pk), 0.0)
                    gains(row, bt_nm, wall_banks[key], Zb, fe, nk2, ref)
                mixa = base["t"] + base["空调"] + base["自噪声"]
                row["doa_err"] = round(float(metrics.angdiff(float(B.wrap(srp[nm].localize(mixa, s0, s0 + int(T_DEC * FS)).az)), az_t)), 1)
                if Ha is not None:                                     # 前墙吸声的同一房间
                    ia = idxa[nm]
                    ya_t = conv(Ha[f"人{ti}"][ia], tgt, n)
                    pta = R.band_power(ya_t, s0, n)
                    yac = conv(Ha["空调"][ia], ac, n)
                    ba = {"t": ya_t, "te": conv(early_rir(Ha[f"人{ti}"][ia]), tgt, n),
                          "空调": yac * np.sqrt(pta / R.band_power(yac, s0, n) / 10 ** 1.5),
                          "自噪声": white[: len(ia)] * np.sqrt(np.mean(ya_t[:, s0:] ** 2) / 1e3)}
                    for s in P.SPEAKERS:
                        ye = sum(conv(Ha[f"扬声器{s}{j}"][ia], far, n) for j in range(2)); ba[f"回声{s}"] = ye * np.sqrt(pta / R.band_power(ye, s0, n))
                    ba = {k: B.apply_mis(v, g) for k, v in ba.items()}
                    Za = {k: B.stft_b(v) for k, v in ba.items()}
                    gains(row, "SD0", bk.w(pk), Za, fe, nk2, tag="吸声·")
                    mixb = ba["t"] + ba["空调"] + ba["自噪声"]
                    row["吸声·doa_err"] = round(float(metrics.angdiff(float(B.wrap(srp[nm].localize(mixb, s0, s0 + int(T_DEC * FS)).az)), az_t)), 1)
                out["H2"].append(row)
            # ===== H3 =====
            if nm == RING6:
                row = {"seed": seed, "size": size, "layout": layout, "array": nm, "talker": ti, "az": round(az_t, 1)}
                Zb["扩散"] = B.diffuse_z(pos3, g, Zb["t"].shape[2], rng)
                nk3 = dict(nk2); nk3["扩散"] = ["扩散"]
                if pk not in h3_banks:
                    h3_banks[pk] = h3_designs(pos3, pk)
                ref = gains(row, "SD0", h3_banks[pk]["SD0"], Zb, fe, nk3)
                for dn, W in h3_banks[pk].items():
                    if dn != "SD0":
                        gains(row, dn, W, Zb, fe, nk3, ref)
                out["H3"].append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rooms", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--tag", default="")
    ap.add_argument("--layouts", default=",".join(B.LAYOUTS))
    ap.add_argument("--sizes", default=",".join(P.SIZES))
    a = ap.parse_args()
    free_field()
    lays = a.layouts.split(","); sizes = a.sizes.split(",")
    jobs = [(a.seed * 1000 + 100 * B.LAYOUTS.index(lay) + k, size, lay) for lay in lays for size in sizes for k in range(a.rooms)]
    t0 = time.time(); res = {"H1": [], "H2": [], "H3": [], "rooms": []}
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(run_room, jobs)):
            for k in ("H1", "H2", "H3"):
                res[k] += r[k]
            res["rooms"].append(r["room"])
            print(f"[{time.time() - t0:5.0f}s] 房间 {i + 1}/{len(jobs)}", flush=True)
    json.dump({"setup": {"rooms_per_size_layout": a.rooms, "layouts": lays, "sizes": sizes, "seed": a.seed, "mismatch": B.MIS, "band_hz": P.BAND,
                         "H1": f"干扰人全程说，目标 {T_PRE} s 开口说 {T_SP} s；输入 SIR 0 dB；评估开口后 {T_DEC}–{T_SP} s",
                         "H2": "前墙吸声 0.99 对照；镜像导向矢量 β 真值 / 0.7", "H3": "1 / 2 阶超心形最小二乘，WNG ≥ 0 / −10 dB",
                         "levels": "空调带内 SNR 15 dB；回声残留 0 dB；自噪声 30 dB"}, **res},
              open(os.path.join(ROOT, "out", f"followup_h{a.tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("完成", {k: len(res[k]) for k in ("H1", "H2", "H3")})


if __name__ == "__main__":
    main()
