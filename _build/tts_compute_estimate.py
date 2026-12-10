"""估算三个 TTS 模型各模块“每生成 1 秒音频”的计算量（GFLOPs），并给出语音 token 信息量。

口径（估算）：每个权重在每个时间位置上算 1 次乘加 = 2 FLOPs；卷积按 输入通道 × 输出通道 × 核长 × 输出帧率；
转置卷积按 输入帧率计；不含注意力随序列长度增长的 QKᵀ / PV 项、归一化与激活（量级小于矩阵乘）。
结构与维度取自各模型 config 与推理源码（与 tts_operator_data.py 的逐层 workflow 一致）。
运行：python _build/tts_compute_estimate.py  → 打印 Markdown 表；build_tts_operator_md.py 会调用 rows()。
"""
import math

G = 1e9


def tf_layer(d, nh, nkv, hd, ff, gated=True):
    """一层 transformer 的矩阵乘权重数（QKV + O + FFN）。"""
    return d * nh * hd + 2 * d * nkv * hd + nh * hd * d + (3 if gated else 2) * d * ff


def conv(cin, cout, k, rate):
    return 2 * cin * cout * k * rate


def cosyvoice3():
    llm = 24 * tf_layer(896, 14, 2, 64, 4864) + 896 * 6761          # 层 + 语音输出头
    llm_f = 2 * llm * 25                                             # 25 步 / 秒
    flow_enc = conv(80, 1024, 4, 25) + conv(1024, 80, 3, 25)         # 25 Hz，每段 1 次
    d = 1024
    dit_layer = 4 * d * d + 2 * d * 2048 + d * 6 * d                 # 注意力 + FFN + adaLN
    dit = 22 * dit_layer + 320 * d + 2 * d * 64 * 31 + d * 80        # 输入投影、位置卷积、输出
    dit_f = 2 * dit * 50 * 20                                        # 50 mel 帧 / 秒 × 20 次前向
    # HiFT（50 Hz mel → ×8 → ×5 → ×3 → iSTFT hop 4 → 24 kHz）
    h = conv(80, 512, 5, 50)                                         # conv_pre
    h += conv(80, 512, 4, 50) + 4 * conv(512, 512, 3, 50)            # F0 预测 5 层
    rates, chans, ups, kus = [400, 2000, 6000], [256, 128, 64], [8, 5, 3], [16, 11, 7]
    cin = 512
    for r, c, u, ku in zip(rates, chans, ups, kus):
        h += 2 * cin * c * ku * (r // u)                             # 转置卷积，按输入帧率
        h += sum(6 * conv(c, c, k, r) for k in (3, 7, 11))           # 3 个 ResBlock，每个 3 组 × 2 个卷积
        cin = c
    for r, c, k in zip(rates, chans, (7, 7, 11)):                    # 源信号分支：每级 1 个 ResBlock
        h += 6 * conv(c, c, k, r)
    h += conv(64, 18, 7, 6000)                                       # conv_post
    return [("LLM 自回归（25 步）", llm_f), ("Flow 编码", flow_enc), ("Flow matching：DiT × 20 次", dit_f), ("HiFT 声码器", h)]


def qwen3():
    talker = 28 * tf_layer(1024, 16, 8, 128, 3072) + 1024 * 3072
    mtp = 5 * tf_layer(1024, 16, 8, 128, 3072) + 1024 * 2048
    t_f, m_f = 2 * talker * 12.5, 2 * mtp * 187.5
    dec = 2 * (8 * tf_layer(512, 16, 16, 64, 1024) + 2 * 1024 * 512) * 12.5
    lat = 1024
    for r_in in (12.5, 25):                                          # 2 × [转置卷积 ×2 + ConvNeXt]
        dec += 2 * lat * lat * 2 * r_in + 2 * (lat * 7 + 8 * lat * lat) * r_in * 2
    dec += conv(1024, 1536, 7, 50)
    ch, r = 1536, 50
    for u in (8, 5, 4, 3):
        o = ch // 2
        dec += 2 * ch * o * 2 * u * r                                # 转置卷积，核长 2u，按输入帧率
        r *= u
        dec += 3 * (conv(o, o, 7, r) + conv(o, o, 1, r))             # 3 个残差单元
        ch = o
    dec += conv(96, 1, 7, 24000)
    return [("Talker 自回归（12.5 步）", t_f), ("MTP 码本预测（187.5 步）", m_f), ("Codec 解码", dec)]


def moss():
    glob = 12 * tf_layer(768, 12, 12, 64, 3072, gated=False)
    g_f = 2 * glob * 12.5
    loc = tf_layer(768, 12, 12, 64, 3072, gated=False)
    positions = sum(range(1, 18))                                    # 每帧 17 次前向，不用 KV cache，第 n 次算 n 个位置
    l_f = 2 * loc * positions * 12.5 + 2 * (768 * 16384 + 16 * 768 * 1024) * 12.5
    tok = 2 * (16 * 8 * 512 + 512 * 768) * 12.5
    stages = [(4, 192, 768, 50), (2, 384, 768, 100), (2, 384, 768, 200), (4, 384, 240, 400)]
    for n, cin, cout, r in stages:
        tok += 2 * (n * tf_layer(256, 4, 4, 64, 1024, gated=False) + cin * 256 + 256 * cout) * r
    return [("全局 transformer（12.5 步）", g_f), ("局部 transformer（212.5 次）", l_f), ("音频 tokenizer 解码", tok)]


TOKENS = [
    # 模型, token 形式, 每秒 token, bit/秒, 声学细节在哪生成
    ("CosyVoice3", "单码本语义 token，6561 类", "25", 25 * math.log2(6561),
     "flow matching（连续生成 mel）+ 声码器"),
    ("Qwen3-TTS-12Hz", "16 码本 RVQ 声学 token，每码本 2048 类", "200", 12.5 * 16 * math.log2(2048),
     "MTP 帧内逐个码本自回归"),
    ("MOSS-TTS-Nano", "16 码本 RLFQ 声学 token，每码本 1024 类", "200", 12.5 * 16 * math.log2(1024),
     "局部 transformer 帧内逐个码本自回归"),
]


def rows():
    out = []
    for name, parts in (("CosyVoice3", cosyvoice3()), ("Qwen3-TTS-12Hz", qwen3()), ("MOSS-TTS-Nano", moss())):
        tot = sum(v for _, v in parts)
        out.append((name, [(k, v / G) for k, v in parts], tot / G))
    return out


if __name__ == "__main__":
    for name, parts, tot in rows():
        print(name, " ; ".join(f"{k} {v:.1f}" for k, v in parts), f"| 合计 {tot:.0f} GFLOPs/秒音频")
    for t in TOKENS:
        print(t[0], f"{t[3]:.0f} bit/s")
