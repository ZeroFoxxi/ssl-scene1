"""逐模块比较浮点版和量化版（不受采样随机性影响）。

整句合成时，两个版本只要有一个码不同，后面的语音就会走向不同的语气，波形不能直接相减。
这里固定输入：都用浮点版生成的同一串声音码，再逐个模块比输出。
  主干 backbone          同样输入 → 输出向量的余弦相似度、相对误差
  局部预测 depth_frame   同样输入、同样随机噪声 → 16 个码有多少相同
  两者串联               量化主干 + 量化局部预测 → 16 个码有多少相同
  codec 解码器           同一串码 → 两个波形直接相减（信噪比）、对数梅尔谱差

用法：python compare_modules.py <官方仓库> <浮点文件夹> <量化文件夹> <输出 json> [句数]
"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np

from run_compare import load_runtime
from sentences import SENTENCES

repo, fdir, qdir, out = sys.argv[1:5]
limit = int(sys.argv[5]) if len(sys.argv) > 5 else len(SENTENCES)
infer_onnx, state = load_runtime(repo)
F, Q = (infer_onnx.M5Onnx(d, threads=2) for d in (fdir, qdir))
wav, ptext = str(Path(repo) / "assets/aslp_default_voice.wav"), "猪携带该疾病，然后通过蚊子传染给人类。"
prompt = F.encode_reference(infer_onnx.read_reference(wav))
F.encode_reference = lambda audio: prompt.copy()      # 参考音每次都一样，只编码一次
del F.sessions["codec_encoder"], Q.sessions["codec_encoder"]   # 省内存


def mel(x):
    return librosa.power_to_db(librosa.feature.melspectrogram(y=x, sr=24000, n_fft=1024, hop_length=256, n_mels=80), top_db=80)


def decode(m, codes):
    m._reset_codec()
    return np.concatenate([m._decode(codes[i:i + 32]) for i in range(0, len(codes), 32)])


rows = []
for name, accent, lang, text in SENTENCES[:limit]:
    state["accent"] = accent or ""
    F.infer(text, wav, ptext, lang=lang, seed=1234)
    codes = F.generated_codes
    ids = np.array(F.tokenizer.encode(infer_onnx.conditioned_text(ptext + text, lang)).ids)
    pre_audio = F.audio_embeddings[prompt + 1 + F.offsets].sum(axis=1)
    gen_audio = F.audio_embeddings[codes + 1 + F.offsets].sum(axis=1)   # 每帧反馈给主干的向量

    def hidden(m, text_table):
        """逐帧喂同一串输入，返回每帧主干输出。"""
        x = np.concatenate((text_table[ids], pre_audio))[None]
        past = np.empty((8, 2, 1, 2, 0, 64), np.float32)
        pos = np.arange(x.shape[1], dtype=np.int64)[None]
        hs = []
        for t in range(len(codes)):
            h, past = m.sessions["backbone"].run(None, dict(hidden=x, positions=pos, past=past))
            hs.append(h.copy())
            x = gen_audio[t][None, None]
            pos = pos[:, -1:] + 1
        return hs

    hf, hq = hidden(F, F.text_embeddings), hidden(Q, Q.text_embeddings)
    a, b = np.concatenate(hf), np.concatenate(hq)
    cos = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
    rng = np.random.default_rng(1234)
    same = {"depth": [], "both": []}
    for t in range(len(codes)):
        noise = np.maximum(rng.exponential(size=(16, 1, 2051)).astype(np.float32), np.finfo(np.float32).tiny)
        eos = np.array([t > 6])
        run = lambda m, h: m.sessions["depth_frame"].run(None, dict(hidden=h, noise=noise, allow_eos=eos))[0][0]
        base = run(F, hf[t])
        same["depth"].append(run(Q, hf[t]) == base)
        same["both"].append(run(Q, hq[t]) == base)
    full = np.concatenate((prompt, codes))
    wf, wq = decode(F, full), decode(Q, full)
    err = wf - wq
    r = dict(name=name, frames=len(codes), backbone_cos=float(cos.mean()), backbone_cos_min=float(cos.min()),
             backbone_rel_err=float(np.linalg.norm(a - b) / np.linalg.norm(a)),
             codec_snr_db=float(10 * np.log10((wf ** 2).sum() / (err ** 2).sum())),
             codec_mel_diff_db=float(np.abs(mel(wf) - mel(wq)).mean()))
    for k, v in same.items():
        v = np.array(v)
        r[f"{k}_first_code_same"] = float(v[:, 0].mean())
        r[f"{k}_all_codes_same"] = float(v.mean())
    rows.append(r)
    print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
w = np.array([r["frames"] for r in rows], float)
mean = {k: float(np.average([r[k] for r in rows], weights=w)) for k in rows[0] if k not in ("name", "frames")}
json.dump(dict(mean=mean, rows=rows), open(out, "w"), indent=1)
print("MEAN", {k: round(v, 5) for k, v in mean.items()})
