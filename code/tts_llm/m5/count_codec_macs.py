"""统计 M5（= Qwen3-TTS 12Hz）codec 解码器各部分的乘加次数（卷积 + 线性层，不含注意力矩阵乘）。
用法：python count_codec_macs.py <M5-Tokenizer 权重目录>
2026-12-21 结果（整句 10 秒，换算到每秒音频）：合计约 31.0 GMAC/s；
第 1 级 ×8 6.61、第 2 级 ×5 8.26、第 3 级 ×4 8.26、第 4 级 ×3 6.19，后三级共 22.71（73%）。
"""
import sys, torch
from pathlib import Path
from safetensors.torch import load_file
from qwen_tts.core.tokenizer_12hz.configuration_qwen3_tts_tokenizer_v2 import Qwen3TTSTokenizerV2Config
from qwen_tts.core.tokenizer_12hz.modeling_qwen3_tts_tokenizer_v2 import Qwen3TTSTokenizerV2Decoder
W = Path(sys.argv[1])
cfg = Qwen3TTSTokenizerV2Config.from_pretrained(W)
dec = Qwen3TTSTokenizerV2Decoder._from_config(cfg.decoder_config).eval()
sd = load_file(W/'model.safetensors'); dec.load_state_dict({k[8:]: v for k, v in sd.items() if k.startswith('decoder.')}, strict=False)
macs = {}; params = {}
def grp(name):
    p = name.split('.')
    if p[0] == 'decoder': return 'decoder.' + p[1]
    return p[0]
for name, m in dec.named_modules():
    if isinstance(m, (torch.nn.Conv1d, torch.nn.ConvTranspose1d, torch.nn.Linear)):
        g = grp(name); params[g] = params.get(g, 0) + sum(x.numel() for x in m.parameters())
        def hook(mod, i, o, g=g):
            x = i[0]
            if isinstance(mod, torch.nn.Linear): n = x.numel() // x.shape[-1] * mod.in_features * mod.out_features
            elif isinstance(mod, torch.nn.Conv1d): n = o.shape[-1] * mod.out_channels * (mod.in_channels // mod.groups) * mod.kernel_size[0]
            else: n = x.shape[-1] * mod.in_channels * (mod.out_channels // mod.groups) * mod.kernel_size[0]
            macs[g] = macs.get(g, 0) + n
        m.register_forward_hook(hook)
frames = 125  # 10 s
with torch.inference_mode(): out = dec(torch.randint(0, 2048, (1, 16, frames)))
sec = frames / 12.5
tot = sum(macs.values())
print('audio s', sec, 'out', tuple(out.shape))
for g in sorted(macs, key=lambda k: list(dict(dec.named_modules())).index(k) if k in dict(dec.named_modules()) else 0):
    print(f'{g:28s} params {params[g]/1e6:7.2f}M  GMAC/s {macs[g]/sec/1e9:7.2f}  share {100*macs[g]/tot:5.1f}%')
print('total GMAC/s (conv+linear, 不含注意力矩阵乘)', round(tot/sec/1e9, 2))
