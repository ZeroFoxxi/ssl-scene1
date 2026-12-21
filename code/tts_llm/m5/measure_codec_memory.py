import json, sys, re, torch, numpy as np
from pathlib import Path
from safetensors.torch import load_file
from qwen_tts.core.tokenizer_12hz.configuration_qwen3_tts_tokenizer_v2 import Qwen3TTSTokenizerV2Config
from qwen_tts.core.tokenizer_12hz.modeling_qwen3_tts_tokenizer_v2 import Qwen3TTSTokenizerV2Decoder
W = Path(sys.argv[1]); REPO = Path(sys.argv[2])
src = (REPO/'onnx/cached_codec.py').read_text()
src = src.replace('from graphs import export_graph','').split('def export_cached_codec')[0]
ns = {}; exec(src, ns); CachedCodec = ns['CachedCodec']
cfg = Qwen3TTSTokenizerV2Config.from_pretrained(W)
dec = Qwen3TTSTokenizerV2Decoder._from_config(cfg.decoder_config).eval()
sd = load_file(W/'model.safetensors'); dsd = {k[len('decoder.'):]: v for k, v in sd.items() if k.startswith('decoder.')}
print('load', dec.load_state_dict(dsd, strict=False))
rec = []
def hook(m, i, o):
    for t in ([o] if torch.is_tensor(o) else [x for x in (o if isinstance(o,(tuple,list)) else []) if torch.is_tensor(x)]):
        rec.append((t.numel(), tuple(t.shape), type(m).__name__))
    for t in i:
        if torch.is_tensor(t): rec.append((t.numel(), tuple(t.shape), type(m).__name__+'(in)'))
for m in dec.modules():
    if len(list(m.children())) == 0: m.register_forward_hook(hook)
g = torch.Generator().manual_seed(0)
res = {}
def run(name, frames, fn):
    rec.clear(); codes = torch.randint(0, 2048, (1, 16, frames), generator=g)
    with torch.inference_mode(): out = fn(codes)
    top = max(rec); res[name] = dict(frames=frames, max_elems=top[0], shape=top[1], op=top[2], MiB=top[0]/2**20)
    print(name, res[name])
run('整句一次 125 帧(10 s)', 125, lambda c: dec(c))
run('分块 4+25 帧(Qwen 官方流式)', 29, lambda c: dec(c))
run('窗口 4+8 帧(M5 window 模式)', 12, lambda c: dec(c))
cc = CachedCodec(dec).eval()
st = cc.empty_states(); nst = sum(s.numel() for s in st)
kv = cc.layers*2*cc.kv_heads*(cc.window-1)*cc.dim
print('conv states', len(st), nst, 'kv', kv)
past = torch.zeros(cc.layers, 2, 1, cc.kv_heads, 0, cc.dim)
off=[0]
def cached(c):
    global past, st
    a, past, *st = cc(c, torch.tensor([off[0]]), past, *st); off[0]+=c.shape[-1]; return a
for i in range(20): 
    rec.clear(); codes = torch.randint(0, 2048, (1, 16, 4), generator=g)
    with torch.inference_mode(): cached(codes)
top = max(rec); res['带状态 4 帧(M5 cached 默认)'] = dict(frames=4, max_elems=top[0], shape=top[1], op=top[2], MiB=top[0]/2**20)
print(res['带状态 4 帧(M5 cached 默认)'])
# equivalence check: cached vs full decode
codes = torch.randint(0, 2048, (1, 16, 120), generator=g)
with torch.inference_mode():
    full = dec(codes)[0,0]
    past = torch.zeros(cc.layers, 2, 1, cc.kv_heads, 0, cc.dim); st = cc.empty_states(); off[0]=0
    parts = [cached(codes[..., i:i+4])[0,0] for i in range(0, 120, 4)]
    diff = (full - torch.cat(parts)).abs().max().item()
print('cached vs full max abs diff', diff)
res['states'] = dict(conv_state_elems=nst, conv_state_n=len(st), kv_elems=kv, total_MiB=(nst+kv)/2**20, equiv_maxdiff=diff)
json.dump(res, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
