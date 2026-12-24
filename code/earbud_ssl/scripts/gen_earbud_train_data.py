# -*- coding: utf-8 -*-
"""耳机双耳定位小网络第一版：生成训练 / 验证 / 测试特征（刚性球头部模型，两耳 4 麦）。

场景（与算法选型 run_algo_selection.py 同一套仿真：刚性球头部模型直达声 + 扩散混响尾 + 扩散噪声）：
  - 目标说话人开口前不说话；唇动给出开口时刻（±0.1 s 误差）；网络取开口前 0.5 s + 开口后 0.5 s。
  - 训练 / 验证【设计】：目标在 360° 任意方位、0.8–2.5 m；0–2 个干扰说话人（任意方位、与目标相隔 ≥ 20°、1–3.5 m，
    全程说话，SIR 0–10 dB）；RT60 0.2–0.9 s，DRR −4–4 dB，SNR 0–20 dB。
  - 测试：与算法选型相同的 4 个条件 S1–S4（目标在前方 ±60°、1–2 m），每条件 N 个；
    同一批样本上同时算 GEVD-MUSIC 5° 网格（纯声学）和 GEVD-MUSIC 5° + 视觉软融合，作同口径对比。
  - 开发集 dev：条件与测试集相同、说话人与验证集相同，只用来调"网络 + 唇动"的融合权重。
  - 人声：LibriSpeech dev-clean（40 人）训练；test-clean 前 20 人验证、后 20 人测试（说话人不重叠）。
用法：python scripts/gen_earbud_train_data.py --n-train 10000 --n-val 1000 --n-test 200
输出：work/feat/{train,val,test}.npy（float16 特征）与 .npz（标签、条件、基线结果）
"""
import argparse, glob, json, os, sys, time
from multiprocessing import Pool
import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from earbud_ssl.sphere import sphere_tf, earbud_mics, azimuth_points, fibonacci_sphere
from earbud_ssl.sim import stft, ltas, render_source, diffuse_noise, highpass, NFFT, HOP
from earbud_ssl import methods as M
from earbud_ssl.nn_doa_bin import features_stft, N_PRE, N_POST, wrap180
from run_algo_selection import CONDS, VIS, SOFT, lip_score, place

FS = 16000
WORK = os.path.join(ROOT, "work")
LIBRI = os.path.join(ROOT, "..", "ssl_baseline", "work", "librispeech", "LibriSpeech")
PRE_S = 0.7                      # 信号里目标开口前的长度（≥ 0.5 s + 开口误差）
N_TOT = int(1.3 * FS)
SEED = {"train": 100_000, "val": 200_000, "test": 300_000, "dev": 400_000}
_C = {}


def load_split(split):
    sub = "dev-clean" if split == "train" else "test-clean"      # dev（调融合权重）用验证集的 20 人
    spks = sorted(os.listdir(os.path.join(LIBRI, sub)))
    if split in ("val", "dev"):
        spks = spks[:20]
    elif split == "test":
        spks = spks[20:]
    utts = []
    for s in spks:
        for f in sorted(glob.glob(os.path.join(LIBRI, sub, s, "*", "*.flac"))):
            x, fs = sf.read(f, dtype="float32")
            assert fs == FS
            if len(x) < 2 * FS:
                continue
            x = highpass(x.astype(float), FS)
            utts.append(x / (np.sqrt(np.mean(x ** 2)) + 1e-9))
    return spks, utts


def pick(utts, n, rng):
    while True:
        x = utts[rng.integers(len(utts))]
        if len(x) < n:
            continue
        s = rng.integers(0, len(x) - n + 1)
        seg = x[s:s + n]
        fr = seg[: n // 512 * 512].reshape(-1, 512)
        e = 10 * np.log10(np.mean(fr ** 2, 1) + 1e-12)
        if np.mean(e > e.max() - 30) > 0.5:
            return seg


def _init(split, fv=1, jit=None):
    freqs = np.fft.rfftfreq(NFFT, 1 / FS)
    mics = earbud_mics()
    spks, utts = load_split(split)
    grid5 = np.arange(-180, 180, 5.0)
    # 开口时刻误差：默认 ±0.1 s（与 v1–v4 完全相同）；给 --onset-jitter 时信号加长到 2.1 s（开口前 1.1 s），各误差水平共用同一批声音、只改开口时刻
    pre, ntot, j = (PRE_S, N_TOT, 0.1) if jit is None else (1.1, int(2.1 * FS), float(jit))
    _C.update(pre=pre, ntot=ntot, jit=j)
    _C.update(split=split, fv=fv, freqs=freqs, mics=mics, utts=utts, spks=spks,
              H_diff=sphere_tf(fibonacci_sphere(32, 2.0), mics, freqs), psd=ltas(np.concatenate(utts[:200]), FS),
              fmask=(freqs >= 200) & (freqs <= 7000), grid5=grid5, Hgrid5=sphere_tf(azimuth_points(grid5, 1.5), mics, freqs))


def draw_cond(rng, split, idx):
    if split in ("test", "dev"):
        names = list(CONDS)
        name = names[idx % len(names)]
        rt60, drr, snr, n_int, sir = CONDS[name]
        return dict(cond=names.index(name), rt60=rt60, drr=drr, snr=snr, n_int=n_int, sirs=[sir] * n_int,
                    az_t=rng.uniform(-60, 60), d_t=rng.uniform(1.0, 2.0), d_i=(1.5, 3.0))
    n_int = int(rng.choice([0, 1, 2], p=[0.3, 0.35, 0.35]))
    return dict(cond=-1, rt60=rng.uniform(0.2, 0.9), drr=rng.uniform(-4, 4), snr=rng.uniform(0, 20), n_int=n_int,
                sirs=list(rng.uniform(0, 10, n_int)), az_t=rng.uniform(-180, 180), d_t=rng.uniform(0.8, 2.5), d_i=(1.0, 3.5))


def make_one(idx):
    split = _C["split"]
    if split == "train" and idx >= 100_000:
        raise ValueError("训练样本编号不能超过 10 万（会与验证集种子重复）")
    rng = np.random.default_rng(SEED[split] + idx)      # 训练集追加样本时 idx 接着往后编，种子不重复
    c = draw_cond(rng, split, idx)
    freqs, mics, H_diff, utts = _C["freqs"], _C["mics"], _C["H_diff"], _C["utts"]
    pre, ntot = _C["pre"], _C["ntot"]
    n_pre = int(pre * FS)
    sig_t = np.zeros(ntot); sig_t[n_pre:] = pick(utts, ntot - n_pre, rng)
    S_t = stft(sig_t)
    H_t = sphere_tf(azimuth_points([c["az_t"]], c["d_t"]), mics, freqs)[0]
    tgt = render_source(S_t, H_t, H_diff, rng, c["rt60"], c["drr"])
    act = np.abs(S_t).sum(0) > 0
    p_dir = np.mean(np.abs(H_t[:, :, None] * S_t[None])[:, :, act] ** 2)
    y = tgt.copy()
    az_i = place(rng, c["n_int"], [c["az_t"]])
    for a, sir in zip(az_i, c["sirs"]):
        d_i = rng.uniform(*c["d_i"])
        S_i = stft(pick(utts, ntot, rng))
        H_i = sphere_tf(azimuth_points([a], d_i), mics, freqs)[0]
        p_i = np.mean(np.abs(H_i[:, :, None] * S_i[None]) ** 2)
        S_i = S_i * np.sqrt(p_dir / p_i * 10 ** (-sir / 10))
        y += render_source(S_i, H_i, H_diff, rng, c["rt60"], c["drr"] - 20 * np.log10(d_i / c["d_t"]))
    noise = diffuse_noise(H_diff, y.shape[2], rng, _C["psd"])
    p_s = np.mean(np.abs(tgt[:, :, act]) ** 2)
    y += noise * np.sqrt(p_s / np.mean(np.abs(noise) ** 2) * 10 ** (-c["snr"] / 10))

    on_err = rng.uniform(-1.0, 1.0) * _C["jit"]                       # 给出的开口时刻相对真实开口的误差（s），默认 ±0.1 s（唇动）
    k_on = int(round((pre + on_err) * FS / HOP))
    win = y[:, :, k_on - N_PRE: k_on + N_POST]
    feat = features_stft(win, version=_C.get("fv", 1)).astype(np.float16)
    out = dict(az=float(c["az_t"]), on_err=float(on_err), cond=c["cond"], n_int=c["n_int"], rt60=c["rt60"], snr=c["snr"],
               az_i0=az_i[0] if len(az_i) > 0 else np.nan, az_i1=az_i[1] if len(az_i) > 1 else np.nan)
    if split in ("test", "dev"):                                         # 同一样本上的 GEVD-MUSIC 基线（与网络同一窗口）
        fm, G5, Hg5 = _C["fmask"], _C["grid5"], _C["Hgrid5"]
        Yd = y[:, :, k_on: k_on + N_POST]
        Yb = y[:, :, k_on - N_PRE: k_on - int(0.15 * FS / HOP)]
        e = M.frame_energy_db(Yd, fm)
        spec = M.music(M.covariance(Yd, fm, M.onset_weights(e, e.max() - 30)), Hg5, fm,
                       M.covariance(Yb, fm, np.ones(Yb.shape[2])))
        faces = []
        bystander = place(rng, 1, [c["az_t"]] + az_i, -60, 60)[0]
        for a, speaking in [(c["az_t"], True)] + [(a, True) for a in az_i] + [(bystander, False)]:
            if abs(a) <= VIS["fov"] and rng.random() < VIS["p_detect"]:
                faces.append((a + rng.normal(0, VIS["az_sigma"]), lip_score(rng, speaking)))
        ff = np.full((5, 2), np.nan)
        ff[:len(faces)] = np.array(faces).reshape(-1, 2)                 # 人脸（方位、唇动分数），给网络 + 唇动融合用
        out["faces"] = ff; out["gevd5_spec"] = spec.astype(np.float32)
        out["gevd5"] = float(M.peak(spec, G5, 5.0))
        out["gevd5_soft"] = float(M.fuse_soft(spec, G5, faces, **SOFT))
    return idx, feat, out


def build(split, n, workers, fv=1, out="feat", offset=0, jit=None):
    os.makedirs(os.path.join(WORK, out), exist_ok=True)
    tag = split if offset == 0 else f"{split}_{offset}"
    path = os.path.join(WORK, out, f"{tag}.npy")
    t0 = time.time()
    with Pool(workers, initializer=_init, initargs=(split, fv, jit)) as p:
        mm, meta = None, []
        for k, (idx, feat, o) in enumerate(p.imap_unordered(make_one, range(offset, offset + n), chunksize=8)):
            if mm is None:
                mm = np.lib.format.open_memmap(path, mode="w+", dtype=np.float16, shape=(n,) + feat.shape)
            mm[idx - offset] = feat; meta.append((idx, o))
            if (k + 1) % 500 == 0:
                print(f"[{split}] {k + 1}/{n} {time.time() - t0:.0f}s", flush=True)
        mm.flush()
    meta = [o for _, o in sorted(meta, key=lambda t: t[0])]
    keys = meta[0].keys()
    np.savez(os.path.join(WORK, out, f"{tag}_meta.npz"), **{k: np.array([o[k] for o in meta]) for k in keys})
    print(f"[{split}] 完成 {n} 个，{time.time() - t0:.0f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-train", type=int, default=10000)
    ap.add_argument("--n-val", type=int, default=1000)
    ap.add_argument("--n-test", type=int, default=200, help="每个条件的测试样本数")
    ap.add_argument("--n-dev", type=int, default=200, help="调融合权重用的开发集：每个条件的样本数（条件同测试集，说话人同验证集）")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--splits", default="test,val,train")
    ap.add_argument("--fv", type=int, default=1, help="特征版本：1 = 14 通道；2 = 再加开口增量通道；3 = 再加减背景相位差 12 通道")
    ap.add_argument("--out", default="feat", help="work/ 下的输出目录")
    ap.add_argument("--onset-jitter", type=float, default=None, help="开口时刻误差范围（±s）；不给时为 ±0.1 s 且信号长度与 v1–v4 相同")
    ap.add_argument("--offset", type=int, default=0, help="训练集追加样本：从第 offset 个样本编号开始（文件名带 _offset）")
    a = ap.parse_args()
    n = {"train": a.n_train, "val": a.n_val, "test": a.n_test * len(CONDS), "dev": a.n_dev * len(CONDS)}
    for s in a.splits.split(","):
        build(s, n[s], a.workers, a.fv, a.out, a.offset if s == "train" else 0, a.onset_jitter)
    info = {"array": "两耳 4 麦（每耳 2 麦，间距 1.5 cm），刚性球头部模型", "n": n, "pre_post_s": [0.5, 0.5],
            "train_val_scene": __doc__.strip().splitlines()[3:6], "test_conditions": {k: list(v) for k, v in CONDS.items()},
            "speech": "LibriSpeech dev-clean（训练）/ test-clean 前 20 人（验证）/ 后 20 人（测试），CC BY 4.0"}
    info["feature_version"] = a.fv; info["onset_jitter_s"] = 0.1 if a.onset_jitter is None else a.onset_jitter
    json.dump(info, open(os.path.join(WORK, a.out, f"info{'' if a.offset == 0 else '_' + str(a.offset)}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
