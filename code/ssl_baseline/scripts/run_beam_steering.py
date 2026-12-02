# -*- coding: utf-8 -*-
"""会议中屏：波束怎么跟着说话人转（深入研究 A）——不可转向 / 离散切换 / 连续指向 / 自适应，在真实条件下的收益与风险。

与 run_screen_placement.py 相同的房间、屏幕、人、空调、扬声器生成（同一套函数），另外加上：
  - 麦克风失配：每个房间每个阵列随机抽一次，增益 σ 1 dB、相位 σ 5°（波束按无误差设计，与 bf_array_geometry.py 相同）；
  - 选波束 / 指向用实际能拿到的信息（测向或波束能量），不再用真实方位；
  - 两种房间布局：长桌（③ 的生成，人沿长桌坐，90% 的人在 ±25° 内）、小会议室（人离屏近、角度散，|方位| 到 65°）。
阵列（ARRAYS）：摄像头模组 6 麦环形 r5、4 麦小环 r5、4 麦端射 4.5 cm（只能朝前）；下边框 6 / 4 麦线阵 17.5 cm；上边框 6 麦线阵 17.5 cm。

A1 单人静态（每个房间 6 人轮流当目标；开口前 1.0 s 只有噪声，说 2.0 s；指标在开口后 0.5–2.0 s 统计，即决策之后）：
  不可转向       朝正前方一个稳健超指向波束（SD0，白噪声增益 ≥ 0 dB）
  离散 K=3/5/8   ±60° 均匀 K 个预设 SD0 波束，三种选法：理想（离真实方位最近）/ 测向（离 SRP-PHAT 方位最近）/ 能量（开口后 0.5 s 比开口前 0.5 s 能量增加最多的波束）
  连续           SD0 指向 SRP-PHAT 方位（开口后 0.5 s）；另算指向偏 10° / 20° 时的损失（容差）
  自适应 MVDR    理想（噪声协方差用评估段真实噪声，指向真实方位，上限）；
                 实际（协方差用开口前 1.0 s 的混合信号估计，指向测向方位；稳健：白噪声增益 ≥ 0 dB / 无约束：只加 1e-3 对角加载）；
                 离散（同"实际"，但指向能量选出的预设波束中心，K=5）；
                 MPDR（协方差里含说话人——静音检测失效时的情形，指向测向方位，稳健）
  三种噪声条件：无回声（远端安静，只有空调 + 自噪声，会议中最常见）、回声下方 / 两侧（双讲，回声消除后残留与人声同样响）。
  指标：信噪比提升（各条件下的噪声合计）；分项另加球面扩散噪声 gd（只作分项，不进合计）；各分项另有早期语音版本 *E；早期语音信噪比 gE（直达 + 50 ms / 噪声）与 gER（直达 + 50 ms / (噪声 + 晚期混响)），分频带 gEL（<1 kHz）/ gEH（1–4 kHz）；
        目标损失（输出语音比"理想指向 SD0"低多少：tl 全部语音含混响、tle 只算直达声 + 50 ms 早期反射——后者下降才是真正把说话人压掉）；
        分项（扬声器下方）：另一位说话人 gi、空调 ga、回声 ge；选对预设波束的比例。

A2 换人发言（每个房间 3 对，A 说 2.0 s → 停 0.3 s → B 说 2.0 s，B 与 A 方位相差 ≥15°；无回声 / 扬声器下方回声持续两种条件；每 0.1 s 决策一次，决策用于下一块，严格因果）：
  理想           说话人一开口就指向真实方位（参照）
  不可转向       朝正前方
  离散 5 · 能量  每块用最近 0.3 s 各预设波束能量减去该波束噪声底（静音块递推），最大者连续 2 块胜出且高 1 dB 才切换
  离散 5 · 测向  测向跟踪器（见下）给方位，取最近的预设波束
  连续 · 测向    测向跟踪器：有声块用最近 0.3 s 做 SRP-PHAT，最近 3 个估计彼此相差 ≤10° 且中位数偏离当前 >10° 时切换（与 stream.py 的触发 b 同一思路）
  MVDR · 测向    指向同上；噪声协方差在静音块递推更新（时间常数约 1 s）；稳健（白噪声增益 ≥ 0 dB）
  说话检测：用真实的说话起止（理想 VAD），这样差别只来自方向；回声残留下的能量 VAD 不可靠，实际系统用回声消除的双讲检测。
  指标：B 开口后 0–0.5 s 与 0.5–2.0 s 的信噪比提升；切换延迟（B 开口到指向 / 波束"对了"的时间；连续：误差 ≤10°；离散：选中离 B 最近的预设波束）。

频带 300–4000 Hz（与 ③ 相同；扩到 8 kHz 在研究 C 做）。波束按水平面设计。
运行：OMP_NUM_THREADS=1 python scripts/run_beam_steering.py --rooms 30 --workers 4（每种布局 × 每种尺寸 30 个房间）
消声对照：... --rooms 20 --rt60 0 --layouts 小会议室 --sizes "65 英寸" --tag _anechoic
输出：out/beam_steering{tag}.json
"""
import argparse, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import scipy.signal as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_meeting_eval as R
import run_screen_placement as P
from ssl_baseline import metrics
from ssl_baseline.wake import WakeDOA, WakeDOAConfig
from ssl_baseline.doa import SRPConfig

FS, C, NFFT, HOP = P.FS, P.C, P.NFFT, P.HOP
BAND = P.BAND
F_ALL = np.fft.rfftfreq(NFFT, 1 / FS)
KB = np.where((F_ALL >= BAND[0]) & (F_ALL <= BAND[1]))[0]          # 只在带内算波束
FB = F_ALL[KB]
ARRAYS = ["摄像头模组 · 6 麦环形 r5 cm", "摄像头模组 · 4 麦小环 r5 cm", "摄像头模组 · 4 麦端射 4.5 cm",
          "下边框 · 6 麦线阵 17.5 cm", "下边框 · 4 麦线阵 17.5 cm", "上边框 · 6 麦线阵 17.5 cm"]
KS = (3, 5, 8)
SPAN = 60.0
T_PRE, T_SP = 1.0, 2.0                                             # A1：开口前噪声、说话长度
T_DEC = 0.5                                                        # 决策窗：开口后 0.5 s
A2_SP, A2_GAP = 2.0, 0.3
BLK = 0.1
MIS = (1.0, 5.0)                                                   # 失配：增益 σ dB、相位 σ °
FRONT = P.FRONT
CONDS = ["无回声"] + P.SPEAKERS                                     # 无回声 = 远端安静（单讲）；下方 / 两侧 = 双讲时扬声器回声残留
EARLY = 0.05                                                       # 直达声之后 50 ms 内算"早期"（可懂度有用的部分）


# ---------------- 波束权重 ----------------
def robust_mvdr(Rm, A, wng_min=0.0, mu_min=1e-9):
    """w = (R + μI)⁻¹a / (aᴴ(R + μI)⁻¹a)，每个频点取满足白噪声增益 ≥ wng_min 的最小 μ（相对 tr(R)/M）。
    Rm: F × M × M（厄米），A: F × M。wng_min=None 时 μ 固定为 mu_min（相对）。返回 F × M。"""
    F, M = A.shape
    sc = np.real(np.trace(Rm, axis1=1, axis2=2)) / M
    lam, U = np.linalg.eigh(Rm)
    lam = lam / sc[:, None]
    b = np.einsum("fmk,fm->fk", U.conj(), A)

    def w_of(mu):                                                  # mu: F
        v = np.einsum("fmk,fk->fm", U, b / (lam + mu[:, None]))
        return v / np.einsum("fm,fm->f", A.conj(), v)[:, None]

    def wng(w):
        return 10 * np.log10(np.abs(np.einsum("fm,fm->f", w.conj(), A)) ** 2 / np.real(np.einsum("fm,fm->f", w.conj(), w)))

    w0 = w_of(np.full(F, mu_min))
    if wng_min is None:
        return w0
    ok = wng(w0) >= wng_min - 1e-9
    lo, hi = np.full(F, np.log10(mu_min)), np.full(F, 3.0)
    for _ in range(40):
        mid = (lo + hi) / 2
        good = wng(w_of(10 ** mid)) >= wng_min
        hi = np.where(good, mid, hi); lo = np.where(good, lo, mid)
    return np.where(ok[:, None], w0, w_of(10 ** hi))


def steer(pos3, az):
    return P.steer(pos3, az, FB)


class Bank:
    """某个阵列的 SD0 权重缓存（按整数度）。"""
    def __init__(self, pos3):
        self.pos3, self.G, self.c = pos3, P.diffuse(pos3, FB), {}

    def w(self, az):
        k = int(round(float(np.clip(az, -90, 90))))
        if k not in self.c:
            self.c[k] = robust_mvdr(self.G, steer(self.pos3, k), 0.0)
        return self.c[k]


def mismatch(rng, M):
    return 10 ** (rng.normal(0, MIS[0], M) / 20) * np.exp(1j * np.deg2rad(rng.normal(0, MIS[1], M)))


def apply_mis(x, g):
    """对时域多通道信号乘每通道的复系数（增益 + 与频率无关的相移）。"""
    X = np.fft.rfft(x, axis=1) * g[:, None]
    return np.fft.irfft(X, n=x.shape[1], axis=1)


def stft_b(x):
    return P.stft_mc(x)[:, KB, :]                                  # M × Fb × T


def pw(W, Z):
    """每帧输出功率（带内求和）：W 为 Fb × M（固定）或 T × Fb × M（逐帧）。返回 T。"""
    if W.ndim == 2:
        y = np.einsum("fm,mft->ft", W.conj(), Z)
    else:
        y = np.einsum("tfm,mft->ft", W.conj(), Z)
    return np.sum(np.abs(y) ** 2, axis=0)


def cov(Z, wts=None):
    if wts is None:
        return np.einsum("mft,nft->fmn", Z, Z.conj()) / Z.shape[2]
    return np.einsum("mft,nft,t->fmn", Z, Z.conj(), wts) / max(wts.sum(), 1e-12)


def diffuse_z(pos3, g, nT, rng):
    """球面扩散噪声（各向同性，相干函数 sinc(2fd/c)），STFT 域直接生成，粉红谱（功率 ∝ 1/f），再乘麦克风失配 g。返回 M × Fb × T。"""
    G = P.diffuse(pos3, FB) + 1e-6 * np.eye(pos3.shape[1])[None]
    L = np.linalg.cholesky(G)
    N = (rng.normal(size=(len(FB), pos3.shape[1], nT)) + 1j * rng.normal(size=(len(FB), pos3.shape[1], nT))) / np.sqrt(2)
    Z = np.einsum("fmk,fkt->mft", L, N) / np.sqrt(FB)[None, :, None]
    return Z * g[:, None, None]


def doa_est(pos3):
    return WakeDOA(pos3[:2], FS, WakeDOAConfig(method="srp_sub", bg_subtract=False, onset=False, pad_pre=0.0, pad_post=0.0,
                                                exclude=FRONT, srp=SRPConfig(fmin=BAND[0], fmax=BAND[1])))


def wrap(a):
    return (a + 180) % 360 - 180


# ---------------- 场景 ----------------
LAYOUTS = ["长桌", "小会议室"]


def make_small(rng, size):
    """小会议室：人坐得离屏幕近、角度散（|方位| 均匀到 65°，距离 1.3–3.5 m）。屏幕、扬声器、空调、阵列中心的放法与 ③ 相同。"""
    sw, sh = P.SIZES[size]
    while True:
        L, W, H = rng.uniform(3.5, 5.5), rng.uniform(max(3.5, sw + 1.0), 5.5), rng.uniform(2.6, 3.0)
        yc = W / 2 + rng.uniform(-0.2, 0.2); zb = rng.uniform(0.85, 0.95); zt = zb + sh
        people = []
        for _ in range(400):
            az, d = np.deg2rad(rng.uniform(-65, 65)), rng.uniform(1.3, 3.5)
            q = np.array([0.1 + d * np.cos(az), yc + d * np.sin(az), rng.uniform(1.15, 1.3)])
            if 0.4 < q[1] < W - 0.4 and q[0] < L - 0.4 and all(np.linalg.norm(q[:2] - o[:2]) > 0.6 for o in people):
                people.append(q)
            if len(people) == 6:
                break
        if len(people) < 6:
            continue
        centers = {"上边框": np.array([0.085, yc, zt + 0.015]), "下边框": np.array([0.085, yc, zb - 0.015]),
                   "两端": np.array([0.085, yc, zt + 0.015]), "摄像头模组": np.array([0.13, yc, zt + 0.04])}
        spk = {"下方": [np.array([0.09, yc + s * (sw / 2 - 0.15), zb - 0.06]) for s in (-1, 1)],
               "两侧": [np.array([0.09, yc + s * (sw / 2 + 0.06), zb + sh / 2]) for s in (-1, 1)]}
        vent = np.array([rng.uniform(1.2, L - 0.6), rng.uniform(0.6, W - 0.6), H - 0.05])
        return dict(dims=[L, W, H], rt60=float(rng.uniform(0.3, 0.6)), sw=sw, people=people, centers=centers, spk=spk, vent=vent, yc=yc)


# ---------------- 一个房间 ----------------
def run_room(args):
    seed, size, layout = args[:3]
    rt_over = args[3] if len(args) > 3 else None
    arrays = args[4] if len(args) > 4 and args[4] else ARRAYS
    rng = np.random.default_rng(seed)
    sp, en = R.load("speech_zh.wav"), R.load("tv_en.wav")
    sc = P.make_scene(rng, size) if layout == "长桌" else make_small(rng, size)
    if rt_over is not None:
        sc["rt60"] = rt_over                                       # 对照：0 = 无反射（消声）
    cfgs = {k: v for k, v in P.mic_configs(sc["sw"]).items() if k in arrays}
    H, idx, _ = P.all_rirs(sc, cfgs)
    conv = lambda h, s, n: np.stack([sps.fftconvolve(s, hm)[:n] for hm in h], 0)
    banks = {nm: Bank(cfgs[nm][2]) for nm in cfgs}
    ests = {nm: doa_est(cfgs[nm][2]) for nm in cfgs if cfgs[nm][1] != "端射"}
    mis = {nm: mismatch(rng, len(idx[nm])) for nm in cfgs}
    azs_c = [float(np.rad2deg(np.arctan2(p[1] - sc["yc"], p[0] - 0.1))) for p in sc["people"]]
    out = {"A1": [], "A2": []}

    # ===== A1 =====
    n = int((T_PRE + T_SP) * FS); s0 = int(T_PRE * FS); sd = s0 + int(T_DEC * FS)
    far = sp[(st := rng.integers(0, len(sp) - n)): st + n]
    ac = R.ac_noise(n, rng)
    Y_ac = conv(H["空调"], ac, n)
    Y_echo = {s: sum(conv(H[f"扬声器{s}{j}"], far, n) for j in range(2)) for s in P.SPEAKERS}
    for ti, p in enumerate(sc["people"]):
        on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
        seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + int(T_SP * FS)]
        tgt = np.zeros(n); tgt[s0:s0 + len(seg)] = seg
        Y_t = conv(H[f"人{ti}"], tgt, n)
        h = H[f"人{ti}"]; he = np.zeros_like(h)
        for m in range(h.shape[0]):
            k1 = int(np.argmax(np.abs(h[m]) >= 0.3 * np.abs(h[m]).max())) + int(EARLY * FS); he[m, :k1] = h[m, :k1]
        Y_te = conv(he, tgt, n)
        cand = [j for j in range(6) if j != ti and abs(azs_c[j] - azs_c[ti]) >= 30] or [j for j in range(6) if j != ti]
        ji = cand[rng.integers(len(cand))]
        Y_int = conv(H[f"人{ji}"], en[(st2 := rng.integers(0, len(en) - n)): st2 + n], n)
        white = rng.normal(0, 1, Y_t.shape)
        sgn = 1.0 if rng.random() < 0.5 else -1.0
        for nm, (loc, form, pos3) in cfgs.items():
            ii, c, bk, g = idx[nm], sc["centers"][loc], banks[nm], mis[nm]
            az_true = float(np.rad2deg(np.arctan2(p[1] - c[1], p[0] - c[0])))
            yt = Y_t[ii]; pt = R.band_power(yt, s0, n)
            comp = {"t": yt, "te": Y_te[ii], "空调": Y_ac[ii] * np.sqrt(pt / R.band_power(Y_ac[ii], s0, n) / 10 ** 1.5),
                    "自噪声": white[: len(ii)] * np.sqrt(np.mean(yt[:, s0:] ** 2) / 1e3), "人": Y_int[ii]}
            for s in P.SPEAKERS:
                ye = Y_echo[s][ii]; comp[f"回声{s}"] = ye * np.sqrt(pt / R.band_power(ye, s0, n))
            comp["回声无回声"] = np.zeros_like(yt)
            comp = {k: apply_mis(v, g) for k, v in comp.items()}
            Z = {k: stft_b(v) for k, v in comp.items()}                      # 整段
            Z["tl"] = Z["t"] - Z["te"]                                       # 晚期混响（直达 + 50 ms 之后）
            Z["扩散"] = diffuse_z(pos3, g, Z["t"].shape[2], rng)               # 只用于分项（不进合计）
            nT = Z["t"].shape[2]; tfr = (np.arange(nT) * HOP + NFFT / 2) / FS
            fe = tfr >= T_PRE + T_DEC; fpre = tfr < T_PRE - 0.05; fdec = (tfr >= T_PRE) & (tfr < T_PRE + T_DEC)
            fpre5 = (tfr >= T_PRE - 0.55) & (tfr < T_PRE - 0.05)
            row = {"seed": seed, "size": size, "layout": layout, "array": nm, "form": form, "talker": ti, "az": round(az_true, 1),
                   "dist": round(float(np.linalg.norm(p - c)), 2)}
            ref_t, ref_te = {}, {}

            def noise_z(s):
                return Z["空调"] + Z[f"回声{s}"] + Z["自噪声"]

            def score(bn, W, s, frames=fe):
                Zn = noise_z(s)
                pt_o = pw(W, Z["t"][..., frames]).sum(); pn_o = pw(W, Zn[..., frames]).sum()
                pt_i = np.mean(np.abs(Z["t"][..., frames]) ** 2); pn_i = np.mean(np.abs(Zn[..., frames]) ** 2)
                row[f"g[{bn}][{s}]"] = round(float(10 * np.log10(pt_o / pn_o) - 10 * np.log10(pt_i / pn_i)), 2)
                pte_o = pw(W, Z["te"][..., frames]).sum()
                pl_o = pw(W, Z["tl"][..., frames]).sum(); pte_i = np.mean(np.abs(Z["te"][..., frames]) ** 2); pl_i = np.mean(np.abs(Z["tl"][..., frames]) ** 2)
                row[f"gE[{bn}][{s}]"] = round(float(10 * np.log10(pte_o / pn_o) - 10 * np.log10(pte_i / pn_i)), 2)                 # 早期语音 / 噪声
                row[f"gER[{bn}][{s}]"] = round(float(10 * np.log10(pte_o / (pn_o + pl_o)) - 10 * np.log10(pte_i / (pn_i + pl_i))), 2)   # 早期语音 / (噪声 + 晚期混响)
                if s == "无回声":                                          # 分频带：早期语音 / 噪声
                    for key, msk in (("gEL", FB < 1000), ("gEH", FB >= 1000)):
                        a_o = pw(W[msk], Z["te"][:, msk][..., frames]).sum() / pw(W[msk], Zn[:, msk][..., frames]).sum()
                        a_i = np.mean(np.abs(Z["te"][:, msk][..., frames]) ** 2) / np.mean(np.abs(Zn[:, msk][..., frames]) ** 2)
                        row[f"{key}[{bn}]"] = round(float(10 * np.log10(a_o / a_i)), 2)
                if bn == "连续 · 理想":
                    ref_t[s], ref_te[s] = pt_o, pte_o
                else:
                    row[f"tl[{bn}][{s}]"] = round(float(10 * np.log10(pt_o / ref_t[s])), 2)
                    row[f"tle[{bn}][{s}]"] = round(float(10 * np.log10(pte_o / ref_te[s])), 2)      # 早期语音（直达 + 50 ms）的损失
                if s == "下方":                                            # 分项：另一位说话人、空调（接近扩散）、回声（下方）
                    for key, comp_k in (("gi", "人"), ("ga", "空调"), ("ge", "回声下方"), ("gd", "扩散")):
                        px_o = pw(W, Z[comp_k][..., frames]).sum(); px_i = np.mean(np.abs(Z[comp_k][..., frames]) ** 2)
                        row[f"{key}[{bn}]"] = round(float(10 * np.log10(pt_o / px_o) - 10 * np.log10(pt_i / px_i)), 2)
                        row[f"{key}E[{bn}]"] = round(float(10 * np.log10(pte_o / px_o) - 10 * np.log10(pte_i / px_i)), 2)   # 早期语音 / 该干扰

            for s in CONDS:
                mix_t = comp["t"] + comp["空调"] + comp[f"回声{s}"] + comp["自噪声"]
                Zmix = Z["t"] + noise_z(s)
                score("连续 · 理想", bk.w(az_true if form != "端射" else 0.0), s)
                score("不可转向", bk.w(0.0), s)
                if form == "端射":
                    Wn = noise_z(s)
                    A = steer(pos3, 0.0)
                    score("MVDR · 理想", robust_mvdr(cov(Wn[..., fe]), A, None, 1e-3), s)
                    score("MVDR · 实际", robust_mvdr(cov(Zmix[..., fpre]), A, 0.0), s)
                    continue
                a_est = float(wrap(ests[nm].localize(mix_t, s0, s0 + int(T_DEC * FS)).az))
                row[f"doa_err[{s}]"] = round(float(metrics.angdiff(a_est, az_true)), 1)
                for K in KS:
                    ctr = np.linspace(-SPAN, SPAN, K)
                    i_id = int(np.argmin(np.abs(ctr - az_true))); i_doa = int(np.argmin(np.abs(ctr - a_est)))
                    e_on = np.array([pw(bk.w(cc), Zmix[..., fdec]).mean() for cc in ctr])
                    e_pre = np.array([pw(bk.w(cc), Zmix[..., fpre5]).mean() for cc in ctr])
                    i_en = int(np.argmax(e_on - e_pre))
                    for tag, i in (("理想", i_id), ("测向", i_doa), ("能量", i_en)):
                        score(f"离散{K} · {tag}", bk.w(ctr[i]), s)
                        row[f"hit[离散{K} · {tag}][{s}]"] = int(i == i_id)
                    if K == 5:
                        i_en5 = i_en; ctr5 = ctr
                score("连续 · 测向", bk.w(a_est), s)
                for d in (10, 20):
                    score(f"连续 · 偏{d}°", bk.w(az_true + sgn * d), s)
                A_t, A_e = steer(pos3, az_true), steer(pos3, a_est)
                score("MVDR · 理想", robust_mvdr(cov(noise_z(s)[..., fe]), A_t, None, 1e-3), s)
                Rpre = cov(Zmix[..., fpre])
                score("MVDR · 实际", robust_mvdr(Rpre, A_e, 0.0), s)
                score("MVDR · 实际无约束", robust_mvdr(Rpre, A_e, None, 1e-3), s)
                score("MVDR · 离散5", robust_mvdr(Rpre, steer(pos3, ctr5[i_en5]), 0.0), s)
                score("MPDR · 含说话人", robust_mvdr(cov(Zmix[..., fdec]), A_e, 0.0), s)
            out["A1"].append(row)

    # ===== A2 换人 =====
    nA, nG = int(A2_SP * FS), int(A2_GAP * FS)
    n2 = int(T_PRE * FS) + 2 * nA + nG
    tA, tB = T_PRE, T_PRE + A2_SP + A2_GAP
    far2 = sp[(st := rng.integers(0, len(sp) - n2)): st + n2] if len(sp) > n2 else np.resize(sp, n2)
    ac2 = R.ac_noise(n2, rng)
    Yac2 = conv(H["空调"], ac2, n2); Ye2 = sum(conv(H[f"扬声器下方{j}"], far2, n2) for j in range(2))
    pairs = [(i, j) for i in range(6) for j in range(6) if i != j and abs(azs_c[i] - azs_c[j]) >= 15]
    sel = [pairs[k] for k in rng.choice(len(pairs), min(3, len(pairs)), replace=False)] if pairs else []
    for (ia, ib) in sel:
        segs = []
        for _ in range(2):
            on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
            segs.append(sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + nA])
        xa = np.zeros(n2); xa[int(tA * FS): int(tA * FS) + len(segs[0])] = segs[0]
        xb = np.zeros(n2); xb[int(tB * FS): int(tB * FS) + len(segs[1])] = segs[1]
        Ya, Yb = conv(H[f"人{ia}"], xa, n2), conv(H[f"人{ib}"], xb, n2)
        hb = H[f"人{ib}"]; hbe = np.zeros_like(hb)
        for m in range(hb.shape[0]):
            k1 = int(np.argmax(np.abs(hb[m]) >= 0.3 * np.abs(hb[m]).max())) + int(EARLY * FS); hbe[m, :k1] = hb[m, :k1]
        Ybe = conv(hbe, xb, n2)
        white = rng.normal(0, 1, Ya.shape)
        for nm, (loc, form, pos3) in cfgs.items():
            if form == "端射":
                continue
            ii, c, bk, g = idx[nm], sc["centers"][loc], banks[nm], mis[nm]
            azA = float(np.rad2deg(np.arctan2(sc["people"][ia][1] - c[1], sc["people"][ia][0] - c[0])))
            azB = float(np.rad2deg(np.arctan2(sc["people"][ib][1] - c[1], sc["people"][ib][0] - c[0])))
            ya, yb = Ya[ii], Yb[ii]
            sA, sB = int(tA * FS), int(tB * FS)
            pt = 0.5 * (R.band_power(ya, sA, sA + nA) + R.band_power(yb, sB, sB + nA))
            ye = Ye2[ii]; yac = Yac2[ii]
            comp = {"A": ya, "B": yb, "Be": Ybe[ii], "空调": yac * np.sqrt(pt / R.band_power(yac, 0, n2) / 10 ** 1.5),
                    "回声": ye * np.sqrt(pt / R.band_power(ye, 0, n2)), "自噪声": white[: len(ii)] * np.sqrt(np.mean(ya[:, sA:sA + nA] ** 2) / 1e3)}
            comp = {k: apply_mis(v, g) for k, v in comp.items()}
            Z = {k: stft_b(v) for k, v in comp.items()}
            for cond in ("无回声", "下方"):
                Zn = Z["空调"] + Z["回声"] * (cond != "无回声") + Z["自噪声"]; Zmix = Z["A"] + Z["B"] + Zn
                mix_t = comp["A"] + comp["B"] + comp["空调"] + comp["自噪声"] + comp["回声"] * (cond != "无回声")
                nT = Zn.shape[2]; tfr = (np.arange(nT) * HOP + NFFT / 2) / FS
                nb = int(round(n2 / FS / BLK))
                act = lambda t: (tA <= t < tA + A2_SP) or (tB <= t < tB + A2_SP)       # 理想 VAD
                who = lambda t: azA if t < tB - A2_GAP / 2 else azB
                ctr = np.linspace(-SPAN, SPAN, 5)
                # 逐块决策（块 b 结束时决策，用于块 b+1）
                st_doa = {"cur": None, "hist": []}
                st_en = {"cur": 2, "floor": None, "win": None, "cnt": 0}
                Rn = cov(Zmix[..., tfr < 0.3])                                          # 初始化：开头 0.3 s（只有噪声）
                steer_hist = {k: [] for k in ("理想", "不可转向", "离散5 · 能量", "离散5 · 测向", "连续 · 测向", "MVDR · 测向")}
                Wmv_cur = bk.w(0.0)
                for b in range(nb):
                    t_end = (b + 1) * BLK
                    fr_b = (tfr >= b * BLK) & (tfr < t_end)
                    a_now = act(t_end - 1e-6)
                    # 测向跟踪器
                    if a_now:
                        s1 = int(t_end * FS); s0_ = max(0, s1 - int(0.3 * FS))
                        q = float(wrap(ests[nm].localize(mix_t, s0_, s1).az))
                        h = st_doa["hist"]; h.append(q); del h[:-3]
                        if len(h) == 3 and max(metrics.angdiff(h[i], h[j]) for i in range(3) for j in range(i + 1, 3)) <= 10:
                            med = float(np.median(h))
                            if st_doa["cur"] is None or metrics.angdiff(med, st_doa["cur"]) > 10:
                                st_doa["cur"] = med
                    else:
                        st_doa["hist"] = []
                    # 能量选择
                    f3 = (tfr >= t_end - 0.3) & (tfr < t_end)
                    e = np.array([pw(bk.w(cc), Zmix[..., f3]).mean() for cc in ctr])
                    if not a_now:
                        st_en["floor"] = e if st_en["floor"] is None else 0.7 * st_en["floor"] + 0.3 * e
                        st_en["cnt"] = 0
                    elif st_en["floor"] is not None:
                        sc_ = 10 * np.log10(np.maximum(e - st_en["floor"], 1e-12) / st_en["floor"])
                        best = int(np.argmax(sc_))
                        if best != st_en["cur"] and sc_[best] > sc_[st_en["cur"]] + 1.0:
                            st_en["cnt"] = st_en["cnt"] + 1 if st_en.get("cand") == best else 1; st_en["cand"] = best
                            if st_en["cnt"] >= 2:
                                st_en["cur"] = best; st_en["cnt"] = 0
                        else:
                            st_en["cnt"] = 0
                    # MVDR：静音块更新噪声协方差（每帧 α=0.985，约 1 s）
                    if not a_now and fr_b.any():
                        for k in np.where(fr_b)[0]:
                            Rn = 0.985 * Rn + 0.015 * np.einsum("mf,nf->fmn", Zmix[:, :, k], Zmix[:, :, k].conj())
                    cur = st_doa["cur"] if st_doa["cur"] is not None else 0.0
                    steer_hist["理想"].append(who(t_end) if t_end >= tA else 0.0)
                    steer_hist["不可转向"].append(0.0)
                    steer_hist["离散5 · 能量"].append(float(ctr[st_en["cur"]]))
                    steer_hist["离散5 · 测向"].append(float(ctr[int(np.argmin(np.abs(ctr - cur)))]))
                    steer_hist["连续 · 测向"].append(cur)
                    steer_hist["MVDR · 测向"].append(cur)
                    if b == 0 or steer_hist["MVDR · 测向"][-1] != steer_hist["MVDR · 测向"][-2] or not a_now:
                        Wmv_cur = robust_mvdr(Rn, steer(pos3, cur), 0.0)
                    steer_hist.setdefault("_mv", []).append(Wmv_cur)
                # 逐帧权重：块 b 的决策用于块 b+1；理想用当前块
                blk_of = np.minimum((tfr / BLK).astype(int), nb - 1)
                row = {"seed": seed, "size": size, "layout": layout, "cond": cond, "array": nm, "azA": round(azA, 1), "azB": round(azB, 1)}
                fB0 = (tfr >= tB) & (tfr < tB + 0.5); fB1 = (tfr >= tB + 0.5) & (tfr < tB + A2_SP)
                for mth in ("理想", "不可转向", "离散5 · 能量", "离散5 · 测向", "连续 · 测向", "MVDR · 测向"):
                    hs = steer_hist[mth]
                    if mth == "理想":
                        per_frame_az = [who(t) if t >= tA else 0.0 for t in tfr]
                    else:
                        per_frame_az = [0.0 if bi == 0 else hs[bi - 1] for bi in blk_of]
                    if mth == "MVDR · 测向":
                        Wt = np.stack([bk.w(0.0) if bi == 0 else steer_hist["_mv"][bi - 1] for bi in blk_of], 0)
                    else:
                        Wt = np.stack([bk.w(a) for a in per_frame_az], 0)
                    for tag, fr in (("0–0.5s", fB0), ("0.5–2s", fB1)):
                        pt_o = pw(Wt[fr], Z["B"][..., fr]).sum(); pn_o = pw(Wt[fr], Zn[..., fr]).sum()
                        pt_i = np.mean(np.abs(Z["B"][..., fr]) ** 2); pn_i = np.mean(np.abs(Zn[..., fr]) ** 2)
                        pe_o = pw(Wt[fr], Z["Be"][..., fr]).sum(); pl_o = pw(Wt[fr], (Z["B"] - Z["Be"])[..., fr]).sum()
                        pe_i = np.mean(np.abs(Z["Be"][..., fr]) ** 2); pl_i = np.mean(np.abs((Z["B"] - Z["Be"])[..., fr]) ** 2)
                        row[f"gER[{mth}][{tag}]"] = round(float(10 * np.log10(pe_o / (pn_o + pl_o)) - 10 * np.log10(pe_i / (pn_i + pl_i))), 2)
                        row[f"g[{mth}][{tag}]"] = round(float(10 * np.log10(pt_o / pn_o) - 10 * np.log10(pt_i / pn_i)), 2)
                    if mth not in ("理想", "不可转向"):
                        i_B = int(np.argmin(np.abs(ctr - azB)))
                        ok = []
                        for bi in range(int(round(tB / BLK)), nb):
                            a_ = hs[bi]
                            ok.append(int(np.argmin(np.abs(ctr - a_))) == i_B if mth.startswith("离散") else metrics.angdiff(a_, azB) <= 10)
                        k_first = next((k for k in range(len(ok)) if all(ok[k:k + 5])), None)
                        row[f"delay[{mth}]"] = None if k_first is None else round((k_first + 1) * BLK, 1)   # +1：决策在块末
                out["A2"].append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rooms", type=int, default=30, help="每种屏幕尺寸的房间数")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--tag", default="")
    ap.add_argument("--rt60", type=float, default=None, help="对照用：所有房间改用这个 RT60（0 = 消声）")
    ap.add_argument("--layouts", default=",".join(LAYOUTS))
    ap.add_argument("--sizes", default=",".join(P.SIZES))
    ap.add_argument("--arrays", default="", help="逗号分隔的方案名（默认 ARRAYS）；房间与说话人位置不变，随机的开口时刻等会不同")
    a = ap.parse_args()
    lays = a.layouts.split(","); sizes = a.sizes.split(",")
    arrs = a.arrays.split(",") if a.arrays else ARRAYS
    jobs = [(a.seed * 1000 + 100 * LAYOUTS.index(lay) + k, size, lay, a.rt60, arrs) for lay in lays for size in sizes for k in range(a.rooms)]
    t0 = time.time(); res = {"A1": [], "A2": []}
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(run_room, jobs)):
            for k in res:
                res[k] += r[k]
            print(f"[{time.time() - t0:5.0f}s] 房间 {i + 1}/{len(jobs)}", flush=True)
    json.dump({"setup": {"rooms_per_size_layout": a.rooms, "layouts": lays, "sizes": sizes, "rt60_override": a.rt60, "seed": a.seed, "arrays": arrs, "Ks": KS, "span": SPAN, "mismatch": MIS,
                         "band_hz": BAND, "A1": f"开口前 {T_PRE} s，说 {T_SP} s，决策窗 {T_DEC} s，评估开口后 {T_DEC}–{T_SP} s",
                         "A2": f"A 说 {A2_SP} s，停 {A2_GAP} s，B 说 {A2_SP} s；块 {BLK} s；扬声器下方",
                         "levels": "空调带内 SNR 15 dB；回声残留 0 dB；自噪声 30 dB"},
               **res}, open(os.path.join(ROOT, "out", f"beam_steering{a.tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("完成", len(res["A1"]), len(res["A2"]))


if __name__ == "__main__":
    main()
