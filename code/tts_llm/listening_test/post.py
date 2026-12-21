import glob, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
OUT="norm"; os.makedirs(OUT, exist_ok=True)
SETS={"ref":["ref_zh.wav"],
 "qwen_clone":[f"raw/qwen_clone_{i}.wav" for i in range(1,9)],
 "m5_clone":[f"raw/m5_clone_{i}.wav" for i in range(1,9)],
 "hojov2":[f"raw/hojov2_{i}.wav" for i in range(1,9)],
 "cute":[f"raw/cute_{i}.wav" for i in range(1,9)],
 "zipvoice":[f"raw/zipvoice_{i}.wav" for i in range(1,9)],
 "m5_custom":[f"raw/m5_custom1_{i}.wav" for i in range(1,9)],
 "libra":[f"raw/libra_aliya_{i}.wav" for i in range(1,9)],
 "hojo40m":[f"raw/hojo40m_{i}.wav" for i in range(1,9)]}
meter=pyln.Meter(24000); info={}
for k,fs in SETS.items():
    for j,f in enumerate(fs):
        w,sr=sf.read(f, always_2d=True); ch=w.shape[1]; w=w.mean(1)
        if sr!=24000: w=librosa.resample(w, orig_sr=sr, target_sr=24000)
        w=pyln.normalize.loudness(w, meter.integrated_loudness(w), -20.0)
        pk=np.abs(w).max()
        if pk>0.95: w=w*0.95/pk
        name=f"{k}.wav" if k=="ref" else f"{k}_{j+1}.wav"
        sf.write(f"{OUT}/{name}", w.astype(np.float32), 24000, subtype="PCM_16")
        info[name]=dict(src_sr=sr, src_ch=ch, dur=round(len(w)/24000,2))
json.dump(info, open("norm_info.json","w"), indent=1)
for k in SETS: print(k, {v["src_sr"] for n,v in info.items() if n.startswith(k)}, {v["src_ch"] for n,v in info.items() if n.startswith(k)})
