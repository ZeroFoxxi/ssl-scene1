# -*- coding: utf-8 -*-
"""耳机双耳定位小网络（第一版）：沿用会议中屏小网络的骨架（3 个卷积块 + 每帧映射 + 双向 GRU + 注意力池化）与训练方式，
按耳机改输入、输出。

输入（两耳 4 麦，顺序：左前、左后、右前、右后；STFT 512 点、帧移 256、16 kHz）：
  - 6 个麦对的 PHAT 相位差 cos、sin：12 个通道；
  - 耳间电平差（左耳两麦功率和 / 右耳两麦功率和，dB / 10，限幅 ±3）：1 个通道；
  - 参考麦（左前）对数能量，每个样本标准化：1 个通道，帮助网络看出开口时刻。
  频率取第 7–230 个频点（约 220–7190 Hz，224 个频点）；时间取唇动给出的开口时刻前 0.5 s 到后 0.5 s（61 帧），
  与 GEVD-MUSIC 基线用的信息相同（开口前作背景、开口后作判决）。
输出：360° 每 5° 一类（72 类，-180°…175°）；训练用环形高斯软标签（σ = 5°），推断取峰值并做环形抛物线插值。
"""
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:
    torch = None

FS = 16000
NFFT, HOP = 512, 256
F_LO, F_HI = 7, 231                         # 224 个频点，可被 8 整除（3 次频率池化）
N_PRE, N_POST = 31, 30                      # 开口前 0.5 s、开口后 0.5 s 的帧数
AZ_GRID = np.arange(-180.0, 180.0, 5.0)     # 72 类
PAIRS = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
LEFT, RIGHT = (0, 1), (2, 3)
SIZES = {"s": dict(ch=(32, 64, 64), d_frame=128, d_rnn=64),      # 照搬会议中屏通道数
         "xs": dict(ch=(16, 32, 32), d_frame=128, d_rnn=64),     # 卷积通道减半
         "xxs": dict(ch=(8, 16, 16), d_frame=64, d_rnn=32),      # 0.06 M，乘加约为 xs 的 1/3：看还能压多小
         "m": dict(ch=(64, 128, 128), d_frame=256, d_rnn=128)}   # 1.47 M，乘加约为 xs 的 10 倍：开发版大模型，再蒸馏到小模型


GAP = 9                                     # 背景段在开口前留 0.15 s 间隔（与 GEVD-MUSIC 基线一致）


def features_stft(Y: np.ndarray, pairs=PAIRS, version: int = 1) -> np.ndarray:
    """Y: (4, 257, T) 复数 STFT（已截取 61 帧，前 N_PRE 帧在开口前）→ float32 特征 (C, 224, T)。
    version 1：2·len(pairs) + 2 个通道（相位差、耳间电平差、能量）；
    version 2：再加 1 个"开口增量"通道：每个时频点相对开口前背景（各频点平均功率）的对数功率比，
               让网络直接看到哪些时频点是新开口的人带来的（相当于 GEVD-MUSIC 用背景段做归一化的简化版）；
    version 3：再加 2·len(pairs) 个"减背景相位差"通道：每帧互谱减去开口前背景的平均互谱后再取相位
               （协方差相减，思路同 GEVD-MUSIC 用背景段消掉开口前就在说话的干扰）。"""
    X = Y[:, F_LO:F_HI, :]
    chans = []
    for i, j in pairs:
        c = X[j] * np.conj(X[i])
        c = c / (np.abs(c) + 1e-8)
        chans += [c.real, c.imag]
    pl = np.abs(X[LEFT[0]]) ** 2 + np.abs(X[LEFT[1]]) ** 2
    pr = np.abs(X[RIGHT[0]]) ** 2 + np.abs(X[RIGHT[1]]) ** 2
    ild = np.clip(10 * np.log10((pl + 1e-10) / (pr + 1e-10)) / 10, -3, 3)
    logp = np.log(np.abs(X[0]) ** 2 + 1e-10)
    logp = (logp - logp.mean()) / (logp.std() + 1e-6)
    extra = []
    if version >= 2:
        p0 = (np.abs(X) ** 2).mean(0)          # 4 麦平均功率
        bg = p0[:, : N_PRE - GAP].mean(1, keepdims=True) + 1e-10
        extra.append(np.clip(10 * np.log10(p0 / bg + 1e-10) / 10, -3, 3))
    if version >= 3:
        for i, j in pairs:
            c = X[j] * np.conj(X[i])
            d = c - c[:, : N_PRE - GAP].mean(1, keepdims=True)
            d = d / (np.abs(d) + 1e-8)
            extra += [d.real, d.imag]
    return np.stack(chans + [ild, logp] + extra, 0).astype(np.float32)


def wrap180(a):
    return (np.asarray(a, float) + 180.0) % 360.0 - 180.0


def soft_label(az_deg: np.ndarray, sigma: float = 5.0) -> np.ndarray:
    d = wrap180(AZ_GRID[None, :] - np.asarray(az_deg)[:, None])
    p = np.exp(-0.5 * (d / sigma) ** 2)
    return (p / p.sum(1, keepdims=True)).astype(np.float32)


def decode(logits: np.ndarray) -> np.ndarray:
    """logits: B × 72 → 方位（°，-180–180），峰值做环形抛物线插值。"""
    K = len(AZ_GRID)
    k = logits.argmax(1)
    out = AZ_GRID[k].astype(float)
    for i, kk in enumerate(k):
        y0, y1, y2 = logits[i, (kk - 1) % K], logits[i, kk], logits[i, (kk + 1) % K]
        den = y0 - 2 * y1 + y2
        if abs(den) > 1e-9:
            out[i] += np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5) * 5.0
    return wrap180(out)


def confidence(logits: np.ndarray, half: int = 1) -> np.ndarray:
    """softmax 后峰值附近 ±half 类（默认 ±5°）的概率之和。"""
    z = logits - logits.max(1, keepdims=True)
    p = np.exp(z); p /= p.sum(1, keepdims=True)
    K = p.shape[1]; k = p.argmax(1)
    return np.array([p[i, [(kk + d) % K for d in range(-half, half + 1)]].sum() for i, kk in enumerate(k)])


if torch is not None:
    class CRNN(nn.Module):
        def __init__(self, in_ch: int = 14, n_freq: int = F_HI - F_LO, n_out: int = len(AZ_GRID), ch=(32, 64, 64),
                     d_frame: int = 128, d_rnn: int = 64):
            super().__init__()
            layers, c0 = [], in_ch
            for c in ch:
                layers += [nn.Conv2d(c0, c, 3, padding=1), nn.BatchNorm2d(c), nn.ReLU(), nn.MaxPool2d((2, 1))]
                c0 = c
            self.conv = nn.Sequential(*layers)
            self.n_freq = n_freq
            self.proj = nn.Linear(ch[-1] * (n_freq // 2 ** len(ch)), d_frame)
            self.rnn = nn.GRU(d_frame, d_rnn, batch_first=True, bidirectional=True)
            self.att = nn.Linear(2 * d_rnn, 1)
            self.out = nn.Linear(2 * d_rnn, n_out)

        def forward(self, x):                                   # x: B × C × F × T
            h = self.conv(x)
            B, c, f, T = h.shape
            h = F.relu(self.proj(h.permute(0, 3, 1, 2).reshape(B, T, c * f)))
            h, _ = self.rnn(h)
            w = torch.softmax(self.att(h), dim=1)
            return self.out((w * h).sum(1))

    def count_macs(model, in_ch=14, T=N_PRE + N_POST):
        macs, f, c0 = 0, model.n_freq, in_ch
        for m in model.conv:
            if isinstance(m, nn.Conv2d):
                macs += c0 * m.out_channels * 9 * f * T; c0 = m.out_channels
            if isinstance(m, nn.MaxPool2d):
                f //= 2
        macs += model.proj.in_features * model.proj.out_features * T
        g = model.rnn
        macs += 2 * 3 * (g.input_size * g.hidden_size + g.hidden_size * g.hidden_size) * T
        macs += model.att.in_features * T + model.out.in_features * model.out.out_features
        return int(macs)
