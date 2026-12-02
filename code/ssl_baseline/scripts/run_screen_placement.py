# -*- coding: utf-8 -*-
"""会议中屏：麦克风摆放位置 × 数量 × 形态，扬声器位置，屏幕尺寸——测向与波束拾音的房间仿真（问题 ③）。

场景（每个房间随机；同一房间里所有摆放方案同时仿真，同一批说话人、声源、噪声，比较公平）：
  - 房间 5–9 m（进深）× 4–7 m × 2.7–3.2 m，RT60 0.3–0.6 s 均匀；前墙 x = 0，房间在 +x；
  - 中屏挂在前墙中间，屏幕前表面离墙 7 cm；尺寸 65 英寸（宽 1.45 m、高 0.82 m）或 86 英寸（1.91 × 1.07 m），下沿离地 0.85–0.95 m；
  - 6 人围坐会议桌（嘴高 1.15–1.3 m），与 run_meeting_eval.py 相同的座位生成；吊顶空调出风口 1 个；
  - 扬声器两种位置（各 2 个，同时播放远端语音）：屏幕下方两角 / 屏幕左右两侧中部。
麦克风方案（MIC_CONFIGS；坐标相对各自中心，x 朝房间、y 沿屏幕）：
  上边框居中（线阵沿屏幕）：2 麦 6 cm、4 麦 17.5 cm、6 麦 17.5 cm
  下边框居中（线阵沿屏幕）：同上
  上边框两端（分成两组，各在一角）：2 麦（每角 1 个）、4 麦（每角 2 个，间距 3.5 cm）、6 麦（每角 3 个）
  摄像头模组（上边框中间、伸出屏幕前）：4 麦小环 r5 cm、6 麦环形 r5 cm（水平放置）；2 麦端射 2.5 cm、4 麦端射 4.5 cm
测向（规划阶段一基线）：SRP-PHAT（300–4000 Hz），说话人开口后 0.5 s；两种条件：
  "空调"：空调噪声（带内信噪比 15 dB）+ 麦克风自噪声（30 dB）；"回声"：再加扬声器播放（回声消除后残留与人声同样响，0 dB）。
  端射阵列不能分辨左右，不做测向。
波束拾音（0.3–4 kHz，说话 1.5 s）：输出信噪比比单个麦克风提高多少（dB），对四类干扰分别算——空调、扬声器回声（下方 / 两侧）、另一位说话人、麦克风自噪声：
  可转向（按真实方位）：延迟求和 DS、稳健超指向 SD0（白噪声增益 ≥ 0 dB）；
  可转向（按 SRP-PHAT 测出的方位）：SD0；
  固定 5 个波束（±60° 均匀，取离说话人最近的一个）：SD0；
  自适应 MVDR（噪声协方差用真实的空调 + 回声 + 自噪声，作为上限）；端射阵列只有朝前一个固定波束。
波束按水平面设计（说话人比阵列低或高的仰角不补偿，这是实际做法），房间混响与前墙反射都在仿真里。
运行：python scripts/run_screen_placement.py --rooms 40 --workers 4
输出：out/screen_placement.json、out/screen_placement_rows.csv
"""
import argparse, csv, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import scipy.signal as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_meeting_eval as R
from ssl_baseline import metrics
from ssl_baseline.sim import make_room
from ssl_baseline.wake import WakeDOA, WakeDOAConfig
from ssl_baseline.doa import SRPConfig
import pyroomacoustics as pra

FS = 16000
C = 343.0
NFFT, HOP = 512, 256
BAND = (300.0, 4000.0)
FRONT = ((85.0, 275.0),)
SIZES = {"65 英寸": (1.45, 0.82), "86 英寸": (1.91, 1.07)}
SPEAKERS = ["下方", "两侧"]
T_PRE, T_SP = 0.6, 1.5                                               # 开口前静音段、说话长度（s）


def lin_y(n, ap):                                                    # 沿屏幕（y）
    return np.stack([np.zeros(n), (np.arange(n) - (n - 1) / 2) * ap / (n - 1), np.zeros(n)], 0)


def lin_x(n, ap):                                                    # 垂直于屏幕、朝房间（x）
    return np.stack([(np.arange(n) - (n - 1) / 2) * ap / (n - 1), np.zeros(n), np.zeros(n)], 0)


def ring(n, r, rot=0.0):
    t = np.deg2rad(rot + 360.0 * np.arange(n) / n)
    return np.stack([r * np.cos(t), r * np.sin(t), np.zeros(n)], 0)


def pair_ends(n_each, w):
    """上边框两端：每角 n_each 个，组内沿屏幕间距 3.5 cm；两组中心相距 w − 0.16 m。"""
    half = (w - 0.16) / 2
    g = (np.arange(n_each) - (n_each - 1) / 2) * 0.035
    y = np.r_[-half + g, half + g]
    return np.stack([np.zeros(2 * n_each), y, np.zeros(2 * n_each)], 0)


def mic_configs(w):
    """返回 {方案名: (位置类别, 形态, 3×M 相对坐标, 中心偏移函数名)}。"""
    return {
        "上边框 · 2 麦 6 cm": ("上边框", "侧射", lin_y(2, 0.06)),
        "上边框 · 4 麦线阵 17.5 cm": ("上边框", "侧射", lin_y(4, 0.175)),
        "上边框 · 6 麦线阵 17.5 cm": ("上边框", "侧射", lin_y(6, 0.175)),
        "下边框 · 2 麦 6 cm": ("下边框", "侧射", lin_y(2, 0.06)),
        "下边框 · 4 麦线阵 17.5 cm": ("下边框", "侧射", lin_y(4, 0.175)),
        "下边框 · 6 麦线阵 17.5 cm": ("下边框", "侧射", lin_y(6, 0.175)),
        "两端 · 2 麦": ("两端", "分布", pair_ends(1, w)),
        "两端 · 4 麦": ("两端", "分布", pair_ends(2, w)),
        "两端 · 6 麦": ("两端", "分布", pair_ends(3, w)),
        "摄像头模组 · 4 麦小环 r5 cm": ("摄像头模组", "环形", ring(4, 0.05, 45)),
        "摄像头模组 · 6 麦环形 r5 cm": ("摄像头模组", "环形", ring(6, 0.05)),
        "摄像头模组 · 2 麦端射 2.5 cm": ("摄像头模组", "端射", lin_x(2, 0.025)),
        "摄像头模组 · 4 麦端射 4.5 cm": ("摄像头模组", "端射", lin_x(4, 0.045)),
    }


def make_scene(rng, size):
    sw, sh = SIZES[size]
    while True:
        L, W, H = rng.uniform(5.0, 9.0), rng.uniform(4.0, 7.0), rng.uniform(2.7, 3.2)
        if W < sw + 1.0:
            continue
        yc = W / 2 + rng.uniform(-0.2, 0.2); zb = rng.uniform(0.85, 0.95); zt = zb + sh
        x0, x1 = rng.uniform(1.2, 1.8), L - rng.uniform(0.8, 1.5)
        if x1 - x0 < 2.0:
            continue
        seats = [(x, W / 2 + s * rng.uniform(0.8, 1.0)) for x in np.arange(x0 + 0.4, x1 - 0.2, 0.8) for s in (-1, 1)]
        seats.append((x1 + 0.5, W / 2))
        seats = [s for s in seats if 0.4 < s[1] < W - 0.4 and s[0] < L - 0.3]
        if len(seats) < 6:
            continue
        idx = rng.choice(len(seats), 6, replace=False)
        people = [np.array([seats[i][0] + rng.uniform(-0.1, 0.1), seats[i][1] + rng.uniform(-0.1, 0.1), rng.uniform(1.15, 1.3)]) for i in idx]
        centers = {"上边框": np.array([0.085, yc, zt + 0.015]), "下边框": np.array([0.085, yc, zb - 0.015]),
                   "两端": np.array([0.085, yc, zt + 0.015]), "摄像头模组": np.array([0.13, yc, zt + 0.04])}
        spk = {"下方": [np.array([0.09, yc + s * (sw / 2 - 0.15), zb - 0.06]) for s in (-1, 1)],
               "两侧": [np.array([0.09, yc + s * (sw / 2 + 0.06), zb + sh / 2]) for s in (-1, 1)]}
        vent = np.array([rng.uniform(1.5, L - 1.0), rng.uniform(0.6, W - 0.6), H - 0.05])
        return dict(dims=[L, W, H], rt60=float(rng.uniform(0.3, 0.6)), sw=sw, people=people, centers=centers, spk=spk, vent=vent, yc=yc)


def all_rirs(sc, cfgs):
    """一次性计算所有声源到所有方案全部麦克风的冲激响应。返回 {声源名: (总麦克风数 × 长度)}，以及各方案在总麦克风中的下标。"""
    blocks, idx, k = [], {}, 0
    for nm, (loc, form, rel) in cfgs.items():
        blocks.append(rel + sc["centers"][loc][:, None]); idx[nm] = np.arange(k, k + rel.shape[1]); k += rel.shape[1]
    mics = np.hstack(blocks)
    srcs = {f"人{i}": p for i, p in enumerate(sc["people"])}
    for s in SPEAKERS:
        for j, p in enumerate(sc["spk"][s]):
            srcs[f"扬声器{s}{j}"] = p
    srcs["空调"] = sc["vent"]
    try:
        room = make_room(sc["dims"], FS, sc["rt60"])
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
    except RuntimeError:                                              # 偶发数值问题：逐个声源用带重试的 rirs()
        out = {nm: R.rirs(sc["dims"], sc["rt60"], p, mics) for nm, p in srcs.items()}
    return out, idx, mics


# ---------------- 波束 ----------------
def freqs():
    return np.fft.rfftfreq(NFFT, 1 / FS)


def steer(pos3, az, f):
    u = np.array([np.cos(np.deg2rad(az)), np.sin(np.deg2rad(az)), 0.0])
    return np.exp(2j * np.pi * f[:, None] * (u @ pos3)[None, :] / C)          # F × M


def diffuse(pos3, f):
    d = np.linalg.norm(pos3.T[:, None] - pos3.T[None], axis=-1)
    return np.sinc(2 * f[:, None, None] * d[None] / C)                         # F × M × M


def sd0_weights(pos3, az, f, wng_min=0.0):
    """稳健超指向：(Γ + μI)⁻¹a / (aᴴ(Γ + μI)⁻¹a)，μ 用二分法取满足 WNG ≥ wng_min 的最小值（每个频点）。"""
    A = steer(pos3, az, f); G = diffuse(pos3, f); M = A.shape[1]
    W = np.zeros_like(A)
    lam, U = np.linalg.eigh(G)
    for k in range(len(f)):
        b = U[k].conj().T @ A[k]
        def w_of(mu):
            v = U[k] @ (b / (lam[k] + mu)); return v / (A[k].conj() @ v)
        def wng(w):
            return 10 * np.log10(np.abs(w.conj() @ A[k]) ** 2 / np.real(w.conj() @ w))
        if wng(w_of(1e-9)) >= wng_min:
            W[k] = w_of(1e-9); continue
        lo, hi = -9.0, 3.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if wng(w_of(10 ** mid)) >= wng_min: hi = mid
            else: lo = mid
        W[k] = w_of(10 ** hi)
    return W


def ds_weights(pos3, az, f):
    A = steer(pos3, az, f); return A / A.shape[1]


def stft_mc(x):
    _, _, Z = sps.stft(x, FS, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None, padded=False)
    return Z                                                                   # M × F × T


def beam_power(W, Z, band):
    y = np.einsum("fm,mft->ft", W.conj(), Z)
    return float(np.mean(np.abs(y[band]) ** 2))


def in_power(Z, band):
    return float(np.mean(np.abs(Z[:, band]) ** 2))


# ---------------- 单个房间 ----------------
def run_room(args):
    seed, size = args
    rng = np.random.default_rng(seed)
    sp, en = R.load("speech_zh.wav"), R.load("tv_en.wav")
    sc = make_scene(rng, size)
    cfgs = mic_configs(sc["sw"])
    H, idx, mics_abs = all_rirs(sc, cfgs)
    n = int((T_PRE + T_SP) * FS); s0 = int(T_PRE * FS)
    f = freqs(); band = (f >= BAND[0]) & (f <= BAND[1])
    conv = lambda h, s: np.stack([sps.fftconvolve(s, hm)[:n] for hm in h], 0)
    far = np.zeros(n); st = rng.integers(0, len(sp) - n); far[:] = sp[st:st + n]
    ac = R.ac_noise(n, rng)
    Y_ac = conv(H["空调"], ac)
    Y_echo = {s: sum(conv(H[f"扬声器{s}{j}"], far) for j in range(2)) for s in SPEAKERS}
    rows = []
    azs = [float(np.rad2deg(np.arctan2(p[1] - sc["yc"], p[0] - 0.1))) for p in sc["people"]]
    for ti, p in enumerate(sc["people"]):
        on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
        seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + int(T_SP * FS)]
        tgt = np.zeros(n); tgt[s0:s0 + len(seg)] = seg
        Y_t = conv(H[f"人{ti}"], tgt)
        cand = [j for j in range(6) if j != ti and abs(azs[j] - azs[ti]) >= 30] or [j for j in range(6) if j != ti]
        ji = cand[rng.integers(len(cand))]
        st2 = rng.integers(0, len(en) - n); Y_int = conv(H[f"人{ji}"], en[st2:st2 + n])
        white = rng.normal(0, 1, Y_t.shape)
        for nm, (loc, form, rel) in cfgs.items():
            ii = idx[nm]; c = sc["centers"][loc]
            pos3 = rel                                                  # 相对中心的坐标（波束与测向用）
            az_true = float(np.rad2deg(np.arctan2(p[1] - c[1], p[0] - c[0])))
            el_true = float(np.rad2deg(np.arctan2(p[2] - c[2], np.hypot(p[0] - c[0], p[1] - c[1]))))
            yt, ya, yi = Y_t[ii], Y_ac[ii], Y_int[ii]
            ye = {s: Y_echo[s][ii] for s in SPEAKERS}
            pt = R.band_power(yt, s0, n)
            g_ac = np.sqrt(pt / R.band_power(ya, s0, n) / 10 ** 1.5)                     # 空调：带内信噪比 15 dB
            g_w = np.sqrt(np.mean(yt[:, s0:] ** 2) / 1e3)                               # 自噪声：30 dB
            g_e = {s: np.sqrt(pt / R.band_power(ye[s], s0, n)) for s in SPEAKERS}       # 回声残留：0 dB
            row = {"seed": seed, "size": size, "rt60": round(sc["rt60"], 2), "config": nm, "loc": loc, "form": form, "M": len(ii),
                   "talker": ti, "az": round(az_true, 1), "el": round(el_true, 1), "dist": round(float(np.linalg.norm(p - c)), 2)}
            # 测向（SRP-PHAT，开口后 0.5 s）
            az_est = None
            if form != "端射":
                est = WakeDOA(pos3[:2], FS, WakeDOAConfig(method="srp_sub", bg_subtract=False, onset=False, pad_pre=0.0, pad_post=0.0,
                                                           exclude=FRONT, srp=SRPConfig(fmin=BAND[0], fmax=BAND[1])))
                base = yt + ya * g_ac + white[: len(ii)] * g_w
                for cond, x in [("空调", base)] + [(f"回声{s}", base + ye[s] * g_e[s]) for s in SPEAKERS]:
                    a = (est.localize(x, s0, s0 + int(0.5 * FS)).az + 180) % 360 - 180
                    row[f"doa_err_{cond}"] = round(float(metrics.angdiff(a, az_true)), 1)
                    if cond == "空调":
                        az_est = a
            # 波束拾音
            Zt = stft_mc(yt[:, s0:]); Za = stft_mc(ya[:, s0:]); Zi = stft_mc(yi[:, s0:]); Zw = stft_mc(white[: len(ii), s0:])
            Ze = {s: stft_mc(ye[s][:, s0:]) for s in SPEAKERS}
            pin = {"空调": in_power(Za, band), "人": in_power(Zi, band), "自噪声": in_power(Zw, band), **{f"回声{s}": in_power(Ze[s], band) for s in SPEAKERS}}
            pin_t = in_power(Zt, band)
            beams = {}
            if form == "端射":
                beams["固定朝前 DS"] = ds_weights(pos3, 0.0, f); beams["固定朝前 SD0"] = sd0_weights(pos3, 0.0, f)
                mv_az = 0.0
            else:
                beams["可转向 DS"] = ds_weights(pos3, az_true, f)
                beams["可转向 SD0"] = sd0_weights(pos3, az_true, f)
                beams["测向转向 SD0"] = sd0_weights(pos3, az_est, f)
                ctr = np.linspace(-60, 60, 5); beams["固定5 SD0"] = sd0_weights(pos3, float(ctr[np.argmin(np.abs(ctr - az_true))]), f)
                mv_az = az_true
            for s in SPEAKERS:                                                          # 自适应 MVDR：噪声协方差 = 空调 + 回声 + 自噪声（真实）
                Zn = Za * g_ac + Ze[s] * g_e[s] + Zw * g_w
                Rn = np.einsum("mft,nft->fmn", Zn, Zn.conj()) / Zn.shape[2]
                Rn = Rn + 1e-3 * np.trace(Rn, axis1=1, axis2=2)[:, None, None].real / len(ii) * np.eye(len(ii))[None]
                A = steer(pos3, mv_az, f); Wm = np.zeros_like(A)
                for k in range(len(f)):
                    v = np.linalg.solve(Rn[k], A[k]); Wm[k] = v / (A[k].conj() @ v)
                beams[f"MVDR（回声{s}）"] = Wm
            for bn, Wb in beams.items():
                pt_o = beam_power(Wb, Zt, band)
                for k_, Zx in (("空调", Za), ("人", Zi), ("自噪声", Zw), *((f"回声{s}", Ze[s]) for s in SPEAKERS)):
                    row[f"g[{bn}][{k_}]"] = round(10 * np.log10(pt_o / beam_power(Wb, Zx, band)) - 10 * np.log10(pin_t / pin[k_]), 2)
                for s in SPEAKERS:                                                      # 合并噪声（空调 15 dB + 回声 0 dB + 自噪声 30 dB）
                    Zn = Za * g_ac + Ze[s] * g_e[s] + Zw * g_w
                    row[f"g[{bn}][合计{s}]"] = round(10 * np.log10(pt_o / beam_power(Wb, Zn, band)) - 10 * np.log10(pin_t / in_power(Zn, band)), 2)
            rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rooms", type=int, default=40, help="每种屏幕尺寸的房间数")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    jobs = [(a.seed * 1000 + k, size) for size in SIZES for k in range(a.rooms)]
    t0 = time.time(); rows = []
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(run_room, jobs)):
            rows += r
            print(f"[{time.time() - t0:5.0f}s] 房间 {i + 1}/{len(jobs)}", flush=True)
    out = os.path.join(ROOT, "out")
    keys = sorted({k for r in rows for k in r}, key=lambda k: (not k[0].isalpha(), k))
    with open(os.path.join(out, f"screen_placement_rows{a.tag}.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    json.dump({"setup": {"rooms_per_size": a.rooms, "seed": a.seed, "sizes": SIZES, "speakers": SPEAKERS, "band_hz": BAND,
                         "levels": "空调带内 SNR 15 dB；回声残留 0 dB；自噪声 30 dB；说话 1.5 s；测向开口后 0.5 s"},
               "rows": rows}, open(os.path.join(out, f"screen_placement{a.tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("完成", len(rows), "行")


if __name__ == "__main__":
    main()
