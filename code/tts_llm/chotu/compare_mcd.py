"""梅尔倒谱失真（DTW 对齐）对比，结果见 compare_official.py 文档。用法：python compare_mcd.py <官网 wav 目录> <输出目录>"""
import numpy as np, librosa, scipy.fftpack as fp
import sys
M = sys.argv[1].rstrip('/') + '/'; C = sys.argv[2].rstrip('/') + '/'  # 官网 wav 目录、compare_official.py 输出目录
def mc(p):
    y, sr = librosa.load(p, sr=24000); y, _ = librosa.effects.trim(y, top_db=40)
    S = librosa.feature.melspectrogram(y=y, sr=sr, n_fft=1200, hop_length=240, n_mels=80, power=2.0)
    c = fp.dct(0.5 * np.log(S + 1e-10), type=2, axis=0, norm='ortho')   # 幅度谱自然对数的梅尔倒谱
    return c[1:25]
def mcd(a, b):
    A, B = mc(a), mc(b); _, wp = librosa.sequence.dtw(A, B, metric='euclidean')
    d = A[:, wp[::-1, 0]] - B[:, wp[::-1, 1]]
    return (10 / np.log(10)) * np.mean(np.sqrt(2 * np.sum(d**2, axis=0)))
for v in ['af_heart', 'am_michael']:
    other = 'am_michael' if v == 'af_heart' else 'af_heart'
    f = {'官方': M + v + '.wav', 'FP32整句': C + v + '_fp32_whole_sentence.wav', 'FP32流式': C + v + '_fp32_stream_default.wav',
         'INT8整句': C + v + '_int8_whole_sentence.wav', 'INT8流式': C + v + '_int8_stream_default.wav', '换音色': C + f'{v}_text_by_{other}.wav'}
    print(v)
    for x, y in [('官方', 'FP32整句'), ('官方', 'FP32流式'), ('官方', 'INT8流式'), ('FP32整句', 'FP32流式'), ('FP32整句', 'INT8整句'), ('FP32整句', '换音色')]:
        print(f'  {x:6s} vs {y:6s}: MCD {mcd(f[x], f[y]):.2f} dB')
