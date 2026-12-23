"""算错字率（Paraformer-zh，去标点，数字转汉字前先按官方流程只比汉字）、音色相似度（WavLM-base-plus-sv 余弦）。
用法：python score.py <seedout 目录> <meta.lst> <参考音根目录> <输出 json> [第几份 共几份]
只统计两个版本都生成了的句子。逐句结果存在 seedout/score/，可分几份同时跑（每份单线程，避免抢 CPU），最后不带份数再跑一次做汇总。"""
import json
import re
import sys
from pathlib import Path

import numpy as np

root, meta, wavroot, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
part, parts = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (None, 1)
cache = root / "score"
cache.mkdir(exist_ok=True)
lines = [l.rstrip("\n").split("|") for l in open(meta, encoding="utf-8") if l.strip()]
V = ["float", "quant"]
info = {v: {int(p.stem): json.load(open(p, encoding="utf-8")) for p in (root / v).glob("*.json")} for v in V}
keys = sorted(set(info["float"]) & set(info["quant"]))
print("共同句数", len(keys), "失败", [(v, k) for v in V for k in keys if "error" in info[v][k]])
keys = [k for k in keys if all("error" not in info[v][k] for v in V)]


def clean(s):
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s).lower()


def edits(r, h):
    d = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, b in enumerate(h, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a != b))
    return d[-1]


todo = [k for i, k in enumerate(keys) if (part is None or i % parts == part) and not (cache / f"{k:03d}.json").exists()]
if todo:
    import librosa
    import torch
    from funasr import AutoModel
    from transformers import AutoFeatureExtractor, WavLMForXVector
    asr = AutoModel(model="funasr/paraformer-zh", hub="hf", disable_update=True, disable_pbar=True, ncpu=1)
    fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv")
    sv = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv").eval()
    torch.set_num_threads(1)

    def emb(f):
        w, _ = librosa.load(f, sr=16000)
        with torch.no_grad():
            return torch.nn.functional.normalize(sv(**fe(w, sampling_rate=16000, return_tensors="pt")).embeddings[0], dim=-1)

    for k in todo:
        ref = clean(lines[k][3])
        pe = emb(wavroot / lines[k][2])
        r = dict(k=k, text=lines[k][3], len=len(ref))
        for v in V:
            f = str(root / v / f"{k:03d}.wav")
            hyp = clean(asr.generate(input=f)[0]["text"])
            r[v] = dict(hyp=hyp, err=edits(ref, hyp), sec=info[v][k]["sec"], eos=info[v][k]["eos"], sim=float(emb(f) @ pe))
        json.dump(r, open(cache / f"{k:03d}.json", "w", encoding="utf-8"), ensure_ascii=False)
        print("done", k, r["float"]["err"], r["quant"]["err"], flush=True)
if part is not None:
    sys.exit()
rows = [json.load(open(cache / f"{k:03d}.json", encoding="utf-8")) for k in keys]
L = np.array([r["len"] for r in rows])
res = {}
for v in V:
    e = np.array([r[v]["err"] for r in rows])
    res[v] = dict(cer=100 * e.sum() / L.sum(), errors=int(e.sum()), sent_wrong=int((e > 0).sum()),
                  sim=float(np.mean([r[v]["sim"] for r in rows])), sec=float(sum(r[v]["sec"] for r in rows)),
                  not_stopped=int(sum(not r[v]["eos"] for r in rows)))
e = {v: np.array([r[v]["err"] for r in rows]) for v in V}
rng = np.random.default_rng(0)     # 按句重采样，给错字率之差的 95% 区间
b = [(lambda i: 100 * (e["quant"][i].sum() - e["float"][i].sum()) / L[i].sum())(rng.integers(0, len(L), len(L))) for _ in range(10000)]
res["n"], res["chars"] = len(rows), int(L.sum())
res["cer_diff_95"] = [float(x) for x in np.percentile(b, [2.5, 97.5])]
print(json.dumps(res, indent=1))
json.dump(dict(summary=res, rows=rows), open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
