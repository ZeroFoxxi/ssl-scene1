# -*- coding: utf-8 -*-
"""IPDnet2（Wang, Yang, Li, 2025，arXiv 2509.21900）的可训练实现：麦克风数可设，不依赖只能在 GPU 上编译的 mamba_ssm。

按论文与官方代码（github.com/Audio-WestlakeU/FN-SSL，MIT 许可）的结构重写，参数名与官方一致，
因此可以装入官方预训练模型核对数值（scripts/check_ipdnet2.py）。

输入：B x 2M x 256 x T（M 路麦克风 STFT 的实部、虚部，按滑动平均幅度归一化；512 点、帧移 320 点）
网络：时间卷积 → 8 层（沿频率的卷积与线性层 → 沿时间的两个 Mamba）；第 1 层里把频率从 256 压到 16，第 1 层后把时间压缩 5 倍
输出：B x T/5 x 2 条轨迹 x (M-1) 对麦 x 256 频点的直达声相位差（实部、虚部），每 0.1 s 一帧
规模：tiny H=48（论文 0.5 M）、small H=96（1.3 M）
"""
import math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

FS, NFFT, HOP, NF, TPOOL, FPOOL = 16000, 512, 320, 256, 5, 16
HIDDEN = {"tiny": 48, "small": 96}


def _scan(dA, dBu, C):
    """选择性扫描：s_t = dA_t * s_{t-1} + dBu_t，y_t = <s_t, C_t>。dA、dBu: b x l x d x n；C: b x l x n。"""
    s = torch.zeros_like(dA[:, 0])
    S = []
    for a, u in zip(dA.unbind(1), dBu.unbind(1)):                                # unbind：反向时不必逐帧分配整块梯度，比逐帧切片快得多
        s = a * s + u
        S.append(s)
    return torch.einsum("bldn,bln->bld", torch.stack(S, 1), C)


class Mamba(nn.Module):
    def __init__(self, d_model, d_state=16, d_conv=4, expand=2, dt_min=1e-3, dt_max=0.1):
        super().__init__()
        d = expand * d_model; r = math.ceil(d_model / 16)
        self.d, self.n, self.r = d, d_state, r
        self.in_proj = nn.Linear(d_model, 2 * d, bias=False)
        self.conv1d = nn.Conv1d(d, d, d_conv, groups=d, padding=d_conv - 1)
        self.x_proj = nn.Linear(d, r + 2 * d_state, bias=False)
        self.dt_proj = nn.Linear(r, d)
        self.A_log = nn.Parameter(torch.log(torch.arange(1, d_state + 1).float()).repeat(d, 1))
        self.D = nn.Parameter(torch.ones(d))
        self.out_proj = nn.Linear(d, d_model, bias=False)
        nn.init.uniform_(self.dt_proj.weight, -r ** -0.5, r ** -0.5)              # 以下初始化与 Mamba 原论文代码相同
        dt = torch.exp(torch.rand(d) * (math.log(dt_max) - math.log(dt_min)) + math.log(dt_min)).clamp(min=1e-4)
        with torch.no_grad():
            self.dt_proj.bias.copy_(dt + torch.log(-torch.expm1(-dt)))

    def forward(self, h):                                                        # b x l x d_model
        l = h.shape[1]
        x, z = self.in_proj(h).chunk(2, -1)
        x = F.silu(self.conv1d(x.transpose(1, 2))[..., :l]).transpose(1, 2)      # b x l x d
        dt, B, C = torch.split(self.x_proj(x), [self.r, self.n, self.n], -1)
        delta = F.softplus(self.dt_proj(dt)).unsqueeze(-1)                       # b x l x d x 1
        dA = torch.exp(delta * -torch.exp(self.A_log))
        dBu = delta * B.unsqueeze(2) * x.unsqueeze(-1)
        y = _scan(dA, dBu, C) + x * self.D
        return self.out_proj(y * F.silu(z))


class _LNSeqLast(nn.LayerNorm):
    def forward(self, x):                                                        # b x H x seq
        return super().forward(x.transpose(-1, 1)).transpose(-1, 1)


class Layer(nn.Module):
    def __init__(self, H, n_freq, squeeze=8, first=False):
        super().__init__()
        self.first = first
        fconv = lambda: nn.ModuleList([_LNSeqLast(H), nn.Conv1d(H, H, 5, groups=8, padding=2), nn.PReLU(H)])
        self.fconv1 = fconv()
        self.norm_full = nn.LayerNorm(H)
        self.squeeze = nn.Sequential(nn.Conv1d(H, squeeze, 1), nn.SiLU())
        self.full = nn.Linear(n_freq, n_freq)
        self.unsqueeze = nn.Sequential(nn.Conv1d(squeeze, H, 1), nn.SiLU())
        self.fconv2 = fconv()
        self.norm_mhsa, self.mhsa = nn.LayerNorm(H), Mamba(H)
        self.norm_tconvffn, self.tconvffn = nn.LayerNorm(H), Mamba(H)

    @staticmethod
    def _seq(ml, x):
        for m in ml:
            x = m(x)
        return x

    @staticmethod
    def _fpool(x, k):                                                            # BT x H x F
        return F.avg_pool1d(x, k)

    def forward(self, x):                                                        # B x F x T x H
        B, _, T, H = x.shape
        y = x.permute(0, 2, 3, 1).reshape(B * T, H, -1)                          # 沿频率：BT x H x F
        y = y + self._seq(self.fconv1, y)
        if self.first:
            y = self._fpool(y, 2)
        z = self.norm_full(y.transpose(1, 2)).transpose(1, 2)
        y = y + self.unsqueeze(self.full(self.squeeze(z)))
        y = y + self._seq(self.fconv2, y)
        if self.first:
            y = self._fpool(y, FPOOL // 2)
        nf = y.shape[-1]
        x = y.reshape(B, T, H, nf).permute(0, 3, 1, 2).reshape(B * nf, T, H)     # 沿时间：BF x T x H
        x = x + self.mhsa(self.norm_mhsa(x))
        x = x + self.tconvffn(self.norm_tconvffn(x))
        return x.reshape(B, nf, T, H)


class _FreqInverse(nn.Module):
    def __init__(self, H, out):
        super().__init__()
        self.out = out
        self.trans2 = nn.Conv1d(H, FPOOL * out, 1)

    def forward(self, x):                                                        # B x F' x T x H → B x F x T x out
        B, nf, T, H = x.shape
        y = self.trans2(x.reshape(B * nf, T, H).transpose(1, 2))                 # BF' x (out*16) x T
        y = y.reshape(B, nf, self.out, FPOOL, T).permute(0, 1, 3, 4, 2).reshape(B, nf * FPOOL, T, self.out)
        return torch.tanh(y)


class IPDnet2(nn.Module):
    def __init__(self, n_mic=6, size="tiny", n_layers=8, n_src=2):
        super().__init__()
        H = HIDDEN[size]; self.n_mic, self.n_src = n_mic, n_src
        out = 2 * n_src * (n_mic - 1)
        self.encoder = nn.Conv1d(2 * n_mic, H, 5)
        self.layers = nn.ModuleList([Layer(H, NF // 2 if i == 0 else NF // FPOOL, first=i == 0) for i in range(n_layers)])
        self.freq_inverse = _FreqInverse(H, out)
        self.decoder = nn.Linear(out, out)

    def forward(self, x):                                                        # B x 2M x 256 x T
        B, C, nf, T = x.shape
        x = self.encoder(F.pad(x.permute(0, 2, 1, 3).reshape(B * nf, C, T), (4, 0)))
        x = x.reshape(B, nf, -1, T).transpose(2, 3)                              # B x F x T x H
        for i, m in enumerate(self.layers):
            x = m(x)
            if i == 0:
                b, f, t, h = x.shape
                x = F.avg_pool1d(x.permute(0, 1, 3, 2).reshape(b * f, h, t), TPOOL).reshape(b, f, h, -1).transpose(2, 3)
        x = self.decoder(self.freq_inverse(x))                                   # B x F x T' x out
        b, f, t, _ = x.shape
        # 每个频点直接输出自己的 [实 / 虚] x [麦对] x [轨迹]（官方代码的排列不同，见 scripts/check_ipdnet2.py；不影响网络主体）
        x = x.reshape(b, f, t, 2, self.n_mic - 1, self.n_src)
        return x.permute(0, 2, 5, 3, 1, 4)                                       # B x T' x K x 2 x F x (M-1)


def net_input(x):
    """x: B x M x N（时域）→ B x 2M x 256 x T。归一化与官方 forgetting_norm(sample_length=249) 相同（含首帧的特殊系数）。"""
    B, M, N = x.shape
    st = torch.stft(x.reshape(B * M, N), NFFT, HOP, NFFT, window=torch.hann_window(NFFT, device=x.device), center=True, return_complex=True)
    st = st.reshape(B, M, NF + 1, -1)
    m = st.abs().mean((1, 2)); L = 249; alpha = (L - 1) / (L + 1)
    mu, mus = torch.zeros_like(m[:, 0]), []
    for t in range(m.shape[1]):
        a = min((t - 1) / (t + 1), alpha)
        mu = a * mu + (1 - a) * m[:, t]; mus.append(mu)
    st = st[:, :, 1:] / (torch.stack(mus, 1)[:, None, None] + 1e-6)
    return torch.cat([st.real, st.imag], 1).float()


def templates(mic_y, az_deg, c=343.0):
    """水平线阵（沿 y 轴，0° 为正前方）各方位的直达声相位差：A x 2 x 256 x (M-1)，参考麦为第 0 路。"""
    mic_y = np.asarray(mic_y, float); f = np.arange(1, NF + 1) * FS / NFFT
    # 声源在 az 方向时，坐标越靠近声源的麦越早到：m 路相对第 0 路超前 (y_m - y_0) sin(az) / c
    lead = (mic_y[1:] - mic_y[0])[None] * np.sin(np.deg2rad(np.asarray(az_deg, float)))[:, None] / c      # A x (M-1)
    ph = 2 * np.pi * f[None, :, None] * lead[:, None, :]
    return torch.from_numpy(np.stack([np.cos(ph), np.sin(ph)], 1).astype(np.float32))


def silent_target(mic_y, c=343.0):
    """没有声源时的目标：二维扩散场的相干函数 J0(2πfd/c)，虚部为 0（与官方相同）。2 x 256 x (M-1)。"""
    from scipy.special import j0
    mic_y = np.asarray(mic_y, float); f = np.arange(1, NF + 1) * FS / NFFT
    r = j0(2 * np.pi * f[:, None] * np.abs(mic_y[1:] - mic_y[0])[None] / c)
    return torch.from_numpy(np.stack([r, np.zeros_like(r)]).astype(np.float32))


def pit_mse(pred, tgt):
    """两条轨迹逐帧取误差较小的配对（与官方相同）。pred、tgt: B x T x 2 x 2 x F x P。"""
    e = lambda p, g: ((p - g) ** 2).mean((-1, -2, -3))                           # B x T
    a = e(pred[:, :, 0], tgt[:, :, 0]) + e(pred[:, :, 1], tgt[:, :, 1])
    b = e(pred[:, :, 0], tgt[:, :, 1]) + e(pred[:, :, 1], tgt[:, :, 0])
    return torch.minimum(a, b).mean() / 2


def spectrum(pred, tmpl):
    """pred: B x T x K x 2 x F x P，tmpl: A x 2 x F x P → 与各方位模板的相似度 B x T x K x A（完全一致为 1）。"""
    s = tmpl.shape; n = s[2] * s[3]
    return torch.matmul(pred.flatten(3), tmpl.flatten(1).t()) / n
