"""Chotu-TTS v0.3 试听样例生成（官方 INT8 ONNX、官方默认流式设置）。

依赖：Chotu 官方仓库 src（REPO_SRC）、misaki[en]（英文注音，Python 3.12 + spacy 3.8 / thinc 8.3）、onnxruntime、soundfile。
用法：OMP_NUM_THREADS=1 python gen_samples.py <输出目录> <音色 .bin 所在目录>
2026-12-22 结果（服务器 CPU 单线程）：8 条首包 8.3–9.7 ms，99–141 倍实时，峰值 0.55–0.77 无削波；
Whisper small.en 转写每个词都对（数字写成阿拉伯数字除外）。其中女声长指令、男声问候放在 03_TTS大模型/选型调研/Chotu试听/（5、6 号）；与官网同句对比见 compare_official.py。
"""
import sys, glob, time, json, numpy as np, soundfile as sf
REPO_SRC = 'chotu/repo/src'  # Chotu 官方仓库 clone 位置
sys.path.insert(0, REPO_SRC)
from chotu_tts.inference.onnx import OnnxBackend
D = glob.glob('/root/.cache/huggingface/hub/models--KingNish--Chotu-TTS-v0.3/snapshots/*/')[0]
OUT = sys.argv[1].rstrip('/') + '/'
VOICES = sys.argv[2].rstrip('/') + '/'
TEXTS = [
    ("greeting", "Hello, I'm your voice assistant. What can I do for you today?"),
    ("meeting", "Your meeting with the design team starts at ten thirty. Should I remind you fifteen minutes before?"),
    ("weather", "It's sunny in Beijing today, with a high of twenty-three degrees and a low of eleven."),
    ("long", "Please dim the living room lights, set the air conditioner to twenty-six degrees, play some relaxing music, and remind me to leave in ten minutes."),
]
b = OnnxBackend(D + 'chotu_tts_v0_3_int8_all.onnx', D + 'vocab.json')   # 官方默认：chunk 2、lookahead 2、growth 8
b.synthesize("Warm up.", "af_heart", voice_path=VOICES + 'af_heart.bin')
log = []
for vi, voice in enumerate(["af_heart", "am_michael"]):
    for ti, (tag, text) in enumerate(TEXTS):
        t0 = time.perf_counter(); first = None; chunks = []
        for a in b.stream(text, voice, voice_path=VOICES + voice + '.bin'):
            if first is None: first = time.perf_counter() - t0
            chunks.append(a)
        tot = time.perf_counter() - t0; y = np.concatenate(chunks)
        peak = float(np.abs(y).max())
        name = f"{vi*4+ti+1:02d}_{voice}_{tag}.wav"
        sf.write(OUT + name, y, 24000, subtype='PCM_16')
        log.append(dict(file=name, voice=voice, text=text, dur=round(len(y)/24000, 2), first_ms=round(first*1000, 1), rtf_x=round(len(y)/24000/tot, 1), peak=round(peak, 3)))
        print(log[-1])
json.dump(log, open(OUT + 'log.json', 'w'), indent=1)
