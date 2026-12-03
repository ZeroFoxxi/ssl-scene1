# -*- coding: utf-8 -*-
"""会议中屏：方案复核（研究 G）——推荐方案（摄像头模组 6 麦水平环形 r5）与所有可行替代、竞品同类配置放在同一批房间里比较。

与研究 ③ / A 相同的房间、屏幕、空调、扬声器生成，另外：
  1. 方案（ARRAYS）：
       推荐            摄像头模组 · 6 麦水平环形 r5
       半径敏感性      6 麦水平环形 r4 / r7.5
       竖直放置        摄像头前脸 · 6 麦竖直环形 r5（在屏幕平面内，环绕镜头）；摄像头前脸 · 6 麦 2×3 平面阵（宽 10 × 高 4 cm）
       竞品同类        XMOS XVF3800 类：4 麦方阵 边长 6.6 cm（水平）；Rally Bar 类：6 麦水平线阵（屏下 / 屏上，孔径按 17.5 cm 设定，Rally Bar 实际孔径未公开）；
                       Neat 类：4 麦端射 4.5 cm 只朝前拾音（Neat 另配测向麦克风，分析时与下边框线阵的测向组合）
       其余            4 麦小环 r5、下边框 4 麦线阵 17.5 cm
  2. 三种房间：中型（长桌，研究 ③ 的生成）、小会议室（研究 A）、大会议室（新增：9–13 × 6–8.5 m，层高 3.0–3.6 m，RT60 0.4–0.7 s，长桌，人离屏 2–11 m）。
  3. 噪声定标改为"按屏前 2.5 m 处一位参考说话人"：空调带内信噪比 15 dB、回声残留 0 dB（另算 −10 dB）、自噪声 −30 dB 都相对这位参考说话人在该阵列上的带内功率；
     于是离屏近的人信噪比更高、远的人更低（研究 ③ / A 是每个说话人都按 15 dB 定标）。
  4. 竖直阵列（在屏幕平面内）能测仰角：SRP-PHAT 在（方位 −90…90°，仰角 −40…20°）网格上搜索；水平环形与线阵仍按水平面（仰角 0）搜索方位。
     预设波束与"按测向指向"的仰角：摄像头模组 / 前脸取 −10°（人比阵列低，研究 C 的中位数），下边框取 0°；竖直阵列连续指向时用测出的仰角。
  5. A2 对话：A → B → A → B（各 2.0 s，间隔 0.3 s），比较单跟踪（现方案）与"双跟踪波束"（XMOS 的做法：记住最近两位说话人的方向）：
       连续 · 测向     测向跟踪器：最近 3 次估计彼此相差 ≤10° 且偏离当前 >10° 才切换（研究 A）
       离散5 · 测向    同上，取最近的预设波束
       双跟踪 · 快切   同上，另外记住最近 2 位已确认说话人的方向；有声块的单次估计落在某个已知方向 12° 内时，立刻切过去（不等 3 次一致）
       双跟踪 · 能量   两个波束分别对着两位已知说话人，每块比较两个波束的能量（减去各自静音时的底噪），高 1 dB 即切换；新说话人仍由测向跟踪器确认
  7. 测向搜索范围（--az-span 75）：屏蔽两侧扬声器所在的方向（人都坐在 ±65° 内），检验"双讲时测向被扬声器拉走"能否用这个常规做法消除。
  6. 说话人头部指向性（--head）：亚心形（背面 −6 dB），朝向 = 面向屏幕 ± 100° 内均匀（看屏幕或看同事）。敏感性测试，单独运行。
麦克风失配、频带（300–4000 Hz）、稳健超指向（白噪声增益 ≥ 0 dB）、稳健 MVDR（开口前 1.0 s 估计噪声）与研究 A 相同。
运行：OMP_NUM_THREADS=1 python scripts/run_scheme_review.py --rooms 20 --workers 4
      OMP_NUM_THREADS=1 python scripts/run_scheme_review.py --rooms 10 --layouts 长桌,小会议室 --head --tag _head
输出：out/scheme_review{tag}.json
"""
import argparse, json, os, sys, time, zlib
from multiprocessing import Pool
import numpy as np
import scipy.signal as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_meeting_eval as R
import run_screen_placement as P
import run_beam_steering as B
from ssl_baseline import metrics
import pyroomacoustics as pra
from pyroomacoustics.directivities import SubCardioid, DirectionVector

FS, C, NFFT, HOP = P.FS, P.C, P.NFFT, P.HOP
FB, KB = B.FB, B.KB
SPAN, BLK, T_PRE, T_SP, T_DEC = 60.0, 0.1, 1.0, 2.0, 0.5
EARLY = 0.05


def ring_v(n, r):
    """竖直环形：在屏幕平面（y–z）内。"""
    t = np.deg2rad(90.0 + 360.0 * np.arange(n) / n)
    return np.stack([np.zeros(n), r * np.cos(t), r * np.sin(t)], 0)


def grid_v(nx, nz, w, h):
    y = (np.arange(nx) - (nx - 1) / 2) * w / max(nx - 1, 1)
    z = (np.arange(nz) - (nz - 1) / 2) * h / max(nz - 1, 1)
    Y, Z = np.meshgrid(y, z)
    return np.stack([np.zeros(Y.size), Y.ravel(), Z.ravel()], 0)


# 名称 → (位置, 形态, 相对坐标, 设计仰角°, 竞品标注)
ARR = {
    "摄像头模组 · 6 麦水平环形 r5": ("摄像头模组", "环形", P.ring(6, 0.05), -10.0, "推荐方案"),
    "摄像头模组 · 6 麦水平环形 r4": ("摄像头模组", "环形", P.ring(6, 0.04), -10.0, ""),
    "摄像头模组 · 6 麦水平环形 r7.5": ("摄像头模组", "环形", P.ring(6, 0.075), -10.0, ""),
    "摄像头模组 · 5 麦环形 r5 + 圆心 1 麦": ("摄像头模组", "环形", np.concatenate([P.ring(5, 0.05), np.zeros((3, 1))], 1), -10.0, "学术数据集常见的环形 + 圆心"),
    "摄像头前脸 · 6 麦竖直环形 r5": ("摄像头前脸", "竖直", ring_v(6, 0.05), -10.0, ""),
    "摄像头前脸 · 6 麦 2×3 平面阵": ("摄像头前脸", "竖直", grid_v(3, 2, 0.10, 0.04), -10.0, ""),
    "摄像头模组 · 4 麦小环 r5": ("摄像头模组", "环形", P.ring(4, 0.05, 45), -10.0, ""),
    "摄像头模组 · 4 麦方阵 6.6 cm": ("摄像头模组", "环形", P.ring(4, 0.066 / np.sqrt(2), 45), -10.0, "XMOS XVF3800 类"),
    "下边框 · 6 麦线阵 17.5 cm": ("下边框", "侧射", P.lin_y(6, 0.175), 0.0, "Rally Bar 类（屏下）"),
    "上边框 · 6 麦线阵 17.5 cm": ("上边框", "侧射", P.lin_y(6, 0.175), -10.0, "Rally Bar 类（屏上）"),
    "下边框 · 4 麦线阵 17.5 cm": ("下边框", "侧射", P.lin_y(4, 0.175), 0.0, ""),
    "摄像头模组 · 4 麦端射 4.5 cm": ("摄像头模组", "端射", P.lin_x(4, 0.045), -10.0, "Neat 类（拾音部分）"),
}
CONDS = {"无回声": None, "下方": ("下方", 0.0), "下方−10": ("下方", -10.0), "两侧": ("两侧", 0.0), "下方·晚期": ("下方晚", 0.0)}
# 下方·晚期：回声残留只含 50 ms 之后的部分（线性回声消除抵消了直达与早期反射，剩下尾巴）；"下方"为完整回声路径（如非线性残留）
LAYOUTS = ["长桌", "小会议室", "大会议室"]


# ---------------- 几何与权重 ----------------
def unit(az, el):
    a, e = np.deg2rad(az), np.deg2rad(el)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])


def steer3(pos3, az, el):
    return np.exp(2j * np.pi * FB[:, None] * (unit(az, el) @ pos3)[None, :] / C)


class Bank:
    def __init__(self, pos3):
        self.pos3, self.G, self.c = pos3, P.diffuse(pos3, FB), {}

    def w(self, az, el):
        k = (int(round(float(np.clip(az, -90, 90)))), int(round(float(np.clip(el, -60, 60)))))
        if k not in self.c:
            self.c[k] = B.robust_mvdr(self.G, steer3(self.pos3, *k), 0.0)
        return self.c[k]


class SRP:
    """SRP-PHAT（与 WakeDOA srp_sub、无背景扣除相同的算法：帧能量门限 −30 dB → 平均互谱 → PHAT → 各麦克风对相干相加）。
    三维网格（方位 × 仰角）；els=(0,) 时退化为水平面搜索。"""
    def __init__(self, pos3, els=(0.0,), span=90.0):
        f = np.fft.rfftfreq(NFFT, 1 / FS)
        self.band = (f >= P.BAND[0]) & (f <= P.BAND[1]); fb = f[self.band]
        azs = np.arange(-span, span + 0.1, 1.0); els = np.asarray(els, float)
        self.az = np.repeat(azs, len(els)); self.el = np.tile(els, len(azs))
        u = np.stack([np.cos(np.deg2rad(self.el)) * np.cos(np.deg2rad(self.az)), np.cos(np.deg2rad(self.el)) * np.sin(np.deg2rad(self.az)),
                      np.sin(np.deg2rad(self.el))], 0)                    # 3 × G
        tau = -(pos3.T @ u) / C                                            # M × G（与 geometry.far_field_delays 同号约定）
        M = pos3.shape[1]
        self.pairs = [(i, j) for i in range(M) for j in range(i + 1, M)]
        self.st = np.stack([np.exp(1j * 2 * np.pi * fb[:, None] * (tau[i] - tau[j])[None, :]) for i, j in self.pairs], 0)   # Pp × Fb × G

    def localize(self, x, s0, s1):
        _, _, Z = sps.stft(x[:, s0:s1], FS, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None, padded=False)
        Zb = Z[:, self.band, :]
        e = np.sum(np.abs(Zb) ** 2, axis=(0, 1)); e_db = 10 * np.log10(e + 1e-20)
        w = (e_db >= e_db.max() - 30.0).astype(float); w /= w.sum()
        cr = np.stack([np.einsum("ft,ft,t->f", Zb[i], Zb[j].conj(), w) for i, j in self.pairs], 0)
        cr = cr / (np.abs(cr) + 1e-12)
        p = np.real(np.einsum("pf,pfg->g", cr, self.st))
        k = int(np.argmax(p))
        return float(self.az[k]), float(self.el[k])


# ---------------- 房间 ----------------
def make_large(rng, size):
    sw, sh = P.SIZES[size]
    while True:
        L, W, H = rng.uniform(9.0, 13.0), rng.uniform(6.0, 8.5), rng.uniform(3.0, 3.6)
        yc = W / 2 + rng.uniform(-0.3, 0.3); zb = rng.uniform(0.85, 0.95); zt = zb + sh
        x0, x1 = rng.uniform(1.8, 2.5), L - rng.uniform(1.0, 1.5)
        seats = [(x, W / 2 + s * rng.uniform(0.9, 1.1)) for x in np.arange(x0 + 0.4, x1 - 0.2, 0.8) for s in (-1, 1)]
        seats.append((x1 + 0.5, W / 2))
        seats = [s for s in seats if 0.4 < s[1] < W - 0.4 and s[0] < L - 0.3]
        if len(seats) < 12:
            continue
        idx = rng.choice(len(seats), 6, replace=False)
        people = [np.array([seats[i][0] + rng.uniform(-0.1, 0.1), seats[i][1] + rng.uniform(-0.1, 0.1), rng.uniform(1.15, 1.3)]) for i in idx]
        centers = {"上边框": np.array([0.085, yc, zt + 0.015]), "下边框": np.array([0.085, yc, zb - 0.015]),
                   "两端": np.array([0.085, yc, zt + 0.015]), "摄像头模组": np.array([0.13, yc, zt + 0.04])}
        spk = {"下方": [np.array([0.09, yc + s * (sw / 2 - 0.15), zb - 0.06]) for s in (-1, 1)],
               "两侧": [np.array([0.09, yc + s * (sw / 2 + 0.06), zb + sh / 2]) for s in (-1, 1)]}
        vent = np.array([rng.uniform(1.5, L - 1.5), rng.uniform(0.8, W - 0.8), H - 0.05])
        return dict(dims=[L, W, H], rt60=float(rng.uniform(0.4, 0.7)), sw=sw, people=people, centers=centers, spk=spk, vent=vent, yc=yc)


def rirs(sc, cfgs, head, rng):
    """所有声源到所有方案全部麦克风的 RIR。head=True 时说话人为亚心形指向（参考说话人始终正对屏幕）。"""
    blocks, idx, k = [], {}, 0
    for nm, (loc, form, rel, *_r) in cfgs.items():
        blocks.append(rel + sc["centers"][loc][:, None]); idx[nm] = np.arange(k, k + rel.shape[1]); k += rel.shape[1]
    mics = np.hstack(blocks)
    srcs = {f"人{i}": (p, None) for i, p in enumerate(sc["people"])}
    if head:
        for i, p in enumerate(sc["people"]):
            face = np.rad2deg(np.arctan2(sc["yc"] - p[1], 0.1 - p[0])) + rng.uniform(-100, 100)
            srcs[f"人{i}"] = (p, SubCardioid(DirectionVector(azimuth=face, colatitude=90, degrees=True)))
    srcs["参考"] = (sc["ref"], None)
    for s in P.SPEAKERS:
        for j, p in enumerate(sc["spk"][s]):
            srcs[f"扬声器{s}{j}"] = (p, None)
    srcs["空调"] = (sc["vent"], None)
    for attempt in range(3):
        try:
            room = P.make_room(sc["dims"], FS, sc["rt60"])
            for p, d in srcs.values():
                room.add_source(list(p), directivity=d)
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
    raise RuntimeError("RIR 计算失败")


def early_part(h):
    he = np.zeros_like(h)
    for m in range(h.shape[0]):
        k1 = int(np.argmax(np.abs(h[m]) >= 0.3 * np.abs(h[m]).max())) + int(EARLY * FS); he[m, :k1] = h[m, :k1]
    return he


def wrap(a):
    return (a + 180) % 360 - 180


# ---------------- 一个房间 ----------------
def run_room(args):
    seed, size, layout, head, arrays = args[:5]
    span = args[5] if len(args) > 5 else 90.0
    a1only = args[6] if len(args) > 6 else False
    rng = np.random.default_rng(seed)
    sp = R.load("speech_zh.wav")
    sc = {"长桌": P.make_scene, "小会议室": B.make_small, "大会议室": make_large}[layout](rng, size)
    zt = sc["centers"]["摄像头模组"][2] - 0.04
    sc["centers"]["摄像头前脸"] = np.array([0.16, sc["yc"], zt + 0.04])
    sc["ref"] = np.array([2.6, sc["yc"], 1.2])                          # 参考说话人：屏前 2.5 m、嘴高 1.2 m
    cfgs = {k: ARR[k] for k in arrays}
    H, idx = rirs(sc, cfgs, head, rng)
    conv = lambda h, s, n: np.stack([sps.fftconvolve(s, hm)[:n] for hm in h], 0)
    banks = {nm: Bank(cfgs[nm][2]) for nm in cfgs}
    srps = {nm: SRP(cfgs[nm][2], np.arange(-40.0, 20.1, 4.0) if cfgs[nm][1] == "竖直" else (0.0,), span) for nm in cfgs if cfgs[nm][1] != "端射"}
    mis = {nm: B.mismatch(np.random.default_rng([seed, zlib.crc32(nm.encode("utf-8"))]), len(idx[nm])) for nm in cfgs}
    rng = np.random.default_rng([seed, 7])     # 信号（语音段、远端、噪声）只由种子决定：敏感性运行与主运行逐样本配对
    out = {"A1": [], "A2": [], "room": {"seed": seed, "layout": layout, "size": size, "dims": [round(v, 2) for v in sc["dims"]], "rt60": round(sc["rt60"], 2)}}

    # 参考说话人功率（每个方案各自的麦克风上）
    n_ref = int(3.0 * FS)
    on = R.SPEECH_ONSETS[0]; ref_seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + n_ref]
    Y_ref = conv(H["参考"], ref_seg, n_ref)
    pref = {nm: R.band_power(Y_ref[idx[nm]], 0, n_ref) for nm in cfgs}

    def geo(nm, p):
        c = sc["centers"][cfgs[nm][0]]; d = p - c
        return float(np.rad2deg(np.arctan2(d[1], d[0]))), float(np.rad2deg(np.arctan2(d[2], np.hypot(d[0], d[1])))), float(np.linalg.norm(d))

    # ===== A1 单人 =====
    n = int((T_PRE + T_SP) * FS); s0 = int(T_PRE * FS)
    far = sp[(st := rng.integers(0, len(sp) - n)): st + n]
    ac = R.ac_noise(n, rng)
    Y_ac = conv(H["空调"], ac, n)
    Y_echo = {s: sum(conv(H[f"扬声器{s}{j}"], far, n) for j in range(2)) for s in P.SPEAKERS}
    Y_echo["下方晚"] = sum(conv(H[f"扬声器下方{j}"] - early_part(H[f"扬声器下方{j}"]), far, n) for j in range(2))
    for ti, p in enumerate(sc["people"]):
        on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
        seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + int(T_SP * FS)]
        tgt = np.zeros(n); tgt[s0:s0 + len(seg)] = seg
        Y_t = conv(H[f"人{ti}"], tgt, n); Y_te = conv(early_part(H[f"人{ti}"]), tgt, n)
        white = rng.normal(0, 1, Y_t.shape)
        for nm, (loc, form, pos3, el_d, _lab) in cfgs.items():
            ii, bk, g = idx[nm], banks[nm], mis[nm]
            az_t, el_t, dist = geo(nm, p)
            pr = pref[nm]
            comp = {"t": Y_t[ii], "te": Y_te[ii], "空调": Y_ac[ii] * np.sqrt(pr / R.band_power(Y_ac[ii], 0, n) / 10 ** 1.5),
                    "自噪声": white[: len(ii)] * np.sqrt(pr / 1e3)}
            for s in Y_echo:
                ye = Y_echo[s][ii]; comp[f"回声{s}"] = ye * np.sqrt(pr / R.band_power(ye, 0, n))
            comp = {k: B.apply_mis(v, g) for k, v in comp.items()}
            Z = {k: B.stft_b(v) for k, v in comp.items()}
            Z["tl"] = Z["t"] - Z["te"]
            nT = Z["t"].shape[2]; tfr = (np.arange(nT) * HOP + NFFT / 2) / FS
            fe = tfr >= T_PRE + T_DEC; fpre = tfr < T_PRE - 0.05
            row = {"seed": seed, "size": size, "layout": layout, "array": nm, "talker": ti, "az": round(az_t, 1), "el": round(el_t, 1), "dist": round(dist, 2),
                   "snr_in": round(float(10 * np.log10(R.band_power(comp["t"], s0, n) / pr)) + 15.0, 1)}
            ref = {}

            def score(bn, W, cn, nz):
                pt_o = B.pw(W, Z["t"][..., fe]).sum(); pn_o = B.pw(W, nz[..., fe]).sum()
                pt_i = np.mean(np.abs(Z["t"][..., fe]) ** 2); pn_i = np.mean(np.abs(nz[..., fe]) ** 2)
                pe_o = B.pw(W, Z["te"][..., fe]).sum(); pl_o = B.pw(W, Z["tl"][..., fe]).sum()
                pe_i = np.mean(np.abs(Z["te"][..., fe]) ** 2); pl_i = np.mean(np.abs(Z["tl"][..., fe]) ** 2)
                row[f"g[{bn}][{cn}]"] = round(float(10 * np.log10(pt_o / pn_o / (pt_i / pn_i))), 2)
                row[f"gER[{bn}][{cn}]"] = round(float(10 * np.log10(pe_o / (pn_o + pl_o) / (pe_i / (pn_i + pl_i)))), 2)
                if bn == "连续 · 理想":
                    ref[cn] = pe_o
                elif bn.startswith("MVDR"):
                    row[f"tle[{bn}][{cn}]"] = round(float(10 * np.log10(pe_o / ref[cn])), 2)

            for cn, cd in CONDS.items():
                if cd is None:
                    zec = 0 * Z["自噪声"]; xec = 0 * comp["自噪声"]
                else:
                    a_ = 10 ** (cd[1] / 20); zec = Z[f"回声{cd[0]}"] * a_; xec = comp[f"回声{cd[0]}"] * a_
                nz = Z["空调"] + Z["自噪声"] + zec
                Zmix = Z["t"] + nz
                mix_t = comp["t"] + comp["空调"] + comp["自噪声"] + xec
                score("连续 · 理想", bk.w(az_t, el_t) if form != "端射" else bk.w(0.0, el_d), cn, nz)
                score("不可转向", bk.w(0.0, el_d), cn, nz)
                if form == "端射":
                    score("MVDR · 实际", B.robust_mvdr(B.cov(Zmix[..., fpre]), steer3(pos3, 0.0, el_d), 0.0), cn, nz)
                    continue
                a_est, e_est = srps[nm].localize(mix_t, s0, s0 + int(T_DEC * FS))
                row[f"doa_err[{cn}]"] = round(float(metrics.angdiff(a_est, az_t)), 1)
                if form == "竖直":
                    row[f"el_err[{cn}]"] = round(abs(e_est - el_t), 1)
                el_c = e_est if form == "竖直" else el_d
                ctr = np.linspace(-SPAN, SPAN, 5)
                i_doa = int(np.argmin(np.abs(ctr - a_est)))
                score("离散5 · 测向", bk.w(ctr[i_doa], el_d), cn, nz)
                score("连续 · 测向", bk.w(a_est, el_c), cn, nz)
                score("MVDR · 实际", B.robust_mvdr(B.cov(Zmix[..., fpre]), steer3(pos3, a_est, el_c), 0.0), cn, nz)
            out["A1"].append(row)

    if a1only:
        return out
    # ===== A2 对话 A→B→A→B =====
    nA, nG = int(2.0 * FS), int(0.3 * FS)
    t_on = [T_PRE + k * (2.0 + 0.3) for k in range(4)]
    n2 = int((t_on[-1] + 2.0 + 0.2) * FS)
    far2 = np.resize(sp[(st := rng.integers(0, max(1, len(sp) - n2))):], n2)
    ac2 = R.ac_noise(n2, rng)
    Yac2 = conv(H["空调"], ac2, n2); Ye2 = sum(conv(H[f"扬声器下方{j}"], far2, n2) for j in range(2))
    azs_c = [geo("摄像头模组 · 6 麦水平环形 r5" if "摄像头模组 · 6 麦水平环形 r5" in cfgs else list(cfgs)[0], p)[0] for p in sc["people"]]
    pairs = [(i, j) for i in range(6) for j in range(6) if i < j and abs(azs_c[i] - azs_c[j]) >= 15]
    sel = [pairs[k] for k in rng.choice(len(pairs), min(2, len(pairs)), replace=False)] if pairs else []
    for (ia, ib) in sel:
        order = [ia, ib, ia, ib]
        xs = {ia: np.zeros(n2), ib: np.zeros(n2)}
        for k, who in enumerate(order):
            on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
            seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + nA]
            a0 = int(t_on[k] * FS); xs[who][a0:a0 + len(seg)] = seg
        Ys = {w: conv(H[f"人{w}"], xs[w], n2) for w in xs}
        Yse = {w: conv(early_part(H[f"人{w}"]), xs[w], n2) for w in xs}
        white = rng.normal(0, 1, Ys[ia].shape)
        for nm, (loc, form, pos3, el_d, _lab) in cfgs.items():
            if form == "端射":
                continue
            ii, bk, g = idx[nm], banks[nm], mis[nm]
            az_of = {w: geo(nm, sc["people"][w])[0] for w in xs}
            pr = pref[nm]
            comp = {"A": Ys[ia][ii], "B": Ys[ib][ii], "Ae": Yse[ia][ii], "Be": Yse[ib][ii],
                    "空调": Yac2[ii] * np.sqrt(pr / R.band_power(Yac2[ii], 0, n2) / 10 ** 1.5),
                    "回声": Ye2[ii] * np.sqrt(pr / R.band_power(Ye2[ii], 0, n2)), "自噪声": white[: len(ii)] * np.sqrt(pr / 1e3)}
            comp = {k: B.apply_mis(v, g) for k, v in comp.items()}
            Z = {k: B.stft_b(v) for k, v in comp.items()}
            for cond in ("无回声", "下方"):
                Zn = Z["空调"] + Z["自噪声"] + Z["回声"] * (cond != "无回声")
                Zmix = Z["A"] + Z["B"] + Zn
                mix_t = comp["A"] + comp["B"] + comp["空调"] + comp["自噪声"] + comp["回声"] * (cond != "无回声")
                nT = Zn.shape[2]; tfr = (np.arange(nT) * HOP + NFFT / 2) / FS
                nb = int(round(n2 / FS / BLK))
                seg_of = lambda t: next((k for k in range(4) if t_on[k] <= t < t_on[k] + 2.0), None)
                ctr = np.linspace(-SPAN, SPAN, 5)
                # 跟踪器状态
                trk = {"cur": None, "hist": []}                   # 单跟踪（研究 A）
                d2 = {"cur": None, "hist": [], "mem": []}         # 双跟踪 · 快切
                de = {"cur": None, "hist": [], "mem": [], "floor": {}, "cnt": 0, "cand": None}   # 双跟踪 · 能量
                hist = {k: [] for k in ("连续 · 测向", "离散5 · 测向", "双跟踪 · 快切", "双跟踪 · 能量")}

                def confirm(stt, q):
                    h = stt["hist"]; h.append(q); del h[:-3]
                    if len(h) == 3 and max(metrics.angdiff(h[i], h[j]) for i in range(3) for j in range(i + 1, 3)) <= 10:
                        med = float(np.median(h))
                        if stt["cur"] is None or metrics.angdiff(med, stt["cur"]) > 10:
                            return med
                    return None

                def remember(stt, a):
                    keep = [i for i, x in enumerate(stt["mem"]) if metrics.angdiff(x, a) > 10]
                    old = [i for i, x in enumerate(stt["mem"]) if metrics.angdiff(x, a) <= 10]
                    stt["mem"] = ([stt["mem"][i] for i in keep] + [a])[-2:]
                    if "floor" in stt:        # 底噪与记忆方向一一对应，随之重排（同一位说话人沿用原底噪）
                        fl = ([stt["floor"].get(i) for i in keep] + [stt["floor"].get(old[0]) if old else None])[-2:]
                        stt["floor"] = {k: v for k, v in enumerate(fl) if v is not None}

                for b in range(nb):
                    t_end = (b + 1) * BLK
                    a_now = seg_of(t_end - 1e-6) is not None
                    if a_now:
                        s1 = int(t_end * FS); s0_ = max(0, s1 - int(0.3 * FS))
                        q = srps[nm].localize(mix_t, s0_, s1)[0]
                        new = confirm(trk, q)
                        if new is not None:
                            trk["cur"] = new
                        # 双跟踪 · 快切
                        near = [x for x in d2["mem"] if metrics.angdiff(x, q) <= 12 and (d2["cur"] is None or metrics.angdiff(x, d2["cur"]) > 10)]
                        if near:
                            d2["cur"] = near[0]; d2["hist"] = []
                        else:
                            new2 = confirm(d2, q)
                            if new2 is not None:
                                d2["cur"] = new2; remember(d2, new2)
                        if d2["cur"] is not None and all(metrics.angdiff(x, d2["cur"]) > 10 for x in d2["mem"]):
                            remember(d2, d2["cur"])
                        # 双跟踪 · 能量
                        new3 = confirm(de, q)
                        if new3 is not None:
                            de["cur"] = new3; remember(de, new3); de["cnt"] = 0
                        elif len(de["mem"]) == 2 and all(k in de["floor"] for k in range(2)):
                            f3 = (tfr >= t_end - 0.2) & (tfr < t_end)
                            e = np.array([B.pw(bk.w(de["mem"][k], el_d), Zmix[..., f3]).mean() for k in range(2)])
                            fl = np.array([de["floor"][k] for k in range(2)])
                            sc_ = 10 * np.log10(np.maximum(e - fl, 1e-12) / fl)
                            kc = int(np.argmin([metrics.angdiff(x, de["cur"]) for x in de["mem"]])) if de["cur"] is not None else 0
                            ko = 1 - kc
                            if sc_[ko] > sc_[kc] + 1.0:
                                de["cur"] = de["mem"][ko]; de["hist"] = []
                    else:
                        trk["hist"] = []; d2["hist"] = []; de["hist"] = []
                        f3 = (tfr >= t_end - BLK) & (tfr < t_end)
                        if f3.any():
                            for k in range(len(de["mem"])):
                                e = B.pw(bk.w(de["mem"][k], el_d), Zmix[..., f3]).mean()
                                de["floor"][k] = e if k not in de["floor"] else 0.7 * de["floor"][k] + 0.3 * e
                    cur = trk["cur"] if trk["cur"] is not None else 0.0
                    hist["连续 · 测向"].append(cur)
                    hist["离散5 · 测向"].append(float(ctr[int(np.argmin(np.abs(ctr - cur)))]))
                    hist["双跟踪 · 快切"].append(d2["cur"] if d2["cur"] is not None else 0.0)
                    hist["双跟踪 · 能量"].append(de["cur"] if de["cur"] is not None else 0.0)
                blk_of = np.minimum((tfr / BLK).astype(int), nb - 1)
                row = {"seed": seed, "size": size, "layout": layout, "cond": cond, "array": nm, "azA": round(az_of[ia], 1), "azB": round(az_of[ib], 1)}
                for mth in ("理想", "不可转向") + tuple(hist):
                    if mth == "理想":
                        per = []
                        for t in tfr:
                            k = seg_of(t)
                            if k is None:                                    # 间隔里保持上一位
                                k = max([kk for kk in range(4) if t_on[kk] <= t] or [0])
                            per.append(az_of[order[k]])
                    elif mth == "不可转向":
                        per = [0.0] * len(tfr)
                    else:
                        per = [0.0 if bi == 0 else hist[mth][bi - 1] for bi in blk_of]
                    Wt = np.stack([bk.w(a, el_d) for a in per], 0)
                    for k in range(4):
                        w_ = order[k]; key = "A" if w_ == ia else "B"
                        for tag, (lo, hi) in (("0–0.5s", (0.0, 0.5)), ("0.5–2s", (0.5, 2.0))):
                            fr = (tfr >= t_on[k] + lo) & (tfr < t_on[k] + hi)
                            Zt, Zte = Z[key][..., fr], Z[key + "e"][..., fr]
                            Zo = Zn[..., fr] + Z["B" if key == "A" else "A"][..., fr]      # 另一位说话人的残响也算干扰
                            pe_o = B.pw(Wt[fr], Zte).sum(); pl_o = B.pw(Wt[fr], Zt - Zte).sum(); pn_o = B.pw(Wt[fr], Zo).sum()
                            pe_i = np.mean(np.abs(Zte) ** 2); pl_i = np.mean(np.abs(Zt - Zte) ** 2); pn_i = np.mean(np.abs(Zo) ** 2)
                            row[f"gER[{mth}][{k + 1}][{tag}]"] = round(float(10 * np.log10(pe_o / (pn_o + pl_o) / (pe_i / (pn_i + pl_i)))), 2)
                        if mth not in ("理想", "不可转向"):
                            okk = []
                            for bi in range(int(round(t_on[k] / BLK)), int(round((t_on[k] + 2.0) / BLK))):
                                a_ = hist[mth][bi]
                                okk.append(int(np.argmin(np.abs(ctr - a_))) == int(np.argmin(np.abs(ctr - az_of[w_]))) if mth.startswith("离散")
                                           else metrics.angdiff(a_, az_of[w_]) <= 10)
                            kf = next((j for j in range(len(okk)) if all(okk[j:j + 5])), None)
                            row[f"delay[{mth}][{k + 1}]"] = None if kf is None else round((kf + 1) * BLK, 1)
                out["A2"].append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rooms", type=int, default=20)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2028)
    ap.add_argument("--tag", default="")
    ap.add_argument("--layouts", default=",".join(LAYOUTS))
    ap.add_argument("--sizes", default=",".join(P.SIZES))
    ap.add_argument("--arrays", default="")
    ap.add_argument("--head", action="store_true")
    ap.add_argument("--az-span", type=float, default=90.0, help="测向搜索范围 ±span°（屏蔽两侧扬声器方向时用 75）")
    ap.add_argument("--a1only", action="store_true", help="只跑单人静态（A1）")
    a = ap.parse_args()
    arrs = a.arrays.split(",") if a.arrays else list(ARR)
    lays, sizes = a.layouts.split(","), a.sizes.split(",")
    jobs = [(a.seed * 1000 + 100 * LAYOUTS.index(lay) + 10 * list(P.SIZES).index(sz) * 0 + k + 50 * list(P.SIZES).index(sz), sz, lay, a.head, arrs, a.az_span, a.a1only)
            for lay in lays for sz in sizes for k in range(a.rooms)]
    t0 = time.time(); res = {"A1": [], "A2": [], "rooms": []}
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(run_room, jobs)):
            res["A1"] += r["A1"]; res["A2"] += r["A2"]; res["rooms"].append(r["room"])
            print(f"[{time.time() - t0:5.0f}s] 房间 {i + 1}/{len(jobs)}", flush=True)
    json.dump({"setup": {"rooms_per_size_layout": a.rooms, "layouts": lays, "sizes": sizes, "seed": a.seed, "head": a.head, "az_span": a.az_span, "a1only": a.a1only,
                         "arrays": {k: {"loc": ARR[k][0], "form": ARR[k][1], "el_design": ARR[k][3], "label": ARR[k][4]} for k in arrs},
                         "levels": "按屏前 2.5 m 参考说话人定标：空调带内 15 dB、回声残留 0 dB（另算 −10 dB）、自噪声 −30 dB",
                         "mismatch": B.MIS, "band_hz": P.BAND},
               **res}, open(os.path.join(ROOT, "out", f"scheme_review{a.tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("完成", len(res["A1"]), len(res["A2"]))


if __name__ == "__main__":
    main()
