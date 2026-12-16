"""生成 TTS 大模型推理算子分析 Excel，并输出同源的 Markdown 表（md 文档粘贴用）与总表 JSON（排版 PDF 用）。

数据唯一来源：_build/tts_operator_data.py。
运行：python _build/build_tts_operator_xlsx.py
输出：03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx
      _build/_out_tts_tables.md（Markdown 表，公式为 LaTeX）
      _build/_out_tts_total.json（总表数据，供 render_tts_total_pdf.js 排版）
"""
import json
import os
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

sys.path.insert(0, os.path.dirname(__file__))
from tts_operator_data import OPS, USE, FLOW, FLOW_TRAIN_ONLY, NOTATION, PARAMS, SHORT_NAMES  # noqa: E402
import tts_compute_estimate as CE  # noqa: E402
import tts_featuremap_estimate as FM_E  # noqa: E402
COMP = CE.rows()

OUT_XLSX = "03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx"
OUT_MD = "_build/_out_tts_tables.md"
OUT_JSON = "_build/_out_tts_total.json"

HDR = PatternFill("solid", fgColor="134074")
WHITE = Font(name="Microsoft YaHei", color="FFFFFF", bold=True, size=10)
A1 = PatternFill("solid", fgColor="EAF2F8")
A2 = PatternFill("solid", fgColor="FFFFFF")
F = Font(name="Microsoft YaHei", size=10)
FB = Font(name="Microsoft YaHei", size=10, bold=True)
FN = Font(name="Microsoft YaHei", size=9, italic=True)
# 公式用 Cambria（正文字体，行距正常）；Cambria Math 的行高极大，在 Excel / WPS 单元格里会把公式挤出可见区域
FM = Font(name="Cambria", size=10.5)
thin = Side(style="thin", color="BFC9D4")
BORD = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="center")
CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def sheet(ws, rows, widths, math_cols=(), r0=1, center_cols=()):
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + j)].width = w
    for i, row in enumerate(rows):
        for j, val in enumerate(row, 1):
            c = ws.cell(r0 + i, j, val)
            c.border = BORD
            c.font = F
            c.alignment = WRAP
            if i == 0:
                c.fill = HDR
                c.font = WHITE
                c.alignment = CEN
            else:
                c.fill = A1 if i % 2 else A2
                if j in center_cols:
                    c.alignment = CEN
                if j == 1:
                    c.font = FB
                elif j in math_cols:
                    c.font = FM
    ws.row_dimensions[r0].height = 30
    if r0 == 1:
        ws.freeze_panes = "A2"


def note(ws, row, ncol, text, height):
    ws.cell(row, 1, text).font = FN
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)
    ws.cell(row, 1).alignment = WRAP
    if height:
        ws.row_dimensions[row].height = height


def md_table(rows, math_cols=()):
    def esc(s, j):
        s = str(s)
        if j in math_cols and s:
            return "$" + s.replace("|", r"\vert ") + "$"
        return s.replace("|", "\\|").replace("\n", "<br>")
    out = ["| " + " | ".join(str(x) for x in rows[0]) + " |", "|" + "---|" * len(rows[0])]
    for r in rows[1:]:
        out.append("| " + " | ".join(esc(x, j) if x != "" else "—" for j, x in enumerate(r)) + " |")
    return "\n".join(out)


md_parts = []
wb = openpyxl.Workbook()

# ---------------------------------------------------------------- 模型概览
ws = wb.active
ws.title = "模型概览"
rows = [["模型", "参数（主干 / 总计）", "架构", "主干结构（取自 config）", "音频侧结构（取自 config）", "采样率", "主干步/秒", "每帧码本数", "码本 token/秒", "迭代求解", "出处"],
        ["CosyVoice3-0.5B", "LLM ≈0.51B / 总计 ≈0.86B（估算）", "LLM + flow matching（DiT）+ 因果 HiFT 声码器",
         "LLM：Qwen2，24 层，hidden 896，14 头 / 2 KV 头，FFN 4864；语音词表 6561",
         "Flow 编码：因果卷积 80→1024→80；DiT：22 层，dim 1024，16 头 × 64，FFN 2048；HiFT：512 通道，上采样 ×8×5×3，iSTFT N=16 / H=4",
         "24 kHz", "25", "1", "25", "Euler 10 步 × CFG 2 = DiT 前向 20 次 / 段",
         "Fun-CosyVoice3-0.5B-2512 cosyvoice3.yaml、CosyVoice-BlankEN/config.json；arXiv:2505.17589"],
        ["Qwen3-TTS-12Hz-0.6B-Base", "主模型 0.91B（权重元数据）/ 加 codec 解码器总计 ≈1.03B（估算）", "LLM talker + MTP 码本预测器 + 因果 codec 解码器",
         "talker：28 层，hidden 1024，16 头 / 8 KV 头（×128），FFN 3072，mRoPE；MTP：5 层，同宽",
         "codec 解码：16 码本 × 2048 → 8 层 transformer（hidden 512，滑窗 72）→ ConvNeXt ×2 → 4 级 SnakeBeta 卷积上采样，总 ×1920",
         "24 kHz", "12.5", "16", "200", "无（codec 一次前向出波形）",
         "Qwen3-TTS-12Hz-0.6B-Base config.json、speech_tokenizer/config.json；arXiv:2601.15621"],
        ["MOSS-TTS-Nano", "LM ≈0.12B / 总计 ≈0.14B", "纯自回归：全局 transformer + 局部 transformer + 音频 tokenizer 解码",
         "全局：GPT-2 式 12 层，768 维，12 头，FFN 3072，RoPE；局部：1 层，同宽",
         "MOSS-Audio-Tokenizer-Nano（22M）：16 码本 × 1024 → 4 段因果 transformer（256 维，4 头，层数 4/2/2/4）+ reshape 展开，无卷积上采样",
         "48 kHz 双声道", "12.5", "16", "200", "无",
         "MOSS-TTS-Nano-100M config.json、MOSS-Audio-Tokenizer-Nano config.json；arXiv:2603.18090"]]
sheet(ws, rows, [24, 26, 28, 42, 48, 13, 11, 11, 12, 24, 40], center_cols=(6, 7, 8, 9))
note(ws, 5, 11, "参数：" + "；".join(f"{m} {t}：{d}" for m, _, t, d in PARAMS) + "。CosyVoice3、MOSS-TTS-Nano 总参数 < 1B；Qwen3-TTS-12Hz 推理总量约 1.03B，略超 1B。", 70)

# ---------------------------------------------------------------- 推理 workflow
ws = wb.create_sheet("推理workflow")
H = ["模型", "步骤", "模块", "输入 → 输出", "主要基础算子", "每 1 秒音频执行次数"]
wf = [
    ["CosyVoice3", "0（可离线）", "参考音处理（克隆时一次）", "参考音 → 说话人向量 + prompt 语音 token + prompt mel", "见“参考音与前端”表", "每个音色一次；固定音色可预存"],
    ["", "1", "文本前端（CPU）", "文本 → 文本正则化 → 分词 id", "规则 / 查表", "每句一次"],
    ["", "2", "LLM 自回归（Qwen2，24 层）", "[文本嵌入, prompt token] → 语音 token（6561 类）", "Embedding、Linear、RMSNorm、RoPE、注意力（GQA 14/2）、SwiGLU、Add、KV cache、采样", "25 步（每步 1 个 token）"],
    ["", "3", "Flow 编码", "语音 token → 条件 μ（80 维，50 Hz）；说话人向量 → spk（80 维）", "Embedding、因果 Conv1d、LeakyReLU、Add、Repeat ×2、L2 归一化、Linear", "每段 1 次"],
    ["", "4", "Flow matching（DiT，22 层）", "噪声 x₀ + μ + spk + prompt mel → mel（80 维，50 Hz）", "Euler 更新与 CFG 合并（常量乘加）；DiT：Concat、Linear、分组 Conv1d + Mish、LayerNorm、adaLN 调制、RoPE、注意力、GELU", "DiT 前向 20 次 / 段（10 步 × CFG 2 路）"],
    ["", "5", "因果 HiFT 声码器", "mel → 24 kHz 波形", "F0 预测（Conv1d + ELU、Linear、Abs）→ NSF 源（Repeat、Cumsum、Sin、Linear、Tanh）→ STFT → 转置卷积上采样 ×8×5×3 + ResBlock（Snake、Conv1d）+ LeakyReLU → Exp / Sin → iSTFT → Clamp", "1 次前向（50 mel 帧 → 24000 点）"],
    ["Qwen3-TTS-12Hz", "0（可离线）", "参考音处理（克隆时一次）", "参考音 → mel → 说话人向量；ICL 模式另用 codec 编码器得参考码本", "见“参考音与前端”表", "每个音色一次"],
    ["", "1", "文本前端", "文本 → 分词 id", "查表", "每句一次"],
    ["", "2", "Talker 自回归（28 层）", "文本 + 上一帧 16 码本 → 本帧第 0 码本", "Embedding、Linear、RMSNorm（含 Q/K 归一化）、mRoPE、注意力（GQA 16/8）、SwiGLU、Add、KV cache、采样", "12.5 步"],
    ["", "3", "MTP 码本预测（5 层，帧内自回归）", "talker 隐状态 + 第 0 码本 → 第 1~15 码本", "同 talker 层结构；每帧逐个码本生成", "12.5 × 15 = 187.5 步"],
    ["", "4", "Codec 解码（因果流式）", "16 码本 → 24 kHz 波形", "码本查表 + 求和、Conv1d、8 层 transformer（RMSNorm / SwiGLU / 滑窗 72 注意力 / LayerScale）、ConvNeXt（深度卷积 / LayerNorm / GELU / Linear）、转置卷积（总 ×1920）、SnakeBeta、Clamp", "1 次前向（12.5 帧 → 24000 点）；每包 4 帧 = 320 ms"],
    ["MOSS-TTS-Nano", "0（可离线）", "参考音处理（克隆时一次）", "参考音 → 音频 tokenizer 编码 → 参考码本", "见“参考音与前端”表", "每个音色一次"],
    ["", "1", "文本前端", "文本 → 正则化 → 分词 id", "规则 / 查表", "每句一次"],
    ["", "2", "全局 transformer 自回归（12 层）", "文本 + 上一帧 16 码本 → 帧隐状态 h", "Embedding、Add（码本嵌入求和）、Linear、LayerNorm、RoPE、注意力、GELU、KV cache", "12.5 步"],
    ["", "3", "局部 transformer（1 层，帧内自回归）", "h → 文本槽位 1 个 + 码本 16 个", "同上 + Concat、采样（top-k / top-p、Cumsum）；不用 KV cache，每次重算 ≤17 个位置", "12.5 × 17 = 212.5 次前向"],
    ["", "4", "音频 tokenizer 解码（因果流式）", "16 码本 → 48 kHz 双声道波形", "码本查表、Conv1d 1×1、Add、Linear、LayerNorm、RoPE、因果注意力、GELU、LayerScale、Reshape（patch 展开 ×4×2×2×2×240、双声道解交织）", "1 次前向（12.5 帧 → 2 × 48000 点）"],
]
rows = [H] + wf
sheet(ws, rows, [18, 12, 30, 38, 64, 30], center_cols=(2,))
note(ws, len(rows) + 2, 6, "只列推理。每 1 秒音频执行次数按帧率推算；首包和 RTF 需实测。CosyVoice3 流式按 25 token（1 秒）分段跑步骤 3–5。逐层结构见“图”页。", 30)
md_parts.append(("workflow", md_table(rows)))

# ---------------------------------------------------------------- 算子大表
ws = wb.create_sheet("算子大表(推理)")
H = ["类别", "基础算子", "计算公式", "CosyVoice3 用在哪", "Qwen3-TTS-12Hz 用在哪", "MOSS-TTS-Nano 用在哪"]
rows = [H] + [[o[0], o[1], o[3], o[4], o[5], o[6]] for o in OPS]
sheet(ws, rows, [12, 30, 54, 38, 38, 36], math_cols=(3,))
note(ws, len(rows) + 2, 6,
     f"共 {len(OPS)} 个基础算子，只列推理主链路；CosyVoice3 用到 {USE[0]} 个、Qwen3-TTS-12Hz 用到 {USE[1]} 个、MOSS-TTS-Nano 用到 {USE[2]} 个。"
     "“用在哪”为空 = 该模型不用。记号见“记号约定”页。参考音 / 克隆侧算子见“参考音与前端”页。", 36)
md_parts.append(("ops", md_table([H] + [[o[0], o[1], o[2], o[4], o[5], o[6]] for o in OPS], math_cols=(2,))))

# ---------------------------------------------------------------- 记号约定
ws = wb.create_sheet("记号约定")
rows = [["记号", "含义"]] + [[u, m] for _, u, m in NOTATION]
sheet(ws, rows, [30, 60])
md_parts.append(("notation", md_table([["记号", "含义"]] + [[l, m] for l, _, m in NOTATION], math_cols=(0,))))

# ---------------------------------------------------------------- 参考音与前端
ws = wb.create_sheet("参考音与前端")
H = ["模型", "环节", "做什么", "主要算子", "何时运行"]
fe = [
    ["CosyVoice3", "文本正则化", "数字 / 符号读法、分句（wetext 或 ttsfrd）", "规则匹配、查表", "每句"],
    ["", "说话人向量（CAM++，ONNX）", "参考音 → 80 维 fbank → 192 维说话人向量", "STFT、mel 滤波、log；2D / 1D 卷积、BatchNorm、ReLU、Sigmoid（上下文掩码）、统计池化（据 CAM++ 论文结构）", "克隆新音色时一次"],
    ["", "参考音语音 token（speech tokenizer v3，ONNX）", "参考音 → 128 维 log-mel → prompt token（25 Hz）", "STFT、log；transformer 编码器 + FSQ 量化（据 CosyVoice 2/3 报告）", "克隆新音色时一次"],
    ["", "参考音 mel", "参考音 → 80 维 mel（N=1920，H=480）作 flow 的 prompt", "STFT、mel 滤波矩阵乘、log", "克隆新音色时一次"],
    ["Qwen3-TTS-12Hz", "说话人编码器", "参考音 → mel → 说话人向量（1024 维）", "STFT、sqrt；Conv1d、ReLU、Res2Net、SE（Sigmoid）、注意力统计池化（Tanh、Softmax、sqrt）", "克隆新音色时一次"],
    ["", "codec 编码器（ICL 克隆模式）", "参考音 → 参考码本（12.5 Hz × 16）", "因果卷积编码（Conv1d、ELU、跨步下采样 ×8×6×5×4）+ 8 层 transformer（hidden 512，滑窗 250，GELU）+ 下采样 + RVQ 量化（取前 16 层）", "克隆新音色时一次"],
    ["MOSS-TTS-Nano", "文本正则化", "规则清洗", "规则匹配", "每句"],
    ["", "音频 tokenizer 编码", "参考音（48 kHz 双声道）→ 参考码本（12.5 Hz × 16）", "双声道交织、Pad；reshape 折叠 ×240×2×2×2×4 + 4 段因果 transformer（Linear、LayerNorm、注意力、GELU、LayerScale）；RLFQ 量化（Conv1d 1×1、L2 归一化、余弦相似度矩阵乘、Argmax、残差相减）", "克隆新音色时一次"],
]
rows = [H] + fe
sheet(ws, rows, [16, 32, 40, 62, 18])
note(ws, len(rows) + 2, 5, "这部分只在登记新音色（声音克隆）时跑一次；固定音色可离线算好存起来。若要实时克隆，这部分也要在端侧跑，主要新增 STFT / mel 提取与编码器。", 30)
md_parts.append(("frontend", md_table(rows)))

# ---------------------------------------------------------------- flow 公式
ws = wb.create_sheet("flow公式(CosyVoice)")
rows = [["项", "公式", "取值 / 说明"]] + [[a, u, d] for a, _, u, d in FLOW]
rows += [["基础算子①Euler 更新", "常量乘 + 逐元素加", "每段 10 次"],
         ["基础算子②CFG 合并", "常量乘 + 逐元素减", "每段 10 次"],
         ["基础算子③时间表 / 时间嵌入", "cos；正弦嵌入，只与步号 k 有关", "可离线预先算好"],
         ["基础算子④初始噪声", "高斯随机数", "每段 1 次"],
         ["基础算子⑤estimator（DiT 22 层）", "Concat、Linear、分组 Conv1d + Mish、LayerNorm、adaLN 调制（激活×激活乘）、RoPE、注意力（Softmax、激活×激活矩阵乘）、GELU", "每段 20 次（10 步 × CFG 2 路）"],
         ["结论", "flow 迭代本身只是常量乘加；算力在 estimator 的 20 次前向", "降次数：去 CFG（20→10）、少步蒸馏"]]
sheet(ws, rows, [28, 56, 44], math_cols=(2,))
for i in range(len(FLOW) + 2, len(rows) + 1):  # 公式行之后是文字说明，用正文字体
    ws.cell(i, 2).font = F
md_parts.append(("flow", md_table([["项", "公式", "取值 / 说明"]] + [[a, l, d] for a, l, _, d in FLOW], math_cols=(1,))))

# ---------------------------------------------------------------- token 消耗
ws = wb.create_sheet("token消耗")
rows = [["模型", "采样率", "主干步/秒（决定首包延迟）", "帧内小模型 / 声学模块", "每帧码本数", "码本 token/秒（决定解码量）", "每帧音频", "出处"],
        ["CosyVoice3-0.5B", "24 kHz", "25", "Flow：DiT 前向 20 次 / 段", "1", "25", "40 ms", "cosyvoice3.yaml token_frame_rate 25"],
        ["Qwen3-TTS-12Hz-0.6B", "24 kHz", "12.5", "MTP 12.5 × 15 = 187.5 步", "16（1 语义 + 15 声学）", "200", "80 ms", "speech_tokenizer config：24000 / 1920 = 12.5 Hz"],
        ["MOSS-TTS-Nano", "48 kHz 双声道", "12.5", "局部层 12.5 × 17 = 212.5 次前向", "16", "200", "80 ms", "tokenizer config：48000 / 3840 = 12.5 Hz；n_vq 16"]]
sheet(ws, rows, [22, 14, 26, 30, 22, 28, 11, 44], center_cols=(2, 3, 5, 6, 7))
note(ws, 6, 8, "“1 秒音频多少 token”分两问：主干步/秒（决定首包 / 延迟）与码本 token/秒（决定声学解码量）。Qwen3 的 MTP、MOSS 的局部层是每帧内的小模型循环，也要逐步跑。"
     "对比文本：中文语速约 4 字/秒，1 秒语音的码本 token 数是文本 token 的约 6–50 倍（估算）。", 42)
md_parts.append(("token", md_table(rows)))

# ---------------------------------------------------------------- 为什么只有 CosyVoice3 有 flow
ws = wb.create_sheet("为什么只有CosyVoice3有flow")
ws.cell(1, 1, "三个模型都要把“说什么”补成“怎么发声”（音色、细节频谱、相位）。CosyVoice3 的语音 token 只带内容，细节交给 flow 连续生成 mel；"
        "Qwen3-TTS-12Hz、MOSS-TTS-Nano 的 token 本身就是完整的 codec 编码，细节由帧内小模型逐个码本生成，codec 一次前向出波形，所以不需要 flow。").font = FB
ws.merge_cells("A1:G1")
ws.cell(1, 1).alignment = WRAP
CAN = ["不能：只含内容与大致韵律", "能：codec 编码本身可重建波形", "能：codec 编码本身可重建波形"]
LAST = ["声码器（mel → 波形）", "codec 解码器一次前向", "tokenizer 解码器一次前向"]
rows = [["模型", "语音 token 形式", "token / 秒", "信息量（bit / 秒，估算）", "能否直接还原波形", "声学细节在哪生成", "最后一步"]]
rows += [[n, form, k, f"≈{b:.0f}", c, w, l] for (n, form, k, b, w), c, l in zip(CE.TOKENS, CAN, LAST)]
sheet(ws, rows, [18, 36, 15, 24, 30, 36, 26], r0=3, center_cols=(3, 4))
ws.cell(8, 1, "代价没有消失，只是换了地方：每生成 1 秒音频的计算量（估算）").font = FB
rows = [["模型", "模块", "GFLOPs / 秒音频", "占比"]]
for name, parts, tot in COMP:
    for i, (k, v) in enumerate(parts):
        rows.append([name if i == 0 else "", k, f"{v:.2f}" if v < 1 else f"{v:.1f}", f"{100 * v / tot:.0f}%"])
    rows.append(["", "合计", f"{tot:.0f}", "100%"])
sheet(ws, rows, None, r0=9, center_cols=(3, 4))
for i, row in enumerate(rows):
    if row[1] == "合计":
        for j in range(1, 5):
            ws.cell(9 + i, j).font = FB
r_end = 9 + len(rows) + 1
note(ws, r_end, 7, "估算口径：每个权重在每个时间位置算 1 次乘加（2 FLOPs），卷积按输出帧率计、转置卷积按输入帧率计；不含注意力随序列长度增长的部分、归一化与激活；"
     "CosyVoice3 的 DiT 每次前向还要带上参考音的 prompt mel（如 3 秒参考音每次多算 150 帧），表中未计；MOSS-TTS-Nano 局部 transformer 按源码不用 KV cache，加 KV cache 可降到约 1/9。", None)
ws.freeze_panes = None

# ---------------------------------------------------------------- 内存：最大 feature map
SC = FM_E.scenarios()
MAXFM = {k: {m: FM_E.top(ts)[0] for m, ts in v.items()} for k, v in SC.items()}
KV = FM_E.kv_cache()
Q_STATE = FM_E.qwen3_stateful_packet()


def mb(n, byte=1):
    v = n * byte / 2 ** 20
    return f"{v:,.0f} MB" if v >= 100 else (f"{v:.2f} MB" if v >= 0.1 else f"{n * byte / 1024:.0f} KB")


def mn(n):
    return f"{n / 1e6:.2f} M" if n >= 1e5 else f"{n / 1e3:.0f} K"


Q_MAX = FM_E.top(FM_E.qwen3(325, FM_E.L_PRE["Qwen3-TTS-12Hz"] + 325))[0]
ws = wb.create_sheet("内存(最大feature map)")
b = MAXFM["B"]
ws.cell(1, 1, "按流式一包估算，单个最大 feature map（INT8）：" + "；".join(
    f"{m} ≈{mb(b[m]['n'])}（{b[m]['module']} {b[m]['name'].split('（')[0]}）" for m in SHORT_NAMES)
    + f"。Qwen3-TTS 若改成带状态的流式卷积（每包只算新 4 帧）可降到 ≈{mb(Q_STATE['n'])}。若 10 秒整句一次处理会大很多（最坏情况）：" + "，".join(f"{m} ≈{mb(MAXFM['W'][m]['n'])}" for m in SHORT_NAMES) + "，因此板上需按流式分包实现。权重与 KV cache 另列在表 2。").font = FB
ws.merge_cells("A1:I1")
ws.cell(1, 1).alignment = WRAP
H9 = ["模型", "场景", "模块", "张量", "形状", "元素数", "INT8", "FP16", "说明"]
rows = [H9]
for m in SHORT_NAMES:
    for k in ("A", "B", "W"):
        t = MAXFM[k][m]
        rows.append([m if k == "A" else "", FM_E.SCEN_NAME[k], t["module"], t["name"], FM_E.shape_str(t["shape"]),
                     mn(t["n"]), mb(t["n"]), mb(t["n"], 2), t["note"]])
ws.cell(3, 1, "表 1  各模型最大 feature map（单个中间激活张量）").font = FB
sheet(ws, rows, [18, 11, 15, 34, 20, 10, 11, 11, 32], r0=4, center_cols=(2, 6, 7, 8))
r_m = 4 + len(rows) + 1
ws.cell(r_m, 1, "表 2  KV cache 与权重（与 feature map 分开计，权重可放片外按层读入）").font = FB
rows = [["模型", "口径", "类别", "项目", "", "元素数", "INT8", "FP16", "说明"]]
for m in SHORT_NAMES:
    for i, (name, n, kv_note) in enumerate(KV[m]):
        scope = "流式稳态" if "流式" in name else ("每帧" if "每帧" in name else "1 秒上下文")
        rows.append([m if i == 0 else "", scope, "KV cache", name, "", mn(n), mb(n), mb(n, 2), kv_note])
    pb = FM_E.PARAMS_B[m] * 1e9
    rows.append(["", "", "权重", f"总参数 ≈{FM_E.PARAMS_B[m]:.2f}B", "", f"{pb / 1e6:,.0f} M", mb(pb), mb(pb, 2),
                 f"其中只查表的文本嵌入 ≈{FM_E.EMB_B[m]:.2f}B" if FM_E.EMB_B[m] else ""])
sheet(ws, rows, None, r0=r_m + 1, center_cols=(2, 6, 7, 8))
for rr in range(r_m + 1, r_m + 1 + len(rows)):
    ws.merge_cells(start_row=rr, start_column=4, end_row=rr, end_column=5)
r_m = r_m + 1 + len(rows) + 1
ws.cell(r_m, 1, "表 3  各模型前 5 大 feature map（1 秒音频 / 流式一包）").font = FB
rows = [H9]
for k in ("A", "B"):
    for m in SHORT_NAMES:
        for i, t in enumerate(FM_E.top(SC[k][m], 5)):
            rows.append([m if i == 0 else "", FM_E.SCEN_NAME[k] if i == 0 else "", t["module"], t["name"], FM_E.shape_str(t["shape"]),
                         mn(t["n"]), mb(t["n"]), mb(t["n"], 2), t["note"]])
sheet(ws, rows, None, r0=r_m + 1, center_cols=(2, 6, 7, 8))
r_m = r_m + 1 + len(rows) + 1
L = FM_E.L_PRE
NOTES = [
    "口径：feature map = 单个算子的输出张量（含注意力分数矩阵）；batch 1；只列推理，不含声音克隆前端（说话人向量、参考音编码）；场景为 3 秒参考音克隆、目标文本约 4 字 / 秒。",
    "场景：" + "；".join(f"{FM_E.SCEN_NAME[k]} = {FM_E.SCEN_DESC[k]}" for k in ("A", "B", "W")) + "。",
    "实际片上需同时放下该层的输入和输出（残差结构还要多一份），工作集约为表中单个张量的 2–3 倍；注意力分数若逐头、分块计算（如 flash attention），可不整块存放。",
    "CosyVoice3：CFG 有条件 / 无条件两路在源码中拼成 batch 2 一起算，若分两次算 DiT 各项减半；流式时 flow 每包重算“参考音 + 至今全部 token”，句子越长越大。",
    f"Qwen3-TTS：开源代码没有真流式，codec 解码用 chunked_decode（每块最多 300 帧 + 25 帧左上下文，10 秒一句 125 帧一块解完；句子超过 24 秒时一块达 325 帧，约 {mb(Q_MAX['n'])}）；流式一包按报告的 4 帧 + 25 帧上下文重算估计（判断），改成带状态的流式卷积只算新 4 帧时为 {mn(Q_STATE['n'])}（{mb(Q_STATE['n'])}，INT8）。",
    "MOSS-TTS-Nano 输出 48 kHz 双声道：左右声道交织成一路（96000 点 / 秒）；tokenizer 解码器全是 transformer，最后一段工作在 400 位置 / 秒（每位置 240 维），再按 patch 240 直接重排成波形（只改排列，无参数、无计算），所以不存在“48k 长 × 宽通道”的张量；靠近输出最大的是第 4 段 FFN（1 秒 400 × 1024）和注意力分数。",
    f"MOSS-TTS-Nano：官方 ONNX 流式解码每次 1–8 帧，tokenizer 四段 transformer 的 KV 缓存窗口 10 / 8 / 6 / 4 秒，稳态时注意力键长取满窗口；默认推理不开流式解码，整句一次送入 codec，注意力按整句位置数计算（窗口只作掩码），若按 4 秒窗口分块计算，10 秒一句第 4 段降到 4 × 4000 × 1600（{mb(4 * 4000 * 1600)}，INT8）。",
    f"prefill 长度为估算：CosyVoice3 {L['CosyVoice3']}、Qwen3-TTS {L['Qwen3-TTS-12Hz']}、MOSS-TTS-Nano {L['MOSS-TTS-Nano']} 个位置。INT8 / FP16 按每个数 1 / 2 字节；注意力分数与 Softmax 实际多保留 FP16。",
]
for i, t in enumerate(NOTES):
    note(ws, r_m + i, 9, t, None)
ws.freeze_panes = None

# ---------------------------------------------------------------- 前代对照
ws = wb.create_sheet("CosyVoice2前代对照")
rows = [["环节", "CosyVoice2（前代）", "CosyVoice3（正文选用）", "算子差异"],
        ["主干 LLM", "Qwen2.5-0.5B（Qwen2LM）", "Qwen2（CosyVoice3LM），24 层，hidden 896", "同类，LLM 算子一致"],
        ["Flow 编码器", "UpsampleConformerEncoder（6 层相对位置注意力）", "PreLookaheadLayer（因果卷积）+ Repeat 上采样", "v3 去掉 Conformer，相对位置注意力消失"],
        ["Flow estimator", "Matcha 1D U-Net（Conv1d / GroupNorm / Mish / ResnetBlock1D + 少量自注意力）", "DiT（22 层：adaLN 调制 + 自注意力 + RoPE + GELU FFN；输入端分组卷积 + Mish）", "v3 以 transformer 为主；GroupNorm 消失，Mish 仍在位置卷积；增 adaLN 调制"],
        ["声码器", "HiFTGenerator", "CausalHiFTGenerator（全因果）", "Snake / NSF / STFT / iSTFT 两版相同，v3 流式友好"],
        ["CFM / token 率", "Euler 10 步 + CFG 0.7，25 Hz", "相同", "flow 公式两版通用"]]
sheet(ws, rows, [14, 40, 44, 40])

# ---------------------------------------------------------------- 总表数据（Excel 第一页 + PDF 共用）
def _top(parts):
    k, v = max(parts, key=lambda x: x[1])
    return k.split("（")[0], v


INFO = [
    ("模型", "参数（总计，含声码器 / codec）", ["≈0.86B（估算）", "≈1.03B（主模型 0.91B + codec 解码器，估算）", "≈0.14B"]),
    ("", "架构", ["LLM + flow + 声码器", "LLM + MTP + codec", "纯自回归 + codec"]),
    ("", "采样率", ["24 kHz", "24 kHz", "48 kHz 双声道"]),
    ("推理流程", "① 主干自回归（每 1 秒音频）", ["LLM 25 步", "Talker 12.5 步", "全局层 12.5 步"]),
    ("", "② 帧内 / 中间模块（每 1 秒音频）", ["Flow 编码 1 次", "MTP 187.5 步", "局部层 212.5 次"]),
    ("", "③ 声学解码（每段 / 每 1 秒音频）", ["DiT 20 次 + HiFT 声码器 1 次", "Codec 解码 1 次", "Tokenizer 解码 1 次"]),
    ("", "声学细节在哪生成", ["flow（连续生成 mel）", "MTP 帧内逐个码本", "局部层帧内逐个码本"]),
    ("token", "主干步 / 秒（决定首包延迟）", ["25", "12.5", "12.5"]),
    ("", "码本 token / 秒（帧率 × 每帧码本数）", ["25（25 × 1）", "200（12.5 × 16）", "200（12.5 × 16）"]),
    ("", "token 信息量（bit / 秒，估算）", [f"≈{t[3]:.0f}" for t in CE.TOKENS]),
    ("计算量", "每 1 秒音频 GFLOPs（估算，只计矩阵乘与卷积）",
     [f"≈{tot:.0f}（{_top(parts)[0]} 占 {100 * _top(parts)[1] / tot:.0f}%）" for _, parts, tot in COMP]),
    ("内存", "最大 feature map（INT8，1 秒 / 流式一包，估算；详见“内存”页）",
     [f"{mb(MAXFM['A'][m]['n'])} / {mb(MAXFM['B'][m]['n'])}（{MAXFM['B'][m]['module']}）" for m in SHORT_NAMES]),
    ("", "KV cache（INT8，1 秒上下文，估算）",
     [" + ".join(mb(n) for _, n, _ in KV[m]) for m in SHORT_NAMES]),
    ("", "权重（INT8）", [f"≈{mb(FM_E.PARAMS_B[m] * 1e9)}" for m in SHORT_NAMES]),
]
_cv_parts, _cv_tot = COMP[0][1], COMP[0][2]
KEY = [
    f"三个模型共用一套 transformer 算子（Linear、注意力、归一化、RoPE、KV cache、采样），差别集中在音频侧；基础算子共 {len(OPS)} 个，"
    f"CosyVoice3 用到 {USE[0]} 个、Qwen3-TTS-12Hz {USE[1]} 个、MOSS-TTS-Nano {USE[2]} 个。",
    f"只有 CosyVoice3 有 flow：它的语音 token 只含内容（约 {CE.TOKENS[0][3]:.0f} bit / 秒），要靠 flow 生成 mel；DiT 每段跑 20 次，"
    f"约占它每秒计算量的 {100 * _top(_cv_parts)[1] / _cv_tot:.0f}%（估算）。另两个模型的 token 是完整 codec 编码，由帧内小模型逐码本生成，codec 一次前向出波形。",
    f"1 秒音频：CosyVoice3 出 25 个语音 token；Qwen3-TTS-12Hz、MOSS-TTS-Nano 主干只跑 12.5 步，但共 200 个码本 token（帧内小模型另跑 187.5 / 212.5 次）。"
    f"每秒计算量约 {COMP[0][2]:.0f} / {COMP[1][2]:.0f} / {COMP[2][2]:.0f} GFLOPs（估算）。",
]
TODO = [
    ("参数口径", "Qwen3-TTS-12Hz 推理总参数约 1.03B（主模型 0.91B + codec 解码器约 0.11B；其中 0.31B 为文本嵌入表，只查表），是否算在“< 1B”内。"),
]
FLOW_T = [f for f in FLOW if f[0] not in FLOW_TRAIN_ONLY]
TOTAL_TITLE = "TTS 大模型推理算子总表（3 个模型，只列推理）"
TOTAL_FOOT = ("注：只列推理主链路；逐层 workflow 图见“图”页，参考音（声音克隆）侧算子见“参考音与前端”页。层数、维度取自各模型 Hugging Face config；"
              "参数：Qwen3 主模型 0.91B 为权重元数据（不含 codec），总计加 codec 解码器按层估算；MOSS、CosyVoice3 按 config 逐层估算。来源：各模型 Hugging Face 仓库、GitHub 推理源码与技术报告。")
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(dict(title=TOTAL_TITLE, foot=TOTAL_FOOT, models=SHORT_NAMES, use=USE,
                   info=INFO, key=KEY, todo=TODO, flow=[[a, l, d] for a, l, _, d in FLOW_T],
                   ops=[[o[0], o[1], o[2]] + [bool(x) for x in o[4:7]] for o in OPS],
                   notation=[[l, m] for l, _, m in NOTATION]), f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- 总表（Excel 第一页）
ws = wb.create_sheet("总表", 0)
SEC = PatternFill("solid", fgColor="134074")
SUB = PatternFill("solid", fgColor="EAF2F8")
YES = PatternFill("solid", fgColor="D6E4F0")
WHITEB = Font(name="Microsoft YaHei", color="FFFFFF", bold=True, size=11)
FS = Font(name="Microsoft YaHei", size=10)
FSB = Font(name="Microsoft YaHei", size=10, bold=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
MID = Alignment(horizontal="center", vertical="center", wrap_text=True)
for col, w in zip("ABCDEF", [11, 30, 54, 24, 24, 24]):
    ws.column_dimensions[col].width = w
r = 1


def put(row, vals, fills=None, fonts=None, aligns=None, height=None):
    for j, v in enumerate(vals, 1):
        c = ws.cell(row, j, v)
        c.border = BORD
        c.font = (fonts[j - 1] if fonts else FS)
        c.alignment = (aligns[j - 1] if aligns else (LEFT if j <= 3 else MID))
        if fills and fills[j - 1]:
            c.fill = fills[j - 1]
    if height:
        ws.row_dimensions[row].height = height


def sec(title):
    global r
    r += 1 if r > 1 else 0
    for j in range(1, 7):
        c = ws.cell(r, j)
        c.fill = SEC
        c.border = BORD
    ws.cell(r, 1, title).font = WHITEB
    ws.cell(r, 1).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 26
    r += 1


def head(cols):
    global r
    put(r, cols, fills=[SUB] * 6, fonts=[FSB] * 6, aligns=[LEFT, LEFT, LEFT, MID, MID, MID], height=24)
    r += 1


def wide(label, text, fill=None, bold=False):
    """A 列标签 + B:F 合并的一行长文字。"""
    global r
    put(r, [label, text, "", "", "", ""], fills=[fill] * 6, fonts=[FSB, FSB if bold else FS, FS, FS, FS, FS], aligns=[LEFT] * 6)
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    r += 1


KEYF = PatternFill("solid", fgColor="FFF4D6")
TODOF = PatternFill("solid", fgColor="F2F2F2")
ws.cell(1, 1, TOTAL_TITLE).font = Font(name="Microsoft YaHei", size=14, bold=True, color="134074")
ws.row_dimensions[1].height = 30
r = 2
for i, k in enumerate(KEY):
    wide(f"要点 {i + 1}", k, KEYF, bold=True)

sec("一、模型、推理流程、token 消耗与计算量")
head(["", "项目", ""] + SHORT_NAMES)
ws.merge_cells(start_row=r - 1, start_column=2, end_row=r - 1, end_column=3)
for a, b, vals in INFO:
    put(r, [a, b, ""] + vals, fonts=[FSB, FS, FS, FSB, FSB, FSB])
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    r += 1

sec("二、flow 计算公式（只有 CosyVoice3 有，原因见“为什么只有CosyVoice3有flow”页；只列推理用到的公式）")
head(["", "项目", "公式", "取值 / 说明", "", ""])
ws.merge_cells(start_row=r - 1, start_column=4, end_row=r - 1, end_column=6)
ws.cell(r - 1, 4).alignment = LEFT
for a, _, u, d in FLOW_T:
    put(r, ["", a, u, d, "", ""], fonts=[FS, FS, FM, FS, FS, FS], aligns=[LEFT] * 6)
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
    r += 1
put(r, ["", "结论", "flow 迭代本身只是常量乘加；算力在 estimator（DiT 22 层）的 20 次前向", "", "", ""],
    fonts=[FS, FSB, FSB, FS, FS, FS], aligns=[LEFT] * 6)
ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
r += 1

sec(f"三、基础算子（{len(OPS)} 个；√ = 该模型用到，各自用在哪个模块见“算子大表(推理)”页；记号见“记号约定”页）")
head(["类别", "算子", "计算公式"] + [f"{m}\n用到 {u} 个" for m, u in zip(SHORT_NAMES, USE)])
for o in OPS:
    marks = ["√" if v else "" for v in o[4:7]]
    fills = [YES if v else None for v in o[4:7]]
    put(r, [o[0], o[1], o[3]] + marks, fills=[None, None, None] + fills, fonts=[FSB, FS, FM, FSB, FSB, FSB])
    r += 1

sec("待确认")
for lab, t in TODO:
    wide(lab, t, TODOF)
r += 1
ws.cell(r, 1, TOTAL_FOOT).font = FN
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
ws.cell(r, 1).alignment = WRAP
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "portrait"
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0

# ---------------------------------------------------------------- 页序、标签颜色、显示
ORDER = ["总表", "推理workflow", "算子大表(推理)", "flow公式(CosyVoice)", "为什么只有CosyVoice3有flow", "token消耗", "内存(最大feature map)",
         "模型概览", "参考音与前端", "记号约定", "CosyVoice2前代对照"]
wb._sheets = [wb[n] for n in ORDER]
for n in ORDER:
    w = wb[n]
    w.sheet_properties.tabColor = "134074" if n == "总表" else ("4A7FB5" if n in ORDER[1:7] else "A6A6A6")
    w.sheet_view.zoomScale = 100
    if n != "总表":
        w.sheet_view.showGridLines = False
        w.page_setup.orientation = "landscape"
        w.sheet_properties.pageSetUpPr.fitToPage = True
        w.page_setup.fitToWidth, w.page_setup.fitToHeight = 1, 0
wb.active = 0


_BOLD_MATH = {0x1D41A + i: chr(ord("a") + i) for i in range(26)}
_BOLD_MATH.update({0x1D400 + i: chr(ord("A") + i) for i in range(26)})
_BOLD_MATH.update({0x1D7CE + i: str(i) for i in range(10)})
_BOLD_MATH.update({0x1D6C9: "θ"})


def richify(wb):
    """把数学粗体字符（如 𝐱，在 Unicode 辅助平面、部分字体缺字）换成普通字母 + 粗体富文本。"""
    from openpyxl.cell.rich_text import CellRichText, TextBlock
    from openpyxl.cell.text import InlineFont

    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if not isinstance(v, str) or not any(ord(ch) in _BOLD_MATH for ch in v):
                    continue
                f = c.font
                runs, cur, cur_b = [], "", None
                for ch in v:
                    b = ord(ch) in _BOLD_MATH
                    if cur and b != cur_b:
                        runs.append((cur, cur_b))
                        cur = ""
                    cur += _BOLD_MATH.get(ord(ch), ch)
                    cur_b = b
                runs.append((cur, cur_b))
                c.value = CellRichText([TextBlock(InlineFont(rFont=f.name, sz=f.sz, b=bool(f.b) or b, color=f.color), t) for t, b in runs])


def autofit_rows(wb):
    """给没设行高、含换行文字的行写入估算行高（Excel / WPS 打开时不一定自动撑高）。"""
    import math
    import unicodedata
    from openpyxl.utils import get_column_letter

    def disp(s):
        return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)

    for ws in wb:
        span = {}
        for m in ws.merged_cells.ranges:
            span[(m.min_row, m.min_col)] = sum(
                ws.column_dimensions[get_column_letter(c)].width or 8.43
                for c in range(m.min_col, m.max_col + 1))
        need = {}
        for row in ws.iter_rows():
            for c in row:
                if c.value is None or isinstance(c.value, (int, float)) or not c.alignment.wrap_text:
                    continue
                text = str(c.value)
                width = span.get((c.row, c.column),
                                 ws.column_dimensions[get_column_letter(c.column)].width or 8.43)
                sz = c.font.sz or 11
                cap = max(1.0, width * 11 / sz * (1.0 if c.font.name == "Cambria" else 0.9))
                lines = sum(max(1, math.ceil(disp(t) / cap)) for t in text.split("\n"))
                need[c.row] = max(need.get(c.row, 20), lines * sz * 1.55 + 8)
        for r, h in need.items():
            cur = ws.row_dimensions[r].height
            if cur is None or cur < h:
                ws.row_dimensions[r].height = round(h, 1)


richify(wb)
autofit_rows(wb)
wb.save(OUT_XLSX)
with open(OUT_MD, "w", encoding="utf-8") as f:
    for name, t in md_parts:
        f.write(f"<!-- {name} -->\n{t}\n\n")
print("saved", OUT_XLSX, "ops:", len(OPS), USE)
