"""老师模型 Kokoro-82M 生成与 Chotu 试听页相同的 4 句（同名音色，CPU 单线程）。

依赖：kokoro 0.9.4（需 torch；misaki[en] 装好后卸掉 spacy-curated-transformers 等，避免 torch.jit 报错）。
用法：OMP_NUM_THREADS=1 HF_HUB_DISABLE_XET=1 python gen_kokoro.py <输出目录>
2026-12-22 结果：参数 81,810,022，权重 kokoro-v1_0.pth 327,212,226 B；单线程 1.1–1.7 倍实时；Whisper small.en 转写 4 句全对。
"""
import sys, time, numpy as np, soundfile as sf, torch
from kokoro import KPipeline
OUT = sys.argv[1].rstrip('/') + '/'
torch.set_num_threads(1)
CASES = [
    ("official_female", "af_heart", "Good morning everyone, welcome back to the show. Today we have a really interesting story to share."),
    ("official_male", "am_michael", "Wait a second, did you really think a tiny neural network could sound this clear on a normal laptop?"),
    ("female_long", "af_heart", "Please dim the living room lights, set the air conditioner to twenty-six degrees, play some relaxing music, and remind me to leave in ten minutes."),
    ("male_greeting", "am_michael", "Hello, I'm your voice assistant. What can I do for you today?"),
]
pipe = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
print('params', sum(p.numel() for p in pipe.model.parameters()))
for tag, voice, text in CASES:
    t0 = time.perf_counter()
    y = np.concatenate([a.numpy() if hasattr(a, 'numpy') else a for _, _, a in pipe(text, voice=voice)])
    dt = time.perf_counter() - t0
    sf.write(OUT + f'kokoro_{tag}.wav', y, 24000, subtype='PCM_16')
    print(tag, voice, f'{len(y)/24000:.2f}s', f'{len(y)/24000/dt:.1f}x', f'peak {np.abs(y).max():.3f}')
