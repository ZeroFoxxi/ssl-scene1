"""生成 TTS 小模型选型页：03_TTS大模型/选型调研/选型页/index.html

页面读同目录的 audio/*.mp3、img/*.png；数据来自：
- 内存估算.json（_build/tts_small_memory.py 产生）
- 客观测评.json（code/tts_llm/listening_test/ 产生：自动识别错字、音色相似度；第 6 句另以人耳复听 HUMAN 为准）
其余数字来自《TTS小模型候选_0.5B以下.md》（论文、模型卡、Hugging Face 权重）。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_TTS大模型" / "选型调研" / "选型页"
MEM = json.loads((OUT / "内存估算.json").read_text(encoding="utf-8"))
EVAL = json.loads((OUT / "客观测评.json").read_text(encoding="utf-8"))

# ---------- 选型地图：实际大小（合成部分）vs Seed-TTS-eval 中文 CER ----------
# g: base=对照 clone=能克隆 preset=只有预设；dx/dy/a = 标签偏移与对齐
MAP = [
    dict(n="Qwen3-TTS-0.6B（效果对照）", g="base", x=1.03, y=0.92, dx=-8, dy=-12, a="end"),
    dict(n="MOSS-TTS-Nano", g="base", x=0.13, y=3.13, dx=10, dy=4, a="start"),
    dict(n="Hojo V2", g="clone", x=0.18, y=1.13, dx=-10, dy=4, a="end"),
    dict(n="M5 克隆", g="clone", x=0.26, y=1.37, dx=-12, dy=-2, a="end"),
    dict(n="CuteTTS", g="clone", x=0.28, y=1.47, dx=12, dy=-10, a="start"),
    dict(n="ZipVoice-Distill", g="clone", x=0.136, y=1.39, dx=0, dy=-14, a="middle"),
    dict(n="M5 预设", g="preset", x=0.26, y=1.26, dx=-12, dy=16, a="end"),
    dict(n="Hojo-40M", g="preset", x=0.076, y=1.78, dx=10, dy=-6, a="start"),
    dict(n="Kokoro", g="preset", x=0.082, y=1.40, dx=-10, dy=16, a="end"),
    dict(n="CosyVoice-300M", g="preset", x=0.436, y=3.63, dx=-10, dy=4, a="end"),
]

# ---------- 五项要求对照 ----------
# 每格 (等级, 文字)：ok / mid / bad / na
REQ_COLS = ["实际大小", "输出", "新算子", "公开中文效果", "难句试听", "流式", "音色"]
REQ = [
    ("M5-TTS", "推荐", [("ok", "0.26 / 0.32B"), ("ok", "24k 单声道"), ("ok", "0"), ("ok", "CER 1.37%"), ("ok", "读对"), ("ok", "支持"), ("na", "克隆 + 预设")]),
    ("Hojo-TTS-Light V2", "推荐", [("ok", "0.18 / 0.25B"), ("ok", "24k 单声道"), ("ok", "0"), ("ok", "CER 1.13%"), ("mid", "读对，有机械噪声"), ("ok", "支持"), ("na", "克隆")]),
    ("Libra-TTS", "推荐", [("mid", "0.42B"), ("ok", "24k 单声道"), ("ok", "0"), ("ok", "MiniMax 0.98%"), ("mid", "“重视”读成 chóng"), ("ok", "带状态流式"), ("na", "8 个预设")]),
    ("CuteTTS-distill", "备选", [("mid", "0.28 / 0.39B"), ("ok", "24k 单声道"), ("ok", "0"), ("ok", "CER 1.47%"), ("mid", "“行长”读成 xíng"), ("ok", "支持"), ("na", "克隆")]),
    ("ZipVoice-Distill", "备选", [("ok", "0.14B"), ("ok", "24k 单声道"), ("bad", "6"), ("ok", "CER 1.39%"), ("ok", "读对"), ("bad", "整句生成"), ("na", "克隆")]),
    ("Hojo-TTS-Light-40M-V2", "备选", [("ok", "0.08B"), ("ok", "24k 单声道"), ("na", "待确认"), ("mid", "CER 1.78%"), ("ok", "读对"), ("bad", "暂不支持"), ("na", "预设（中文 4 个）")]),
    ("Kokoro-82M-v1.1-zh", "不推荐", [("ok", "0.08B"), ("ok", "24k 单声道"), ("mid", "3"), ("ok", "CER 1.40%"), ("na", "未测"), ("bad", "整句生成"), ("na", "预设")]),
    ("CosyVoice-300M-SFT", "不推荐", [("mid", "0.44B"), ("ok", "22.05k 单声道"), ("na", "未细查"), ("bad", "CER 3.63%"), ("na", "未测"), ("ok", "支持"), ("na", "预设")]),
    ("MOSS-TTS-Nano", "对照", [("ok", "0.13 / 0.14B"), ("bad", "48k 双声道"), ("ok", "0"), ("bad", "CER 3.13%"), ("ok", "读对"), ("ok", "支持"), ("na", "克隆")]),
    ("Qwen3-TTS-0.6B（效果对照）", "对照", [("bad", "1.03 / 1.09B"), ("ok", "24k 单声道"), ("na", "基准"), ("ok", "CER 0.92%"), ("ok", "读对"), ("ok", "支持"), ("na", "克隆 / 预设")]),
]

# ---------- 逐个模型 ----------
# flow: 推理流程方块，(名字, 说明, 类别)  类别：t=文本/输入 lm=自回归 LM f=flow d=波形解码 r=参考音
CARDS = [
    dict(id="m5", name="M5-TTS", tag="推荐 · 克隆、固定音色都首选", org="西工大 ASLP · 2026-11 · Apache-2.0",
         one="结构就是缩小版 Qwen3-TTS，codec 也相同；克隆、预设两个权重同结构同大小，从 Qwen3-TTS 迁移最省事。",
         flow=[("文本", "Llama 3 分词", "t"), ("主干 LM 8 层", "512 维，每帧一步", "lm"), ("局部 MTP 5 层", "帧内依次出 16 个码本", "lm"),
               ("Qwen3 codec 解码", "114M", "d"), ("24 kHz", "", "t")],
         ref="克隆版：参考音 → Qwen3 codec 编码器 56.2M；预设版不需要",
         nums=[("0.26 / 0.32B", "预设 / 克隆全部组件"), ("0", "新算子"), ("1.37%", "克隆 CER（预设 1.26%）"), ("0.46 MB", "10 秒回复 KV cache")],
         pros=["与 Qwen3-TTS 同结构、同 codec，算子和数据流都已分析过", "KV cache 最小：每秒只增 0.024 MB",
               "Xeon 4 核 CPU 首包 225 ms、RTF 0.653；已有第三方 AXERA NPU 移植",
               "官方 ONNX 默认带状态流式 codec 解码：一包单个最大张量 0.71 MB（实测），浮点实验中与整句解码数值高度一致"],
         cons=["论文自报中文难句是短板（Seed 难句 CER 17.48%）；本次第 6 句两版人耳听都读对", "克隆相似度偏低（SIM 0.647）",
               "codec 解码器 0.11B 占一半体积，其中卷积上采样 52M（可用线性 + 重排压缩，见 M5 深入页）"],
         img="img/workflow_M5-TTS.png", img_note="逐层图", listen="m5_clone"),
    dict(id="hojo", name="Hojo-TTS-Light V2", tag="推荐 · 克隆第二（最小）", org="HojoAI · 2026-12 · Apache-2.0",
         one="能流式的克隆模型里最小的一个；LM 每 80 ms 出一帧连续 latent，DiT 一步还原，VAE 逐帧出声。试听能听出机械噪声。",
         flow=[("文本", "Qwen 分词", "t"), ("LM 7 层", "1024 维，每 80 ms 一步", "lm"), ("DiT flow 头 4 层", "1 步", "f"),
               ("VAE 解码", "每帧 1920 点", "d"), ("24 kHz", "", "t")],
         ref="参考音 → VAE 编码器 42.6M + ECAPA 说话人编码器 26.2M（注册一次）",
         nums=[("0.18 / 0.25B", "合成 / 全部组件"), ("0", "新算子"), ("1.13%", "中文 CER（SIM 0.725）"), ("0.13 MB", "流式一包最大激活")],
         pros=["全部组件 0.25B：能流式的克隆模型里唯一全部组件在 0.3B 内（ZipVoice 更小但整句生成）", "试听难句读对；本次音色相似度最高（0.925，各模型差距很小）",
               "VAE 每帧流式解码，状态只有 0.08 MB；官方 ONNX 在 Xeon CPU 上首包 105 ms"],
         cons=["试听能听出明显的机械噪声，音质不如 M5 和 Qwen3 对照", "12-13 刚发布，没有第三方复测", "有 flow（DiT 头），量化后效果要实测",
               "发布包带的 31M Patch 编码器推理不用（源码“No LocEnc”路径），大小以实际推理为准"],
         img="img/workflow_CuteTTS-distill.png", img_note="逐层图按 CuteTTS 画；Hojo V2 去掉 Patch 编码器、LM 每帧一步、FFN 1536、VAE 缩小", listen="hojov2"),
    dict(id="libra", name="Libra-TTS", tag="推荐 · 固定音色，公开指标最好", org="个人开源 · Apache-2.0",
         one="由 Qwen3-TTS-1.7B 低秩分解蒸馏，结构和 codec 都同 Qwen3-TTS；公开指标最好，并且自带带状态的流式 codec 解码。",
         flow=[("文本", "Qwen 分词", "t"), ("talker 14 层", "2048 维，低秩线性层", "lm"), ("残差码本预测 5 层", "帧内出 16 个码本", "lm"),
               ("Qwen3 codec 解码", "带状态流式", "d"), ("24 kHz", "", "t")],
         ref="不支持克隆：8 个预设音色（含中文），12 种说话风格",
         nums=[("0.42B", "全部组件"), ("0", "新算子"), ("0.98%", "MiniMax 中文 CER（同表 Qwen3-0.6B 1.15%）"), ("0.70 MB", "流式一包最大激活")],
         pros=["公开中文指标好于 Qwen3-TTS-0.6B", "codec 解码保留卷积历史和最近 71 帧 KV，分块与整句结果一致，正是 12-16 内存估算里想要的“带状态流式卷积”",
               "ONNX CPU 2.4 倍实时"],
         cons=["试听第 6 句把“重视”读成 chóng shì", "只有预设音色，不能克隆", "0.42B，超出 0.3B", "个人开源、作者自测；talker 2048 维，每帧算量明显大于 M5【待算】"],
         img="img/workflow_Qwen3-TTS.png", img_note="结构同 Qwen3-TTS，图为已交算子分析中的 Qwen3-TTS 逐层图；Libra 的 talker 为 14 层、低秩线性层", listen="libra"),
    dict(id="cute", name="CuteTTS-distill", tag="备选 · 克隆", org="OPPO · 2026-08 · Apache-2.0",
         one="与 Hojo V2 同一套代码的大一号版本：多一个 Patch 编码器，每 160 ms 一步，DiT 走 4 步。",
         flow=[("文本", "Qwen 分词", "t"), ("LM 7 层 + Patch 编码器", "每 160 ms 一步", "lm"), ("DiT flow 头 4 层", "4 步", "f"),
               ("VAE 解码", "每步 3840 点", "d"), ("24 kHz", "", "t")],
         ref="参考音 → VAE 编码器 82.1M + ECAPA 说话人编码器 26.2M",
         nums=[("0.28 / 0.39B", "合成 / 全部组件"), ("0", "新算子"), ("1.47%", "中文 CER（SIM 0.756，候选最高）"), ("0.36 MB", "流式一包最大激活")],
         pros=["论文克隆相似度最高", "第三方已把 9 个子图全部放上 AX650 NPU（U16 激活 / S8 权重），首包 0.48 s"],
         cons=["全部组件 0.39B", "试听第 6 句把“行长”读成 xíng zhǎng"],
         img="img/workflow_CuteTTS-distill.png", img_note="逐层图", listen="cute"),
    dict(id="zip", name="ZipVoice-Distill", tag="备选 · 能克隆里最小", org="k2-fsa · 2025 · Apache-2.0",
         one="纯 flow 路线：文本按语速展开后，flow 解码器对整句迭代 4 步，Vocos 出声；没有 LM，但也不能边生成边播。",
         flow=[("文本", "拼音 / 音素", "t"), ("Zipformer 文本编码", "按语速展开到帧", "lm"), ("Zipformer flow 解码", "整句 4 步", "f"),
               ("Vocos 声码器", "iSTFT", "d"), ("24 kHz", "", "t")],
         ref="参考音的 mel 直接拼进 flow 输入，不需要编码器",
         nums=[("0.14B", "全部组件"), ("6", "新算子（Zipformer）"), ("1.39%", "中文 CER（SIM 0.748）"), ("5.67 MB", "10 秒整句注意力分数")],
         pros=["能克隆的模型里最小", "与原版同大小，步数 16 → 4，效果几乎不变（1.39% vs 1.40%）", "试听 8 句读对"],
         cons=["整句生成，首包延迟随句长增加", "激活随句长平方增长", "6 个新算子；语速跟随参考音（本次句子长约 35%）"],
         img="img/workflow_ZipVoice.png", img_note="逐层图", listen="zipvoice"),
    dict(id="h40", name="Hojo-TTS-Light-40M-V2", tag="备选 · 最小的中文预设", org="HojoAI · 2026-08 · Apache-2.0",
         one="离散 token 路线的 40M 小模型：LM + 细码本局部模型 + codec，50 Hz；可以用拼音标记纠正读音。",
         flow=[("文本", "汉字 + 拼音标记", "t"), ("LM 10 层", "512 维，50 Hz", "lm"), ("细码本局部模型", "13.3M", "lm"),
               ("codec 解码", "iSTFT 输出", "d"), ("24 kHz", "", "t")],
         ref="15 个预设音色（中文 4 个），不能克隆",
         nums=[("0.08B", "全部组件"), ("待确认", "新算子（codec 源码未公开）"), ("1.78%", "中文 CER"), ("1.34 MB", "10 秒回复 KV cache")],
         pros=["最小的中文方案；CPU 上每句约 4 秒（含模型加载）"], cons=["流式在路线图中，尚未支持", "codec 解码器结构未公开"],
         img="", img_note="", listen="hojo40m"),
]

MOSS_CMP = [("Seed 中文", 1.37, 3.62), ("Seed 英文（WER）", 2.91, 4.50), ("Seed 难句", 17.48, 15.77), ("MiniMax 中文", 2.05, 1.80)]

TEXTS = [
    "你好，我是你的语音助手，有什么可以帮你的吗？",
    "明天上午十点有一个部门会议，需要我提前十五分钟提醒你吗？",
    "今天北京晴，最高气温二十三度，最低气温十一度，适合出门散步。",
    "我们重新订了三号会议室，长期项目的讨论改到下午两点半。",
    "抱歉，我刚才没有听清楚，你可以再说一遍吗？",
    "银行行长说，这家银行的发展前景很长远，我们会一直重视客户的需求。",
    "吃葡萄不吐葡萄皮，不吃葡萄倒吐葡萄皮。",
    "请把客厅的灯调暗一点，然后把空调温度设到二十六度，再播放一首轻松的音乐，十分钟以后提醒我出门。",
]
KIND = ["日常"] * 5 + ["难句：多音字", "难句：绕口令", "难句：长指令"]
LISTEN = dict(
    clone=[("qwen_clone", "Qwen3-0.6B（对照）"), ("moss", "MOSS-Nano（对照）"), ("hojov2", "Hojo V2"), ("m5_clone", "M5 克隆"), ("cute", "CuteTTS"), ("zipvoice", "ZipVoice")],
    preset=[("m5_custom", "M5 预设"), ("libra", "Libra"), ("hojo40m", "Hojo-40M")],
)
# 人耳复听（12-21）：自动识别报错但实际读对的、以及识别不出的读音错误；c: ok=读对 bad=读错
HUMAN = {
    "m5_clone": {"6": dict(c="ok", t="人耳复听读对，自动识别误报")},
    "m5_custom": {"6": dict(c="ok", t="人耳复听读对，自动识别误报")},
    "hojo40m": {"6": dict(c="ok", t="人耳复听读对，自动识别误报")},
    "cute": {"6": dict(c="bad", t="人耳复听：“行长”读成 xíng zhǎng")},
    "libra": {"6": dict(c="bad", t="人耳复听：“重视”读成 chóng shì")},
    "moss": {n: dict(c="ok", t="人耳复听读对，自动识别误报") for n in ("4", "6", "8")},
}
ERR = {k: dict(err=v["err"], bad={i: b["hyp"] for i, b in v["bad"].items()}) for k, v in EVAL["errors"].items()}

DATA = dict(map=MAP, req_cols=REQ_COLS, req=REQ, cards=CARDS, mem=MEM, moss=MOSS_CMP, texts=TEXTS, kind=KIND,
            listen=LISTEN, err=ERR, sim=EVAL["sim"], human=HUMAN)

HTML = (Path(__file__).with_name("tts_select_page_template.html")).read_text(encoding="utf-8")

if __name__ == "__main__":
    (OUT / "index.html").write_text(HTML.replace("__DATA__", json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/")),
                                    encoding="utf-8")
    print("written", OUT / "index.html")
