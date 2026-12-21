"""TTS 小模型候选（总参数 ≤ 0.5B、≤ 24 kHz、单声道）的数据：参数拆分、效果、算子、逐层 workflow。

被 plot_tts_small_candidates.py 和 build_tts_small_candidates_pptx.js（经 JSON）使用。
口径：
- 参数单位 M（百万）。“事实”= 论文表格 / 权重元数据 / 源码配置逐层累加且与论文对上；“估算”= 按源码结构换算，未拿到权重核对。
- “合成路径”= 音色缓存后每句都要跑的部分；“全部组件”= 再加只在注册音色时跑一次的参考音编码器 / 说话人编码器。
- 效果数字为 Seed-TTS-eval 中文测试集（test-zh）CER 与 SIM，各自来源见 SRC；不同论文复现的数字略有出入，只作量级比较。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tts_operator_data import IO, L, R, WORKFLOW  # noqa: E402

# ---------------------------------------------------------------- 1. 参数拆分（M）
# 每个模型：标称、组件列表 (名称, 类别, M, 口径)。类别：lm / flow / dec / ref
CAT_NAME = {
    "lm": "主干 LM（含文本嵌入表）",
    "flow": "Flow（流匹配，多步迭代）",
    "dec": "波形解码器（codec / VAE / 声码器）",
    "ref": "参考音编码（每个音色只跑 1 次）",
}


def llama_layer(d, heads, kv, ffn, head_dim=None):
    hd = head_dim or d // heads
    attn = d * heads * hd + 2 * d * kv * hd + heads * hd * d
    return attn + 3 * d * ffn + 2 * d


M5_BACKBONE = 8 * llama_layer(512, 8, 2, 2048) / 1e6          # 30.4
M5_LOCAL = 5 * llama_layer(512, 8, 2, 2048) / 1e6             # 19.0
M5_AUDIO_EMB_HEADS = (2051 * 16 * 512 + 15 * 512 * 2051 + 512 * 2051 + 512 * 512) / 1e6   # 33.9
M5_TEXT_EMB = 128256 * 512 / 1e6                              # 65.7（Llama 3 词表，论文附录 A.2）

MODELS = {
    "Qwen3-TTS-12Hz-0.6B": {
        "role": "对照", "nominal": "0.6B", "sr": "24 kHz 单声道", "license": "Apache-2.0",
        "parts": [
            ("talker 28 层 + MTP 5 层 + 说话人编码器等", "lm", 603.4, "事实"),
            ("文本嵌入表（15 万词）", "lm", 311.2, "事实"),
            ("codec 解码器", "dec", 113.6, "估算"),
            ("codec 编码器", "ref", 57.0, "估算"),
        ],
    },
    "CosyVoice3-0.5B": {
        "role": "对照", "nominal": "0.5B", "sr": "24 kHz 单声道", "license": "Apache-2.0",
        "parts": [
            ("LLM 24 层（含 0.14B 文本嵌入）", "lm", 510.0, "估算"),
            ("Flow DiT 22 层", "flow", 330.0, "估算"),
            ("HiFT 声码器", "dec", 20.0, "估算"),
        ],
    },
    "MOSS-TTS-Nano": {
        "role": "对照", "nominal": "0.1B", "sr": "48 kHz 双声道", "license": "Apache-2.0",
        "parts": [
            ("全局 12 层 + 局部 1 层", "lm", 117.0, "事实"),
            ("tokenizer 解码器（含量化器）", "dec", 11.5, "事实"),
            ("tokenizer 编码器", "ref", 10.5, "事实"),
        ],
    },
    "CuteTTS-distill": {
        "role": "候选", "nominal": "0.2B（约 230M）", "sr": "24 kHz 单声道", "license": "Apache-2.0",
        "parts": [
            ("LM 7 层（Qwen3-0.6B 结构）", "lm", 126.9, "事实"),
            ("Patch 编码器 2 层", "lm", 31.0, "事实"),
            ("Flow 头 AudioDiT 4 层", "flow", 73.6, "事实"),
            ("AudioVAE 解码器", "dec", 45.8, "事实"),
            ("AudioVAE 编码器", "ref", 82.1, "事实"),
            ("说话人编码器 ECAPA", "ref", 10.0, "估算"),
        ],
    },
    "Hojo-TTS-Light V2": {
        "role": "候选", "nominal": "约 100M（主干 80M）", "sr": "24 kHz 单声道", "license": "Apache-2.0",
        "parts": [
            ("LM 7 层（Qwen3-0.6B 剪枝）", "lm", 86.5, "事实"),
            ("Flow 头 DiT 4 层", "flow", 70.5, "事实"),
            ("AudioVAE 解码器", "dec", 45.8, "估算"),
            ("AudioVAE 编码器", "ref", 82.1, "估算"),
            ("说话人编码器 ECAPA", "ref", 10.0, "估算"),
        ],
    },
    "M5-TTS": {
        "role": "候选", "nominal": "50M（LM，不含 codec）", "sr": "24 kHz 单声道", "license": "代码 / codec Apache-2.0；权重【待确认】",
        "parts": [
            ("时间主干 8 层 + 局部 MTP 5 层", "lm", round(M5_BACKBONE + M5_LOCAL, 1), "事实"),
            ("码本嵌入 + 16 个码本头", "lm", round(M5_AUDIO_EMB_HEADS, 1), "事实"),
            ("文本嵌入表（Llama 3 词表）", "lm", round(M5_TEXT_EMB, 1), "估算"),
            ("codec 解码器（Qwen3-TTS 12Hz）", "dec", 113.6, "估算"),
            ("codec 编码器", "ref", 57.0, "估算"),
        ],
    },
    "ZipVoice": {
        "role": "候选", "nominal": "123M", "sr": "24 kHz 单声道", "license": "Apache-2.0",
        "parts": [
            ("文本编码器 + Flow 解码器（Zipformer）", "flow", 122.7, "事实"),
            ("Vocos 声码器", "dec", 13.5, "事实"),
        ],
    },
}


def totals(name):
    parts = MODELS[name]["parts"]
    synth = sum(p[2] for p in parts if p[1] != "ref")
    full = sum(p[2] for p in parts)
    return synth, full


# ---------------------------------------------------------------- 2. 效果（Seed-TTS-eval 中文）
QUALITY = {   # name: (CER %, SIM, 来源)
    "Qwen3-TTS-12Hz-0.6B": (0.92, None, "Qwen3-TTS 技术报告 arXiv:2601.15621（SIM 未给 0.6B 的中文值；1.7B 为 0.770）"),
    "CosyVoice3-0.5B": (1.16, 0.780, "CosyVoice 3 论文 arXiv:2505.17589"),
    "MOSS-TTS-Nano": (3.13, 0.643, "CuteTTS README 复测（Hojo 论文复测 2.97 / 0.642）"),
    "CuteTTS-distill": (1.47, 0.756, "CuteTTS 论文 arXiv:2608.08638 / README（基础版 1.41 / 0.778）"),
    "Hojo-TTS-Light V2": (1.19, 0.754, "Hojo-TTS-Light V2 论文 arXiv:2612.20795（10 步；1 步蒸馏版 CER 1.13）"),
    "M5-TTS": (1.37, 0.647, "M5-TTS 论文 arXiv:2611.10162（SIM 为 Hojo 论文对开源权重的复测）"),
    "ZipVoice": (1.40, 0.751, "ZipVoice 论文 arXiv:2506.13053 / CuteTTS README"),
}

# ---------------------------------------------------------------- 3. 部署相关事实
DEPLOY = {
    "CuteTTS-distill": "第三方已整模型移植到 AX650 NPU（9 个子图全上 NPU，U16 激活 / S8 权重）：流式首包 0.48 s、RTF 0.47–0.63",
    "Hojo-TTS-Light V2": "官方 ONNX CPU：Xeon 4 线程首包 105 ms、RTF 0.71（1 步蒸馏）",
    "M5-TTS": "官方 ONNX CPU：Xeon 4 核首包 225 ms、RTF 0.653；有 Android ONNX 示例",
    "ZipVoice": "官方 ONNX / INT8 CPU；整句非自回归，不能边生成边播",
}

# ---------------------------------------------------------------- 4. 新算子（相对已分析的 Qwen3-TTS / CosyVoice3 / MOSS 三模型算子表）
NEW_OPS = {
    "M5-TTS": [],
    "CuteTTS-distill": ["Snake（无 β 的 SnakeBeta）"],
    "Hojo-TTS-Light V2": ["Snake（无 β 的 SnakeBeta）"],
    "ZipVoice": ["BiasNorm", "SwooshL / SwooshR 激活", "NonlinAttention", "相对位置注意力（Zipformer 版）",
                 "时间降采样（softmax 加权平均）/ 升采样（重复）", "Bypass（可学习插值残差）"],
}

# ---------------------------------------------------------------- 5. 逐层 workflow（画法同算子分析：绿框模块、灰框算子、黄标签维度、橙框重复）
LLAMA_M5 = [
    L("RMSNorm", "512"), L("Linear Q / K / V", "512/128/128"), L("RoPE"),
    L("注意力 GQA 8/2（KV cache）"), L("Linear O + Add", "512"),
    L("RMSNorm", "512"), L("SwiGLU", "2048"), L("Linear + Add", "512"),
]
QWEN_CODEC = WORKFLOW["Qwen3-TTS-12Hz-0.6B-Base"]["modules"][2][1]

DIT_LAYER = [
    L("Linear 音色 → shift / scale / gate", "6×1024"),
    L("RMSNorm ⊙(1+scale)+shift", "1024"),
    L("Linear Q / K / V", "1024/128/128"), L("RoPE"), L("注意力 GQA 16/2（双向）"),
    L("Linear O ⊙ gate + Add", "1024"),
    L("RMSNorm ⊙(1+scale)+shift", "1024"),
    L("SwiGLU", "4096"), L("Linear ⊙ gate + Add", "1024"),
]
VAE_ENC = [
    IO("参考音 24 kHz"),
    L("因果 Conv1d k=7", "128"),
    R("× 4 级（÷3, ÷5, ÷8, ÷16）", [
        L("3 × [Snake → 深度空洞 Conv1d k=7（1/3/9）→ Snake → Conv1d 1×1 → Add]"),
        L("Snake → 跨步 Conv1d k=2s", "256/512/1024/2048"),
    ]),
    L("Conv1d k=3（取均值 μ）", "64"),
    IO("参考 latent（12.5 Hz）"),
    ("ion", "参考音 16 kHz（音色支路）", None),
    L("log-mel（STFT 512 点）", "80"),
    L("ECAPA：Conv1d → 3 × SE-Res2Block → 注意力统计池化 → Linear", "256"),
    IO("音色向量 256 维"),
]
VAE_DEC = [
    IO("latent 64 维 × 12.5 Hz"),
    L("反归一化 x / s - b", "64"),
    L("深度 Conv1d k=7 → Conv1d 1×1", "1536"),
    R("× 4 级（×16, ×8, ×5, ×3）", [
        L("Snake"), L("因果 ConvTranspose1d k=2s", "768/384/192/96"),
        L("3 × [Snake → 深度空洞 Conv1d k=7（1/3/9）→ Snake → Conv1d 1×1 → Add]"),
    ]),
    L("Snake → Conv1d k=7", "1"),
    L("Tanh", "1"),
    IO("波形 24 kHz（每帧 1920 点）"),
]

FLOW_COLOR = "#C9B6E8"   # flow 模块用浅紫底，和其他模块区分

WORKFLOW_SMALL = {
    "CuteTTS-distill": {
        "title": "CuteTTS-distill 推理 workflow（24 kHz 单声道；每 1 秒音频：LM 6.25 步、Flow 头 25 次、VAE 解码 1 次）",
        "modules": [
            ("① 参考音编码\n每个音色 1 次（可缓存）", VAE_ENC, None),
            ("② Patch 编码 + LM 自回归\n6.25 步 / 秒（1 步 = 2 帧 latent）", [
                IO("文本 token + 参考 latent + 上一 patch"),
                L("文本 Embedding（16385 词）", "1024"),
                L("音色 Linear", "1024"),
                R("× 2 层 Patch 编码器（双向）", [
                    L("RMSNorm"), L("注意力 GQA 16/2 + RoPE", "1024"), L("SwiGLU", "4096"),
                ]),
                L("取 CLS token", "1024"),
                R("× 7 层（Qwen3-0.6B 结构）", [
                    L("RMSNorm", "1024"), L("Linear Q / K / V", "2048/1024/1024"),
                    L("Q / K 的 RMSNorm", "128"), L("RoPE"),
                    L("注意力 GQA 16/8（KV cache）"), L("Linear O + Add", "1024"),
                    L("RMSNorm", "1024"), L("SwiGLU", "3072"), L("Linear down + Add", "1024"),
                ]),
                L("RMSNorm", "1024"),
                L("Linear 停止头", "2"),
                IO("条件 h（每 patch 1 个）"),
            ], None),
            ("③ Flow 头 AudioDiT（flow matching）\n每 patch 循环 4 步 Euler", [
                IO("噪声 x（2 帧 × 64）+ h + 上一 patch + 音色"),
                L("时间 t → sin/cos → Linear → SiLU → Linear", "1024"),
                L("Linear 投影 x / h / 上一 patch，拼 5 token", "1024"),
                R("× 4 层 DiT（AdaLN-Zero）", DIT_LAYER),
                L("RMSNorm → Linear（速度 v）", "64"),
                L("Euler：x ← x + v·Δt（回到顶部，共 4 步）", "64"),
                IO("latent patch（2 帧 × 64）"),
            ], FLOW_COLOR),
            ("④ AudioVAE 解码\n因果卷积，流式", VAE_DEC, None),
        ],
    },
    "M5-TTS": {
        "title": "M5-TTS 推理 workflow（24 kHz 单声道；每 1 秒：主干 12.5 步、MTP 187.5 步、codec 1 次；结构同 Qwen3-TTS-12Hz）",
        "modules": [
            ("① 时间主干（Llama 结构）\n12.5 步 / 秒", [
                IO("文本 token + 上一帧 16 码本"),
                L("文本 Embedding（Llama 3 词表）", "512"),
                L("码本 Embedding × 16 → 求和", "512"),
                R("× 8 层", LLAMA_M5),
                L("RMSNorm → Linear 第 0 码本头", "2051"),
                L("采样", "1"),
                IO("第 0 码本（12.5 Hz）"),
            ], None),
            ("② 局部 MTP\n每帧 15 步", [
                IO("主干隐状态 + 已生成码本"),
                L("Linear 投影", "512"),
                L("码本 Embedding", "512"),
                R("× 5 层", LLAMA_M5),
                L("RMSNorm → 第 i 个码本头", "2051"),
                L("采样", "1"),
                IO("第 1~15 码本"),
            ], None),
            ("③ Codec 解码（同 Qwen3-TTS）\n因果流式，每 1 秒 1 次", QWEN_CODEC, None),
        ],
    },
    "ZipVoice": {
        "title": "ZipVoice 推理 workflow（24 kHz 单声道；整句非自回归：文本编码 1 次、Flow 解码器 16 次（蒸馏版 4~8 次）、Vocos 1 次）",
        "modules": [
            ("① 文本编码器（Zipformer）\n每句 1 次", [
                IO("prompt 文本 + 目标文本 token"),
                L("Embedding", "192"),
                R("× 4 层 Zipformer", [
                    L("BiasNorm"), L("FFN（SwooshL）", "512"),
                    L("相对位置注意力 4 头"), L("NonlinAttention"),
                    L("深度 Conv1d k=9", "192"), L("Bypass 残差"),
                ]),
                L("Linear", "100"),
                L("按语速平均展开到帧", "100"),
                IO("文本条件（帧级）"),
            ], None),
            ("② Flow 解码器（flow matching）\nZipformer，整句循环 16 步 Euler", [
                IO("噪声 x + 文本条件 + prompt mel"),
                L("Concat → Linear", "512"),
                L("时间 t → sin/cos → Linear → SwooshR → Linear", "512"),
                R("× 5 段（降采样 1/2/4/2/1）", [
                    L("降采样（softmax 加权平均）"),
                    L("2/2/4/4/4 层 Zipformer：FFN（SwooshL）+ 相对位置注意力 + NonlinAttention + 深度 Conv1d k=31/15/7", "512"),
                    L("升采样（重复）+ Bypass"),
                ]),
                L("Linear（速度 v）", "100"),
                L("CFG 合并 + Euler：x ← x + v·Δt（回到顶部，共 16 步）", "100"),
                IO("mel 100 维（93.75 帧 / 秒）"),
            ], FLOW_COLOR),
            ("③ Vocos 声码器\n每句 1 次", [
                IO("mel"),
                L("Conv1d k=7", "512"),
                L("LayerNorm", "512"),
                R("× 8 层 ConvNeXt", [
                    L("深度 Conv1d k=7", "512"), L("LayerNorm"),
                    L("Linear → GELU → Linear", "1536→512"), L("⊙γ + Add", "512"),
                ]),
                L("LayerNorm → Linear", "1026"),
                L("Exp（幅度）/ Cos · Sin（相位）", "513 复数"),
                L("iSTFT（N=1024, H=256）", "1"),
                IO("波形 24 kHz"),
            ], None),
        ],
    },
}

SRC = {
    "CuteTTS": "github.com/OPPO-Mente-Lab/CuteTTS；arXiv:2608.08638（表 8、9：VAE 127.9M、主干 228.6M / 蒸馏 231.8M）",
    "CuteTTS NPU 移植": "github.com/AXERA-TECH/CuteTTS.AXERA（docs/implementation.md）",
    "Hojo-TTS-Light V2": "github.com/HojoAI/Hojo-TTS-Light-V2；arXiv:2612.20795（表 1：LM 86.5M、DiT 70.5M）",
    "M5-TTS": "github.com/ASLP-lab/M5-TTS（m5/model/flavors.py、m5/codec_qwen12hz）；arXiv:2611.10162",
    "ZipVoice": "github.com/k2-fsa/ZipVoice；arXiv:2506.13053",
    "Qwen3-TTS": "arXiv:2601.15621；HF Qwen/Qwen3-TTS-12Hz-0.6B-Base 权重元数据",
}

if __name__ == "__main__":
    for n in MODELS:
        s, f = totals(n)
        q = QUALITY[n]
        print(f"{n:<22} 标称 {MODELS[n]['nominal']:<22} 合成路径 {s/1000:.2f}B  全部 {f/1000:.2f}B  CER {q[0]}  SIM {q[1]}")
