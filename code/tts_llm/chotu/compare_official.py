"""Chotu-TTS：用我们的流程重新生成官网样例的两句，和官网音频对比（2026-12-22）。

第一句原文取自官方仓库 training/export_onnx.py 的 test_txt；第二句官网未给原文，用语音识别结果。
用法（chotu 环境：misaki[en] + onnxruntime）：python compare_official.py <官网 wav 与音色 .bin 所在目录> <输出目录>
  先下载 samples/af_heart.wav、samples/am_michael.wav、voices/*.bin 到第一个目录。
MCD 用 compare_mcd.py（需 librosa）。
结果：ONNX 图中无随机算子（噪声由 noise_pos 按位置生成），同输入输出确定；官网与我们波形不逐点一致，
时长差 ≤0.05 s；MCD（80 维梅尔谱倒谱 1–24 维，DTW 对齐，只作相对比较）：
  官网 vs 我们（FP32 整句 / FP32 流式 / INT8 流式）：女声 9.68 / 12.43 / 12.58，男声 11.16 / 11.70 / 9.36 dB
  我们之间：FP32 整句 vs FP32 流式 10.64 / 7.06，FP32 vs INT8 整句 12.68 / 9.57 dB
  同一句换音色：58.80 / 60.39 dB
"""
import sys, glob, numpy as np, soundfile as sf
sys.path.insert(0, 'chotu/repo/src')  # Chotu 官方仓库 clone 位置
from chotu_tts.inference.onnx import OnnxBackend
D = glob.glob('/root/.cache/huggingface/hub/models--KingNish--Chotu-TTS-v0.3/snapshots/*/')[0]
SRC = sys.argv[1].rstrip('/') + '/'
OUT = sys.argv[2].rstrip('/') + '/'
CASES = [("af_heart", "Good morning everyone, welcome back to the show. Today we have a really interesting story to share."),
         ("am_michael", "Wait a second, did you really think a tiny neural network could sound this clear on a normal laptop?")]
def logspec(y, n=1024, h=256):
    w = np.hanning(n); fr = [y[i:i+n]*w for i in range(0, len(y)-n, h)]
    return np.log10(np.abs(np.fft.rfft(np.array(fr), axis=1))**2 + 1e-8)
def lsd(a, b):  # log-spectral distance (dB) on equal-length frames
    A, B = logspec(a), logspec(b); k = min(len(A), len(B))
    return float(np.mean(np.sqrt(np.mean((10*(A[:k]-B[:k]))**2, axis=1))))
for prec, f in [('fp32', 'chotu_tts_v0_3_fp32.onnx'), ('int8', 'chotu_tts_v0_3_int8_all.onnx')]:
    for chunk, grow, tag in [(2, 8, 'stream_default'), (10000, 0, 'whole_sentence')]:
        b = OnnxBackend(D + f, D + 'vocab.json', chunk_size=chunk, lookahead=2, chunk_growth=grow)
        for voice, text in CASES:
            ref, _ = sf.read(SRC + f'{voice}.wav', dtype='float32')
            y = b.synthesize(text, voice, voice_path=SRC + voice + '.bin')
            sf.write(OUT + f'{voice}_{prec}_{tag}.wav', y, 24000, subtype='PCM_16')
            k = min(len(y), len(ref)); e = y[:k] - ref[:k]
            snr = 10*np.log10(np.sum(ref[:k]**2) / (np.sum(e**2) + 1e-12))
            print(f'{voice:10s} {prec} {tag:15s} len ours {len(y)/24000:.3f}s official {len(ref)/24000:.3f}s  waveSNR {snr:6.1f} dB  LSD {lsd(y[:k], ref[:k]):5.2f} dB  peak {np.abs(y).max():.3f}/{np.abs(ref).max():.3f}')

# 参照：同一句换另一个音色（FP32 整句）
b = OnnxBackend(D + 'chotu_tts_v0_3_fp32.onnx', D + 'vocab.json', chunk_size=10000, lookahead=2, chunk_growth=0)
for (v, text), other in zip(CASES, ['am_michael', 'af_heart']):
    sf.write(OUT + f'{v}_text_by_{other}.wav', b.synthesize(text, other, voice_path=SRC + other + '.bin'), 24000, subtype='PCM_16')
