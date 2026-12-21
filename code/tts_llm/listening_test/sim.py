import glob, json, torch, numpy as np, librosa
from transformers import AutoFeatureExtractor, WavLMForXVector
fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv")
m = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv").eval()
def emb(f):
    w,_ = librosa.load(f, sr=16000)
    x = fe(w, sampling_rate=16000, return_tensors="pt")
    with torch.no_grad(): e = m(**x).embeddings[0]
    return torch.nn.functional.normalize(e, dim=-1)
r = emb("norm/ref.wav"); out = {}
for g in ["qwen_clone","m5_clone","hojov2","cute","zipvoice","m5_custom","libra","hojo40m"]:
    s = [float(emb(f) @ r) for f in sorted(glob.glob(f"norm/{g}_*.wav"))]
    out[g] = dict(mean=round(float(np.mean(s)),3), n=len(s)); print(g, out[g])
json.dump(out, open("sim.json","w"), indent=1)
