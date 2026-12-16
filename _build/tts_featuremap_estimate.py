"""TTS 三个模型推理时的内存估算：最大 feature map（单个中间激活张量）、KV cache、权重。

口径（mentor 2026-12-16：“算一下这 3 个大模型的内存，就是最大的 feature map”）：
- feature map = 一个算子的输出张量（含注意力分数矩阵）；batch 1，只列推理；不含声音克隆前端（说话人向量、参考音编码）。
- 场景：零样本克隆，参考音 3 秒（参考文本约 12 字），目标文本约 4 字 / 秒。
- 两种长度：
  A「1 秒音频」：解码 / 声码部分一次处理 1 秒新音频，无历史缓存；便于横向比较。
  B「流式一包」：按各模型代码里的实际调用方式（见 SCEN_B 注释）。
- 另列“最坏情况”：CosyVoice3 10 秒整句流式的最后一包；Qwen3-TTS 开源 chunked_decode 的一次调用（300 帧 + 25 帧上下文）。
- 字节：INT8 = 1 字节 / 数，FP16 = 2 字节 / 数。
维度取自各模型 config 与源码（03_TTS大模型/资料/模型配置/）。
"""
import math

# ---------------------------------------------------------------- 场景参数
REF_SEC = 3.0            # 参考音长度
TXT_PER_SEC = 4          # 中文约 4 字 / 秒，按 1 字 ≈ 1 token
REF_TXT = 12             # 参考文本 token 数

# prefill 长度（估算）
L_PRE = {
    # [sos] + 参考文本 + 目标文本 + [task] + 参考音语音 token（25 Hz）
    "CosyVoice3": 1 + REF_TXT + TXT_PER_SEC + 1 + int(REF_SEC * 25),
    # 角色 3 + codec 前缀约 6 + codec bos 1 + 参考音码本帧（12.5 Hz）；文本叠加在码本位置上（流式 ICL 模式）
    "Qwen3-TTS-12Hz": 3 + 6 + 1 + math.ceil(REF_SEC * 12.5),
    # 指令模板约 50 + 参考文本 + 目标文本 + 参考音帧（12.5 Hz）+ 起止标记
    "MOSS-TTS-Nano": 50 + REF_TXT + TXT_PER_SEC + math.ceil(REF_SEC * 12.5) + 2,
}


def T(module, name, shape, note=""):
    return dict(module=module, name=name, shape=tuple(shape), n=math.prod(shape), note=note)


# ---------------------------------------------------------------- CosyVoice3
def cosyvoice3(new_tok, hift_mel, dit_tok_total, ctx):
    """new_tok：本次 LLM 生成 token 数；dit_tok_total：本次 flow 处理的语音 token 总数（不含参考音）；
    hift_mel：本次进 HiFT 的 mel 帧数；ctx：LLM 当前上下文长度。"""
    d, ffn, H, kvh, hd = 896, 4864, 14, 2, 64
    Lp = L_PRE["CosyVoice3"]
    out = [
        T("LLM prefill", "FFN 中间层（gate / up，各一份）", (Lp, ffn)),
        T("LLM prefill", "注意力分数 QKᵀ", (H, Lp, Lp)),
        T("LLM 每步", "FFN 中间层", (1, ffn)),
        T("LLM 每步", "输出 logits", (1, 6761)),
        T("LLM 每步", "注意力分数", (H, 1, ctx)),
    ]
    prompt_mel = int(REF_SEC * 50)
    Tm = prompt_mel + 2 * dit_tok_total            # DiT 序列长度（mel 帧，含参考音）
    B = 2                                          # CFG：有条件 / 无条件拼成 batch 2（flow_matching.py）
    out += [
        T("Flow 编码", "PreLookahead 卷积 80→1024", (1024, dit_tok_total + int(REF_SEC * 25))),
        T("Flow DiT", "输入拼接 [x, cond, μ, spk]", (B, 320, Tm), "CFG 两路拼 batch 2"),
        T("Flow DiT", "隐状态 / Q / K / V（每个）", (B, Tm, 1024)),
        T("Flow DiT", "注意力分数 QKᵀ（16 头）", (B, 16, Tm, Tm), "序列含 3 秒参考音的 mel"),
        T("Flow DiT", "FFN 中间层", (B, Tm, 2048)),
    ]
    n = hift_mel
    out += [
        T("HiFT", "F0 预测 Conv1d", (512, n)),
        T("HiFT", "NSF 谐波源（9 路正弦）", (9, n * 480)),
        T("HiFT", "源信号 STFT", (18, n * 120 + 1)),
        T("HiFT", "conv_pre", (512, n)),
        T("HiFT", "上采样 1 级（×8）输出 / ResBlock", (256, n * 8)),
        T("HiFT", "上采样 2 级（×5）输出 / ResBlock", (128, n * 40)),
        T("HiFT", "上采样 3 级（×3）输出 / ResBlock", (64, n * 120)),
        T("HiFT", "conv_post（幅度 + 相位）", (18, n * 120)),
        T("HiFT", "iSTFT 输出波形", (1, n * 480)),
    ]
    return out


# ---------------------------------------------------------------- Qwen3-TTS-12Hz
def qwen3(frames, ctx):
    """frames：codec 解码器一次处理的帧数（12.5 Hz）；ctx：talker 当前上下文长度。"""
    Lp = L_PRE["Qwen3-TTS-12Hz"]
    out = [
        T("Talker prefill", "文本嵌入（查表后，2048 维）", (Lp, 2048)),
        T("Talker prefill", "Q 投影（16 头 × 128）", (Lp, 2048)),
        T("Talker prefill", "FFN 中间层", (Lp, 3072)),
        T("Talker prefill", "注意力分数", (16, Lp, Lp)),
        T("Talker 每步", "FFN 中间层", (1, 3072)),
        T("Talker 每步", "注意力分数", (16, 1, ctx)),
        T("Talker 每步", "输出 logits", (1, 3072)),
        T("MTP 每步", "FFN 中间层", (1, 3072)),
        T("MTP 每步", "注意力分数（≤17 位置）", (16, 1, 17)),
        T("MTP 每步", "码本 logits", (1, 2048)),
    ]
    F = frames
    win = min(F, 72)
    out += [
        T("Codec 解码", "码本反量化 + Conv1d（512）", (512, F)),
        T("Codec 解码", "pre_conv（1024）", (1024, F)),
        T("Codec 解码", "transformer 注意力分数（滑窗 72）", (16, F, win)),
        T("Codec 解码", "transformer FFN 中间层", (F, 1024)),
        T("Codec 解码", "上采样 ×2 + ConvNeXt 点卷积（4096）", (2 * F, 4096)),
        T("Codec 解码", "上采样 ×4 + ConvNeXt 点卷积（4096）", (4 * F, 4096)),
        T("Codec 解码", "Conv1d 1024→1536", (1536, 4 * F)),
        T("Codec 解码", "1 级（×8）转置卷积 / 残差单元", (768, 32 * F)),
        T("Codec 解码", "2 级（×5）转置卷积 / 残差单元", (384, 160 * F)),
        T("Codec 解码", "3 级（×4）转置卷积 / 残差单元", (192, 640 * F)),
        T("Codec 解码", "4 级（×3）转置卷积 / 残差单元", (96, 1920 * F)),
        T("Codec 解码", "输出波形", (1, 1920 * F)),
    ]
    return out


# ---------------------------------------------------------------- MOSS-TTS-Nano
MOSS_STAGES = [  # (位置率倍数 = 每帧位置数, 输入维, 输出维, 层数, 上下文秒数)
    (4, 192, 768, 4, 10.0),
    (8, 384, 768, 2, 8.0),
    (16, 384, 768, 2, 6.0),
    (32, 384, 240, 4, 4.0),
]


def moss(frames, ctx, streaming):
    """frames：tokenizer 解码器一次处理的帧数（12.5 Hz）；streaming=True 时注意力键长取满缓存窗口。"""
    Lp = L_PRE["MOSS-TTS-Nano"]
    out = [
        T("全局 prefill", "FFN 中间层", (Lp, 3072)),
        T("全局 prefill", "注意力分数", (12, Lp, Lp)),
        T("全局每步", "FFN 中间层", (1, 3072)),
        T("全局每步", "注意力分数", (12, 1, ctx)),
        T("局部每次", "FFN 中间层（≤17 位置，无 KV cache）", (17, 3072)),
        T("局部每次", "文本槽位 logits", (1, 16384)),
    ]
    F = frames
    out += [
        T("Tokenizer 解码", "量化器 1×1 投影（512）", (512, F)),
        T("Tokenizer 解码", "output_proj（768）", (768, F)),
    ]
    for i, (r, din, dout, _, sec) in enumerate(MOSS_STAGES, 1):
        P = r * F
        keys = int(sec * 12.5 * r) if streaming else P
        out += [
            T("Tokenizer 解码", f"第 {i} 段输入（{din} 维）", (P, din)),
            T("Tokenizer 解码", f"第 {i} 段注意力分数（4 头）", (4, P, keys),
              f"键长 = 缓存窗口 {sec:g} 秒" if streaming else ("键长 = 本次位置数" if P <= sec * 12.5 * r else f"键长 = 整句位置数（{sec:g} 秒窗口只作掩码）")),
            T("Tokenizer 解码", f"第 {i} 段 FFN 中间层", (P, 1024)),
            T("Tokenizer 解码", f"第 {i} 段输出（{dout} 维）", (P, dout)),
        ]
    out.append(T("Tokenizer 解码", "输出波形（双声道交织）", (1, 7680 * F)))
    return out


# ---------------------------------------------------------------- KV cache 与权重
def kv_cache():
    """返回 {模型: [(名称, 元素数, 说明)]}，按场景 A（1 秒）上下文长度。"""
    cv_ctx = L_PRE["CosyVoice3"] + 25
    q_ctx = L_PRE["Qwen3-TTS-12Hz"] + math.ceil(12.5)
    m_ctx = L_PRE["MOSS-TTS-Nano"] + math.ceil(12.5)
    moss_tok = sum(layers * 2 * 256 * int(sec * 12.5 * r) for r, _, _, layers, sec in MOSS_STAGES)
    return {
        "CosyVoice3": [("LLM KV cache（24 层 × 2 KV 头 × 64）", 24 * 2 * 2 * 64 * cv_ctx, f"上下文 {cv_ctx}；每多 1 秒 +{24 * 2 * 128 * 25:,}")],
        "Qwen3-TTS-12Hz": [("Talker KV cache（28 层 × 8 KV 头 × 128）", 28 * 2 * 8 * 128 * q_ctx, f"上下文 {q_ctx}；每多 1 秒 +{int(28 * 2 * 1024 * 12.5):,}"),
                           ("MTP KV cache（5 层，每帧清空）", 5 * 2 * 1024 * 17, "")],
        "MOSS-TTS-Nano": [("全局 KV cache（12 层 × 12 头 × 64）", 12 * 2 * 768 * m_ctx, f"上下文 {m_ctx}；每多 1 秒 +{int(12 * 2 * 768 * 12.5):,}"),
                          ("Tokenizer 流式环形 KV 缓存（4 段，窗口 10 / 8 / 6 / 4 秒）", moss_tok, "流式稳态占满")],
    }


PARAMS_B = {"CosyVoice3": 0.86, "Qwen3-TTS-12Hz": 1.03, "MOSS-TTS-Nano": 0.14}   # 与算子分析参数一致（估算）
EMB_B = {"CosyVoice3": 0.14, "Qwen3-TTS-12Hz": 0.31, "MOSS-TTS-Nano": 0.0}       # 只查表的文本嵌入表


# ---------------------------------------------------------------- 场景
def scenarios():
    cv_ctx1 = L_PRE["CosyVoice3"] + 25
    q_ctx1 = L_PRE["Qwen3-TTS-12Hz"] + 13
    m_ctx1 = L_PRE["MOSS-TTS-Nano"] + 13
    return {
        "A": {  # 1 秒音频
            "CosyVoice3": cosyvoice3(25, 50, 25, cv_ctx1),
            "Qwen3-TTS-12Hz": qwen3(12.5, q_ctx1),
            "MOSS-TTS-Nano": moss(12.5, m_ctx1, streaming=False),
        },
        "B": {  # 流式一包
            # CosyVoice3：首包 25 token + 前瞻 3；flow 处理“参考音 + 至今全部 token”；HiFT 处理新 mel 50 帧 + 缓存 8 帧
            "CosyVoice3": cosyvoice3(25, 58, 28, cv_ctx1),
            # Qwen3：一包 4 帧（报告）；开源代码无真流式，按 chunked_decode 的做法带 25 帧左上下文重算 → 29 帧（判断）
            "Qwen3-TTS-12Hz": qwen3(29, q_ctx1),
            # MOSS：官方 ONNX 流式每次最多 8 帧，注意力键长取满缓存窗口（稳态）
            "MOSS-TTS-Nano": moss(8, m_ctx1, streaming=True),
        },
        "W": {  # 最坏情况
            # CosyVoice3：10 秒整句流式最后一包，flow 重算全部 250 token + 前瞻 3，HiFT 处理 100 token 对应的 200 mel + 8
            "CosyVoice3": cosyvoice3(25, 208, 253, L_PRE["CosyVoice3"] + 40 + 250),
            # Qwen3：开源 chunked_decode（每块最多 300 帧 + 25 帧左上下文），10 秒 = 125 帧，一块解完
            "Qwen3-TTS-12Hz": qwen3(125, L_PRE["Qwen3-TTS-12Hz"] + 125),
            # MOSS：默认推理（不开流式解码）整句一次送入 codec；非流式注意力按整句位置数算，窗口只作掩码
            "MOSS-TTS-Nano": moss(125, L_PRE["MOSS-TTS-Nano"] + 125, streaming=False),
        },
    }


def qwen3_stateful_packet():
    """Qwen3 若改成带状态的流式卷积（每包只算新 4 帧）时的最大 feature map。"""
    return top(qwen3(4, L_PRE["Qwen3-TTS-12Hz"] + 13))[0]


SCEN_NAME = {"A": "1 秒音频", "B": "流式一包", "W": "最坏情况"}
SCEN_DESC = {
    "A": "解码 / 声码部分一次处理 1 秒新音频，无历史缓存；CosyVoice3 的 flow 按设定带 3 秒参考音",
    "B": "CosyVoice3：首包 25 token；Qwen3-TTS：一包 4 帧 + 25 帧左上下文重算；MOSS-TTS-Nano：一次 8 帧，KV 缓存占满",
    "W": "10 秒整句一次处理：CosyVoice3 为流式最后一包（flow 重算整句）；Qwen3-TTS 为开源 chunked_decode 一块 125 帧；MOSS-TTS-Nano 为默认整句解码 125 帧",
}


def top(ts, k=1):
    return sorted(ts, key=lambda t: -t["n"])[:k]


def fmt_n(n):
    return f"{n / 1e6:.2f} M" if n >= 1e5 else f"{n / 1e3:.0f} K"


def fmt_b(n):
    mb = n / 2 ** 20
    return f"{mb:.2f} MB" if mb >= 0.1 else f"{n / 1024:.0f} KB"


def shape_str(s):
    return " × ".join(f"{x:g}" for x in s)


if __name__ == "__main__":
    for key, sc in scenarios().items():
        print(f"\n===== {SCEN_NAME[key]}：{SCEN_DESC[key]}")
        for m, ts in sc.items():
            print(f"-- {m}")
            for t in top(ts, 4):
                print(f"   {t['module']:<14} {t['name']:<34} {shape_str(t['shape']):<24} {fmt_n(t['n']):>9}  INT8 {fmt_b(t['n']):>9}  FP16 {fmt_b(2 * t['n']):>9}  {t['note']}")
    print("\n===== KV cache（场景 A 上下文）与权重")
    for m, rows in kv_cache().items():
        for name, n, note in rows:
            print(f"   {m:<16} {name:<44} {fmt_n(n):>9}  INT8 {fmt_b(n):>9}  FP16 {fmt_b(2 * n):>9}  {note}")
        print(f"   {m:<16} 权重 {PARAMS_B[m]:.2f}B（其中只查表的文本嵌入 {EMB_B[m]:.2f}B）  INT8 {PARAMS_B[m] * 1e9 / 2**20:,.0f} MB  FP16 {2 * PARAMS_B[m] * 1e9 / 2**20:,.0f} MB")
    print("\nprefill 长度（估算）:", L_PRE)
