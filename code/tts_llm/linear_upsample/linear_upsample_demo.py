"""MOSS 解码器的“线性层 + 重排”上采样：最小复现、等价性验证、流式性质、内存对比。

只依赖 numpy。运行：python code/tts_llm/linear_upsample/linear_upsample_demo.py

1. moss_patched_decode   逐行照搬 MOSS 源码 PatchedPretransform.decode 的重排（只换顺序，无参数、无计算）
2. 验证：Linear(d_in → c·h) + 重排  ≡  ConvTranspose1d(d_in → c, kernel=h, stride=h)，误差 ~1e-15
3. 流式：核长 = 步长时，每段输出只依赖 1 帧输入；核长 > 步长时，边界处依赖 2 帧（要缓存上一帧）
4. 内存：8 kHz 声码器示意配置下，卷积逐级上采样 vs 线性头的最大 feature map
"""
import numpy as np

rng = np.random.default_rng(0)


# ---------------------------------------------------------------- 1. MOSS 源码里的重排
def moss_patched_decode(x, h):
    """MOSS: modeling_moss_audio_tokenizer.py, MossAudioTokenizerPatchedPretransform.decode
        b, dh, l = x.shape; d = dh // h
        x = x.reshape(b, d, h, l).permute(0, 1, 3, 2).reshape(b, d, l * h)
    输入 (b, d·h, l) → 输出 (b, d, l·h)：输出[c, t·h + j] = 输入[c·h + j, t]
    """
    b, dh, l = x.shape
    d = dh // h
    return x.reshape(b, d, h, l).transpose(0, 1, 3, 2).reshape(b, d, l * h)


def linear(x, W):
    """x: (b, d_in, T)；W: (d_out, d_in)，等价 nn.Linear(bias=False) 作用在通道维。"""
    return np.einsum("oi,bit->bot", W, x)


# ---------------------------------------------------------------- 2. 转置卷积（逐点定义，不借助框架）
def conv_transpose1d(x, Wt, stride):
    """x: (b, d_in, T)；Wt: (d_in, c, k)，与 PyTorch ConvTranspose1d 的权重排布相同，padding = 0。
    y[c, t·stride + j] += Σ_i x[i, t] · Wt[i, c, j]，j = 0..k-1（盖章：每帧在输出上盖一个长 k 的章，间隔 stride）。
    """
    b, d_in, T = x.shape
    _, c, k = Wt.shape
    y = np.zeros((b, c, (T - 1) * stride + k))
    for t in range(T):
        y[:, :, t * stride: t * stride + k] += np.einsum("bi,icj->bcj", x[:, :, t], Wt)
    return y


def check_equivalence(d_in=256, c=384, h=2, T=50):
    x = rng.standard_normal((1, d_in, T))
    W = rng.standard_normal((c * h, d_in)) / np.sqrt(d_in)        # 输出投影 Linear(256 → 768)
    y_moss = moss_patched_decode(linear(x, W), h)                  # MOSS：先线性、再重排
    Wt = W.reshape(c, h, d_in).transpose(2, 0, 1)                  # 同一组权重换个排布：Wt[i, c, j] = W[c·h + j, i]
    y_ct = conv_transpose1d(x, Wt, stride=h)                       # 核长 = 步长 = h 的转置卷积
    err = np.abs(y_moss - y_ct).max()
    print(f"[等价] Linear({d_in}→{c * h}) + 重排×{h}  vs  ConvTranspose1d({d_in}→{c}, k={h}, s={h})："
          f"输出 {y_moss.shape[1:]}，最大误差 {err:.1e}")
    return err


# ---------------------------------------------------------------- 3. 流式：每段输出依赖几帧输入
def receptive_frames(k, s, T=6, d_in=4, c=1):
    """改动第 t 帧输入，看输出哪些点变化，数出每个输出点依赖的输入帧数。"""
    Wt = rng.standard_normal((d_in, c, k))
    x = rng.standard_normal((1, d_in, T))
    base = conv_transpose1d(x, Wt, s)
    deps = np.zeros(base.shape[-1], dtype=int)
    for t in range(T):
        x2 = x.copy()
        x2[:, :, t] += 1.0
        deps += (np.abs(conv_transpose1d(x2, Wt, s) - base)[0, 0] > 1e-12)
    inner = deps[k: (T - 1) * s]                                   # 去掉首尾不完整的边
    return int(inner.max())


# ---------------------------------------------------------------- 4. 内存对比（每 1 秒音频的最大单张 feature map，元素数）
def peak_featuremap(stages):
    """stages: [(名字, 通道数, 每秒长度)]，返回最大的一项。"""
    return max(stages, key=lambda s: s[1] * s[2])


def memory_compare(fs=8000, hop=80, mel=80):
    fps = fs // hop                                                # 100 帧 / 秒
    # A. 卷积逐级上采样（HiFi-GAN 类，示意配置：通道 128 起每级减半，上采样 ×5 ×4 ×4 = 80）
    conv_stages = [("conv_pre", 128, fps), ("上采样 ×5", 64, fps * 5), ("上采样 ×4", 32, fps * 20),
                   ("上采样 ×4", 16, fps * 80), ("conv_post", 1, fs)]
    # B. MOSS / WaveNeXt 式：主干在帧率上算（同样 128 通道），最后 Linear(128 → hop) + 重排出采样点
    lin_stages = [("帧率主干", 128, fps), ("Linear 128→80（每帧 80 点）", hop, fps), ("重排后波形", 1, fs)]
    # C. MOSS 式逐级：100 → 200 → 400 帧 / 秒，每级 Linear + 重排 ×2，最后 Linear + 重排 ×20
    prog_stages = [("100 帧/秒", 128, fps), ("重排 ×2 → 200 帧/秒", 64, fps * 2),
                   ("重排 ×2 → 400 帧/秒", 64, fps * 4), ("Linear 64→20 + 重排 ×20", 1, fs)]
    rows = []
    for name, st in [("A 卷积逐级上采样（HiFi-GAN 类）", conv_stages), ("B 线性头（WaveNeXt / MOSS 末级）", lin_stages),
                     ("C MOSS 式逐级（帧率 ×2 ×2 后线性头）", prog_stages)]:
        n, ch, ln = peak_featuremap(st)
        rows.append((name, n, ch, ln, ch * ln))
    print(f"\n[内存] {fs // 1000} kHz、hop {hop}（{fps} 帧/秒）、主干 128 通道的示意配置，每 1 秒音频的最大单张 feature map：")
    for name, n, ch, ln, e in rows:
        print(f"   {name:<34} 最大在「{n}」 {ch} × {ln:>5} = {e / 1e3:7.1f} K 元素（INT8 {e / 1024:6.1f} KB）")
    print(f"   A / B = {rows[0][4] / rows[1][4]:.0f} 倍；A / C = {rows[0][4] / rows[2][4]:.1f} 倍")
    print("   线性头参数：128 × 80 = 10,240；同样主干下比卷积上采样栈少得多（示意配置，非我们现网）")
    return rows


if __name__ == "__main__":
    assert check_equivalence() < 1e-10
    assert check_equivalence(d_in=256, c=1, h=240, T=10) < 1e-10      # MOSS 末级：Linear(256→240) + 重排 ×240
    print(f"\n[流式] 核长 = 步长 = 4：每个输出点依赖 {receptive_frames(4, 4)} 帧输入（各段独立，不用缓存）")
    print(f"[流式] 核长 8 > 步长 4：每个输出点最多依赖 {receptive_frames(8, 4)} 帧输入（段间重叠相加，要缓存上一帧）")
    memory_compare()
