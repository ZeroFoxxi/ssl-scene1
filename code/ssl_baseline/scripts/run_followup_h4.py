# -*- coding: utf-8 -*-
"""会议中屏：研究 H4——“逐频点最小输出功率选择”能否分开同时说话的两人。

起因：研究 H1 显示 5 cm 小环在混响会议室里，线性波束（固定 / MVDR）对另一人只能压 1–4 dB；
IWAENC 2026 用“一组对准目标的差分波束 + 每个频点选输出功率最小的一个”在两干扰人、混响 0.3 s 下 SIR 5.4 → 18.4 dB。
这里在研究 H1 的同一批房间与样本上（同一随机种子、同样的随机数调用顺序）测这种选择。

候选波束组（全部对目标方位无失真）：SD0（稳健超指向，白噪声增益 ≥ 0 dB）+ LCMV（目标 1、θt ± φ 处为 0，
φ ∈ {20, 30, 45, 60, 90, 120, 180}°，扩散场 + 对角加载，白噪声增益 ≥ 0 dB），共 14 个。
选择：
  逐时频点        每个 (频点, 帧) 选 |wᴴx|² 最小的候选
  逐频点 · 平滑   输出功率按时间一阶平滑（时间常数 0.1 s）后再选
指向：真实方位 / GEVD-MUSIC 测向（与 H1 相同）。
选择由混合信号决定，定下后对目标、干扰、噪声各分量分别套用同样的权重（与时频掩码的评估方法相同）。

指标：gi / g（同 H1）；tle（目标早期语音输出功率，相对 SD0 指向真实方位）；
td（目标失真：输出的目标分量与“SD0 指向真实方位”输出的目标分量之差的能量，相对后者，dB，越低越好）。
对照（同一样本）：固定 5 · 理想、MVDR · 开口前。

运行：OMP_NUM_THREADS=1 python scripts/run_followup_h4.py --rooms 30 --workers 4
消声 / 低混响对照：... --rt60 0 --tag _anechoic；--rt60 0.3 --tag _rt03（房间几何、座位、信号与主实验相同）
输出：out/followup_h4{tag}.json
"""
import argparse, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import scipy.signal as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_meeting_eval as R
import run_screen_placement as P
import run_beam_steering as B
import run_followup_h as H
from ssl_baseline import metrics

FS, HOP = P.FS, P.HOP
PHIS = (20, 30, 45, 60, 90, 120, 180)
TAU = 0.1


def candidates(pos3, az, G):
    """K × Fb × M：SD0 + 各零点方向的 LCMV，全部对 az 无失准。"""
    At = B.steer(pos3, az)
    ws = [B.robust_mvdr(G, At, 0.0)]
    for ph in PHIS:
        for sgn in ((1,) if ph == 180 else (1, -1)):
            ws.append(H.lcmv_null(G, At, B.steer(pos3, az + sgn * ph), 0.0))
    return np.stack(ws, 0)


def select(Wc, Zmix, smooth):
    """返回每个 (频点, 帧) 选中的候选序号 Fb × T。"""
    Y = np.abs(np.einsum("kfm,mft->kft", Wc.conj(), Zmix)) ** 2
    if smooth:
        a = np.exp(-HOP / FS / TAU)
        Y = sps.lfilter([1 - a], [1, -a], Y, axis=2)
    return np.argmin(Y, 0)


def apply_sel(Wc, sel, Z):
    """按选择对某个分量求输出：Fb × T。"""
    Yk = np.einsum("kfm,mft->kft", Wc.conj(), Z)
    return np.take_along_axis(Yk, sel[None], 0)[0]


def run_room(args):
    seed, size, layout, rt_over = args
    rng = np.random.default_rng(seed)
    sp, en = R.load("speech_zh.wav"), R.load("tv_en.wav")
    sc = P.make_scene(rng, size) if layout == "长桌" else B.make_small(rng, size)
    if rt_over is not None:
        sc["rt60"] = rt_over                                       # 对照：0 = 无反射（消声）；房间几何与座位不变
    cfgs_all = P.mic_configs(sc["sw"])
    cfgs = {k: cfgs_all[k] for k in H.H1_ARRAYS}
    Hr, idx, _ = P.all_rirs(sc, cfgs)
    conv = lambda h, s, n: np.stack([sps.fftconvolve(s, hm)[:n] for hm in h], 0)
    banks = {nm: B.Bank(cfgs[nm][2]) for nm in cfgs}
    mis = {nm: B.mismatch(rng, len(idx[nm])) for nm in cfgs}
    n = int((H.T_PRE + H.T_SP) * FS); s0 = int(H.T_PRE * FS)
    tfr = (np.arange(1 + (n - P.NFFT) // HOP) * HOP + P.NFFT / 2) / FS
    fe = tfr >= H.T_PRE + H.T_DEC; fpre = tfr < H.T_PRE - 0.05
    gevd = {nm: H.WakeDOA(cfgs[nm][2][:2], FS, H.WakeDOAConfig(method="gevd_music", pad_pre=0.0, pad_post=0.0, bg_len=1.0, bg_gap=0.05,
                                                                exclude=P.FRONT, srp=H.SRPConfig(fmin=P.BAND[0], fmax=P.BAND[1]))) for nm in cfgs}
    Gd = {nm: P.diffuse(cfgs[nm][2], B.FB) for nm in cfgs}
    ac = R.ac_noise(n, rng)
    far = sp[(st := rng.integers(0, len(sp) - n)): st + n]
    rows = []
    for ti, p in enumerate(sc["people"]):
        on = R.SPEECH_ONSETS[rng.integers(len(R.SPEECH_ONSETS))]
        seg = sp[int((on - 0.02) * FS): int((on - 0.02) * FS) + int(H.T_SP * FS)]
        tgt = np.zeros(n); tgt[s0:s0 + len(seg)] = seg
        Y_t, Y_te = conv(Hr[f"人{ti}"], tgt, n), conv(H.early_rir(Hr[f"人{ti}"]), tgt, n)
        others = [j for j in range(6) if j != ti]
        jis = [others[k] for k in rng.choice(len(others), 2, replace=False)]
        Y_int = {ji: conv(Hr[f"人{ji}"], en[(st2 := rng.integers(0, len(en) - n)): st2 + n], n) for ji in jis}
        Y_ac = conv(Hr["空调"], ac, n)
        white = rng.normal(0, 1, (6, n))
        for nm, (loc, form, pos3) in cfgs.items():
            ii, c, bk, g = idx[nm], sc["centers"][loc], banks[nm], mis[nm]
            az_t = float(np.rad2deg(np.arctan2(p[1] - c[1], p[0] - c[0])))
            yt = Y_t[ii]; pt = R.band_power(yt, s0, n)
            base = {"t": yt, "te": Y_te[ii], "空调": Y_ac[ii] * np.sqrt(pt / R.band_power(Y_ac[ii], s0, n) / 10 ** 1.5),
                    "自噪声": white[: len(ii)] * np.sqrt(np.mean(yt[:, s0:] ** 2) / 1e3)}
            base = {k: B.apply_mis(v, g) for k, v in base.items()}
            Zb = {k: B.stft_b(v) for k, v in base.items()}
            ref_w = bk.w(az_t)
            yref_t = np.einsum("fm,mft->ft", ref_w.conj(), Zb["t"])[:, fe]
            Wc_true = candidates(pos3, az_t, Gd[nm])
            for ji in jis:
                q = sc["people"][ji]
                az_i = float(np.rad2deg(np.arctan2(q[1] - c[1], q[0] - c[0])))
                yi = Y_int[ji][ii]; yi = yi * np.sqrt(pt / R.band_power(yi, s0, n))
                Z = dict(Zb); Z["人"] = B.stft_b(B.apply_mis(yi, g))
                mix = base["t"] + B.apply_mis(yi, g) + base["空调"] + base["自噪声"]
                a_g = float(B.wrap(gevd[nm].localize(mix, s0, s0 + int(H.T_DEC * FS)).az))
                row = {"seed": seed, "size": size, "layout": layout, "array": nm, "talker": ti, "interf": ji, "az": round(az_t, 1),
                       "az_i": round(az_i, 1), "sep": round(abs(az_t - az_i), 1), "err_gevd": round(float(metrics.angdiff(a_g, az_t)), 1)}
                Zmix = Z["t"] + Z["人"] + Z["空调"] + Z["自噪声"]
                Zn_all = Z["人"] + Z["空调"] + Z["自噪声"]
                pin_t = np.mean(np.abs(Z["t"][..., fe]) ** 2)
                pin = {"人": np.mean(np.abs(Z["人"][..., fe]) ** 2), "合计": np.mean(np.abs(Zn_all[..., fe]) ** 2)}
                pref_te = np.sum(np.abs(np.einsum("fm,mft->ft", ref_w.conj(), Z["te"][..., fe])) ** 2)

                def record(bn, out_t, out_te, out_i, out_n):
                    pt_o = np.sum(np.abs(out_t) ** 2)
                    row[f"g[{bn}][人]"] = round(float(10 * np.log10(pt_o / np.sum(np.abs(out_i) ** 2)) - 10 * np.log10(pin_t / pin["人"])), 2)
                    row[f"g[{bn}][合计]"] = round(float(10 * np.log10(pt_o / np.sum(np.abs(out_n) ** 2)) - 10 * np.log10(pin_t / pin["合计"])), 2)
                    row[f"tle[{bn}]"] = round(float(10 * np.log10(np.sum(np.abs(out_te) ** 2) / pref_te)), 2)
                    row[f"td[{bn}]"] = round(float(10 * np.log10(np.sum(np.abs(out_t - yref_t) ** 2) / np.sum(np.abs(yref_t) ** 2))), 2)

                def lin(bn, W):
                    o = lambda z: np.einsum("fm,mft->ft", W.conj(), z[..., fe])
                    record(bn, o(Z["t"]), o(Z["te"]), o(Z["人"]), o(Zn_all))

                pick = float(H.CTR5[np.argmin(np.abs(H.CTR5 - az_t))])
                lin("固定5 · 理想", bk.w(pick))
                lin("MVDR · 开口前", B.robust_mvdr(B.cov(Zmix[..., fpre]), B.steer(pos3, az_t), 0.0))
                Wc_g = candidates(pos3, a_g, Gd[nm])
                for tag, Wc in (("真实", Wc_true), ("GEVD", Wc_g)):
                    for smooth, sn in ((False, "逐时频点"), (True, "逐频点平滑")):
                        sel = select(Wc, Zmix, smooth)[:, fe]
                        o = lambda z: apply_sel(Wc, sel, z[..., fe])
                        record(f"最小功率选择 · {sn} · {tag}", o(Z["t"]), o(Z["te"]), o(Z["人"]), o(Zn_all))
                        if tag == "真实" and not smooth:
                            row["选中SD0比例"] = round(float(np.mean(sel == 0)), 3)
                rows.append(row)
            if nm == H.RING6:                                       # 与研究 H 的随机数调用顺序保持一致（H3 的扩散噪声）
                B.diffuse_z(pos3, g, Zb["t"].shape[2], rng)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rooms", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--tag", default="")
    ap.add_argument("--rt60", type=float, default=None, help="对照用：所有房间改用这个 RT60（0 = 消声）")
    a = ap.parse_args()
    jobs = [(a.seed * 1000 + 100 * B.LAYOUTS.index(lay) + k, size, lay, a.rt60) for lay in B.LAYOUTS for size in P.SIZES for k in range(a.rooms)]
    t0 = time.time(); res = []
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(run_room, jobs)):
            res += r
            print(f"[{time.time() - t0:5.0f}s] 房间 {i + 1}/{len(jobs)}", flush=True)
    json.dump({"setup": {"rooms_per_size_layout": a.rooms, "seed": a.seed, "rt60_override": a.rt60, "phis": PHIS, "tau_s": TAU,
                         "说明": "候选 = SD0 + LCMV 零点 θt±φ；选择按混合信号定，各分量套用同一选择"}, "H4": res},
              open(os.path.join(ROOT, "out", f"followup_h4{a.tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("完成", len(res))


if __name__ == "__main__":
    main()
