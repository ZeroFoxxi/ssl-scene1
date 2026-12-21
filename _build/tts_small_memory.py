"""TTS 小模型板端内存估算（沿用 12-16《TTS三模型推理内存估算.xlsx》的口径）

口径：
- 权重：INT8 每参数 1 字节（FP16 ×2）；权重可放片外按层读入，单列。
- KV cache：场景“10 秒回复”= 目标文本 40 字 + 10 个控制 token，语音 10 秒；克隆类另加 3 秒参考音 + 15 字参考文本。
  文本按 1 字 1 token（保守）。每 token KV 元素数 = 层数 × 2 × KV 头数 × head_dim。
- 局部 / 帧内 KV（M5 的 MTP、Libra 的残差码本预测）每帧清空，按一帧 16 个码本算。
- 流式状态：解码器为流式保留的卷积缓存 / 环形 KV。
- 最大 feature map：流式一包里单个算子的最大输出张量（INT8）。
- 不含克隆前端（参考音编码器、说话人编码器，只在注册音色时跑一次）。
结果写到 03_TTS大模型/选型调研/选型页/内存估算.json，由选型页读取。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_TTS大模型" / "选型调研" / "选型页" / "内存估算.json"
MB = 1024 * 1024
TXT, REF_TXT, SEC, REF_SEC = 50, 15, 10.0, 3.0


def kv(layers, kv_heads, head_dim):
    return layers * 2 * kv_heads * head_dim


M = []


def add(name, group, params_synth, kv_tok, rate, clone, local_kv=0, state=0, state_note="",
        fm=0.0, fm_note="", note="", basis="估算"):
    ctx = TXT + rate * SEC + (REF_TXT + rate * REF_SEC if clone else 0)
    kv_el = kv_tok * ctx
    M.append(dict(
        name=name, group=group,
        weights_mb=round(params_synth * 1e6 / MB, 1),
        ctx_tokens=round(ctx), kv_per_s_mb=round(kv_tok * rate / MB, 3),
        kv_mb=round((kv_el + local_kv) / MB, 2), local_kv_mb=round(local_kv / MB, 2),
        state_mb=round(state / MB, 2), state_note=state_note,
        fm_mb=round(fm, 2), fm_note=fm_note, note=note, basis=basis,
    ))


# 对照（数字来自 12-16 三模型内存估算表）
add("Qwen3-TTS-0.6B（效果对照）", "对照", 1030, kv(28, 8, 128), 12.5, True,
    local_kv=kv(5, 8, 128) * 16, fm=5.10, fm_note="codec 解码 4 级转置卷积（一包 4 帧 + 25 帧左上下文重算）",
    note="改成带状态的流式卷积可降到 0.70 MB")
add("MOSS-TTS-Nano", "对照", 140, kv(12, 12, 64), 12.5, True,
    state=4*2*256*500 + 2*2*256*800 + 2*2*256*1200 + 4*2*256*1600,
    state_note="tokenizer 环形 KV（4 段，50 / 100 / 200 / 400 Hz，窗口 10 / 8 / 6 / 4 秒，256 维）",
    fm=1.56, fm_note="tokenizer 解码第 4 段注意力分数")

# 推荐 / 备选
add("M5-TTS", "推荐", 264, kv(8, 2, 64), 12.5, True,
    local_kv=kv(5, 2, 64) * 16, state=141472 + 1163264,
    state_note="codec 解码器 KV（8 层，滑窗 71 帧）+ 21 个卷积状态（M5 onnx/cached_codec.py）",
    fm=742464 / MB, fm_note="codec 解码带状态流式（M5 官方 ONNX 默认），每包只算新 4 帧；最后一级卷积输入 96 × 7734",
    note="克隆版第 1 包含 8 帧参考音预热，为 2.11 MB；同一 codec 分块重算（4 + 25 帧）为 5.10 MB",
    basis="实测（M5 codec 权重，PyTorch 前向）")
add("Hojo-TTS-Light V2", "推荐", 183.5, kv(7, 4, 128), 12.5, True,
    state=82392, state_note="VAE 解码器卷积缓存（发布包 audio_vae_decode_chunk.json 18 个状态）",
    fm=68 * (1920 + 54) / MB, fm_note="VAE 解码最后一级 68 通道 × 1 帧（1920 点）+ 54 点缓存",
    note="每包 1 帧（80 ms）出 1920 点", basis="估算（状态形状为事实）")
add("Libra-TTS", "推荐", 421, kv(14, 8, 128), 12.5, False,
    local_kv=kv(5, 8, 128) * 16, state=141472 + 1163264, state_note="codec 解码器 KV（8 层，71 帧）+ 21 个卷积状态（同一 codec，按 M5 实测形状）",
    fm=742464 / MB, fm_note="codec 解码带状态流式，每包只算新 4 帧", note="talker 2048 维、14 层，每帧算量明显大于 M5【待算】")
add("CuteTTS-distill", "备选", 279, kv(7, 8, 128), 6.25, True,
    state=82392 * 1536 / 1088, state_note="VAE 解码器卷积缓存（按 Hojo 形状 × 通道比例）",
    fm=96 * (3840 + 54) / MB, fm_note="VAE 解码最后一级 96 通道 × 1 个 patch（3840 点）")
add("ZipVoice-Distill", "备选", 136, 0, 0, True,
    fm=4 * 1219 ** 2 / MB, fm_note="flow 解码器注意力分数 4 头 × 1219 × 1219（10 秒 + 3 秒参考音整句一次算）",
    note="非自回归、整句生成：没有 KV，但激活随句长平方增长，不能流式")
add("Hojo-TTS-Light-40M-V2", "备选", 75.6, kv(10, 1, 128), 50, False,
    fm=0, fm_note="codec 解码器源码未公开【待确认】", note="token 率 50 Hz，KV 每秒增长是 12.5 Hz 模型的 4 倍")
add("Chotu-TTS v0.3（英文）", "参照", 0.81, 0, 0, False,
    state=213520, state_note="固定大小：编码器 KV 60 + 解码器 KV 122 帧 + 声码器卷积缓存与重叠尾巴（ONNX 输入）",
    fm=89600 / 2**20, fm_note="实测最大一包（提交 8 + 前瞻 8 个音素）：解码器注意力分数 (1, 4, 100, 224)",
    note="滑窗注意力 + 固定缓存：内存不随句长增长", basis="状态与 feature map 均为 ONNX Runtime 实测")

if __name__ == "__main__":
    OUT.write_text(json.dumps(dict(
        scenario=f"10 秒回复：文本 {TXT} token；克隆类另加 {REF_SEC:.0f} 秒参考音 + {REF_TXT} 字参考文本；INT8",
        models=M), ensure_ascii=False, indent=1), encoding="utf-8")
    for m in M:
        print(f"{m['name']:24s} W {m['weights_mb']:7.1f}  ctx {m['ctx_tokens']:4d}  KV {m['kv_mb']:6.2f} "
              f"(+{m['kv_per_s_mb']:.3f}/s)  state {m['state_mb']:5.2f}  FM {m['fm_mb']:5.2f}")
