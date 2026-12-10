"""生成 TTS 大模型推理算子分析 Excel，并输出同源的 Markdown 表（供 md 文档粘贴，保证两边一致）。

运行：python _build/build_tts_operator_xlsx.py
输出：03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx
      _build/_out_tts_tables.md（Markdown 表，同一份数据）
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

OUT_XLSX = "03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx"
OUT_MD = "_build/_out_tts_tables.md"

HDR = PatternFill("solid", fgColor="134074")
WHITE = Font(name="Microsoft YaHei", color="FFFFFF", bold=True, size=10)
A1 = PatternFill("solid", fgColor="EAF2F8")
A2 = PatternFill("solid", fgColor="FFFFFF")
F = Font(name="Microsoft YaHei", size=10)
FB = Font(name="Microsoft YaHei", size=10, bold=True)
FN = Font(name="Microsoft YaHei", size=9, italic=True)
thin = Side(style="thin", color="BFC9D4")
BORD = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="center")
CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def sheet(ws, rows, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + j)].width = w
    for i, row in enumerate(rows):
        for j, val in enumerate(row, 1):
            c = ws.cell(i + 1, j, val)
            c.border = BORD
            c.font = F
            c.alignment = WRAP
            if i == 0:
                c.fill = HDR
                c.font = WHITE
                c.alignment = CEN
            else:
                c.fill = A1 if i % 2 else A2
                if j == 1:
                    c.font = FB
    ws.freeze_panes = "A2"


def note(ws, row, ncol, text, height):
    ws.cell(row, 1, text).font = FN
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)
    ws.cell(row, 1).alignment = WRAP
    ws.row_dimensions[row].height = height


def md_table(rows):
    def esc(s):
        return str(s).replace("|", "\\|").replace("\n", "<br>")
    out = ["| " + " | ".join(esc(x) for x in rows[0]) + " |",
           "|" + "---|" * len(rows[0])]
    for r in rows[1:]:
        out.append("| " + " | ".join(esc(x) if x != "" else "—" for x in r) + " |")
    return "\n".join(out)


md_parts = []
wb = openpyxl.Workbook()

# ---------------------------------------------------------------- 1 模型概览
ws = wb.active
ws.title = "模型概览"
rows = [["模型", "参数(主干LM)", "架构", "主干结构(源码默认/配置)", "采样率", "主干AR步/秒", "每帧码本数", "码本token/秒", "迭代求解", "首包(报告自测)", "出处"],
        ["CosyVoice3-0.5B", "~0.5B(另有1.5B档超限)", "LLM + flow matching(DiT) + 因果HiFT声码器", "LLM:Qwen2系,hidden 896;DiT:dim1024×22层,16头,ff_mult2", "24kHz", "25", "1", "25", "有:Euler10步×CFG2=DiT前向20次/段", "报告未给可比端侧", "FunAudioLLM/CosyVoice cosyvoice3.yaml;arXiv:2505.17589"],
        ["Qwen3-TTS-12Hz-0.6B-Base", "0.6B(talker;codec另计)", "LLM talker + MTP码本预测器 + 因果codec解码器", "talker:Qwen3系LM(层数待核权重);MTP:小transformer(源码默认5层【待核】);codec解码:8层transformer+ConvNeXt+SnakeBeta卷积上采样", "24kHz", "12.5", "16", "200", "无(codec一次前向出波形)", "97ms/RTF0.288(并发1,vLLM)", "QwenLM/Qwen3-TTS;arXiv:2601.15621"],
        ["MOSS-TTS-Nano", "0.1B(LM主干;tokenizer另计)", "纯自回归:全局transformer + 局部transformer + 音频tokenizer解码", "GPT-2式全局12层 + 局部1层", "48kHz*", "12.5", "16", "200", "无", "ONNX单核M4可流式(README)", "OpenMOSS/MOSS-TTS-Nano;arXiv:2603.18090"]]
sheet(ws, rows, [24, 20, 30, 36, 9, 10, 9, 10, 24, 22, 30])
note(ws, 5, 11, "参数口径:“参数”=主干LM/talker;音频侧(DiT/声码器/codec/tokenizer)另计、也跑端侧。"
     "按TTS预算约0.7B核总参数:CosyVoice3 = LM 0.5B + DiT约0.33B【估算:22层×14·d²,d=1024】+ 声码器约0.02B ≈ 0.85B,可能超预算;"
     "Qwen3-TTS-12Hz:codec解码器约0.19B【估算,源码默认配置】,若0.6B只指talker则总计约0.8B;MOSS-Nano:0.1B+tokenizer(完整版约0.8B,Nano版更小)【待核对权重】。三者按最坏情况总计也<1B【估算】。层数等以源码默认配置为准【待核对权重config.json】。*MOSS-Nano采样率按README,报告通用tokenizer为24kHz。", 58)

# ---------------------------------------------------------------- 2 推理workflow
ws = wb.create_sheet("推理workflow")
H = ["模型", "步骤", "模块", "输入 → 输出", "主要基础算子", "每1秒音频执行次数"]
wf = [
    ["CosyVoice3", "0(可离线)", "参考音处理(克隆时一次)", "参考音 → 说话人向量 + prompt语音token + prompt mel", "见“参考音与前端”表", "每个音色一次;固定音色可预存"],
    ["", "1", "文本前端(CPU)", "文本 → 文本正则化 → 分词id", "规则/查表(CPU)", "每句一次"],
    ["", "2", "LLM 自回归(Qwen2系)", "[文本emb, prompt token] → 语音token(单码本,6561类)", "Embedding、Linear、RMSNorm、RoPE、注意力(QKᵀ/Softmax/PV)、SwiGLU、Add、KV cache、采样", "25步(每步1个token)"],
    ["", "3", "Flow编码", "语音token → 条件μ(80维,50Hz)", "Embedding、因果Conv1d(PreLookahead)、LeakyReLU、repeat上采样×2、Linear(说话人投影)", "每块1次"],
    ["", "4", "Flow matching 解码", "噪声x₀ + μ + 说话人 + prompt mel → mel(80维,50Hz)", "Euler更新(标量乘+加)、CFG合并;estimator=DiT:Linear、LayerNorm、adaLN调制(乘)、RoPE、注意力、GELU、分组Conv1d+Mish", "DiT前向20次/段(10步×CFG2);每次处理当段全部mel帧"],
    ["", "5", "因果HiFT声码器", "mel → 24kHz波形", "F0预测(Conv1d+ELU+Linear+abs)→NSF正弦源(cumsum、sin、Linear、Tanh)→STFT→转置卷积上采样(8,5,3)+ResBlock(Snake、Conv1d)+LeakyReLU→exp/sin→iSTFT→clamp", "1次前向(50 mel帧→24000点)"],
    ["Qwen3-TTS-12Hz", "0(可离线)", "参考音处理(克隆时一次)", "参考音 → mel → 说话人向量;(ICL模式另需codec编码器得参考码本)", "见“参考音与前端”表", "每个音色一次"],
    ["", "1", "文本前端", "文本 → 分词id", "查表(CPU)", "每句一次"],
    ["", "2", "Talker 自回归(Qwen3系)", "文本+码本双轨 → 每帧第0码本", "Embedding、Linear、RMSNorm(含QK-norm)、RoPE、注意力、SwiGLU、Add、KV cache、采样", "12.5步"],
    ["", "3", "MTP码本预测器(小transformer,自回归)", "talker隐状态+第0码本 → 第1~15码本", "同上(源码默认5层【待核】);每帧内逐个码本生成", "12.5×15=187.5步"],
    ["", "4", "Codec解码器(因果流式)", "16码本 → 24kHz波形", "码本查表+求和、因果Conv1d、8层transformer(RMSNorm/SwiGLU/滑窗72注意力/LayerScale)、ConvNeXt(深度卷积/LayerNorm/GELU/Linear)、转置卷积(总×1920)、SnakeBeta、clamp", "1次前向(12.5帧→24000点);每包4帧=320ms"],
    ["MOSS-TTS-Nano", "0(可离线)", "参考音处理(克隆时一次)", "参考音 → 音频tokenizer编码 → 参考码本", "tokenizer编码器【待核对权重代码】", "每个音色一次"],
    ["", "1", "文本前端", "文本 → 正则化 → 分词id", "规则/查表(CPU)", "每句一次"],
    ["", "2", "全局transformer 自回归(GPT-2式,12层)", "文本+参考码本 → 每帧1个隐状态", "Embedding、Linear、LayerNorm、RoPE、注意力、GELU、Add、KV cache", "12.5步"],
    ["", "3", "局部transformer 自回归(1层)", "帧隐状态 → 16个码本", "同上 + 采样", "12.5×16=200步"],
    ["", "4", "音频tokenizer解码", "16码本 → 波形", "码本查表+求和、transformer、卷积上采样【具体算子待核对权重代码】", "1次前向"],
]
rows = [H] + wf
sheet(ws, rows, [16, 9, 26, 34, 60, 26])
note(ws, len(rows) + 2, 6, "只列推理。“每1秒音频执行次数”按帧率推算(估算);首包和RTF需实测。CosyVoice3流式按chunk(25 token=1秒)分块跑步骤3–5。", 30)
md_parts.append(("workflow", md_table(rows)))

# ---------------------------------------------------------------- 3 算子大表
ws = wb.create_sheet("算子大表(推理)")
H = ["类别", "基础算子", "计算公式", "CosyVoice3 用在哪", "Qwen3-TTS-12Hz 用在哪", "MOSS-Nano 用在哪"]
ops = [
    # 矩阵乘
    ("矩阵乘", "Linear / MatMul(激活×权重)", "LLM的QKVO与FFN;DiT;输出头", "talker、MTP、codec transformer;ConvNeXt点卷积", "全局/局部transformer;输出头"),
    ("", "MatMul(激活×激活:Q·Kᵀ、P·V)", "LLM、DiT自注意力", "talker、MTP、codec(滑窗72)注意力", "全局/局部注意力"),
    # 卷积
    ("卷积", "Conv1d(含因果、空洞、1×1)", "PreLookahead;F0预测5层;HiFT ResBlock;conv_post", "codec解码:pre_conv、残差单元(空洞1/3/9)、输出层", "tokenizer解码【待核】"),
    ("", "分组/深度Conv1d", "DiT位置卷积(分组)", "ConvNeXt深度卷积(k=7)", ""),
    ("", "ConvTranspose1d(转置卷积上采样)", "HiFT上采样×8,×5,×3", "codec上采样×2,×2,×8,×5,×4,×3(总×1920)", "tokenizer解码【待核】"),
    ("", "Pad(零/反射)", "因果左pad;ReflectionPad1d", "因果左pad", ""),
    # 归一化
    ("归一化", "RMSNorm", "LLM每层2次", "talker、MTP、codec transformer;QK-norm", ""),
    ("", "LayerNorm", "DiT每层2次(无仿射)", "ConvNeXt块", "全局/局部transformer"),
    # 激活
    ("激活", "SiLU(x·sigmoid(x))", "LLM的SwiGLU;DiT时间嵌入与adaLN的MLP", "talker/MTP/codec的SwiGLU", ""),
    ("", "GELU", "DiT FeedForward", "ConvNeXt", "全局/局部FFN"),
    ("", "Mish", "DiT位置卷积", "", ""),
    ("", "ELU", "F0预测", "", ""),
    ("", "LeakyReLU", "Flow编码、HiFT", "", ""),
    ("", "Snake / SnakeBeta(x+sin²(αx)/β)", "HiFT ResBlock(Snake)", "codec解码全程(SnakeBeta)", "【待核】"),
    ("", "Tanh", "NSF源合成", "", ""),
    # 非线性数学
    ("非线性数学", "Softmax(exp+求和+除法)", "LLM、DiT注意力;采样前", "注意力;采样前", "注意力;采样前"),
    ("", "Exp", "HiFT输出幅度exp(·)", "", ""),
    ("", "Sin / Cos", "RoPE角表;时间嵌入;NSF正弦源;HiFT相位", "RoPE角表;SnakeBeta内的sin", "RoPE角表"),
    ("", "Cumsum(累加)", "NSF正弦源相位累加", "", ""),
    ("", "Abs / Clamp", "F0输出abs;波形限幅clamp", "波形限幅clamp", ""),
    # 逐元素
    ("逐元素", "Add(残差、偏置、码本求和)", "每层残差2次;CFG", "每层残差2次;多码本求和", "每层残差2次"),
    ("", "Mul(激活×激活:门控、调制、旋转)", "SwiGLU门;adaLN x·(1+scale)、gate;RoPE", "SwiGLU门;RoPE", "RoPE"),
    ("", "Mul/Add(×常量:缩放、Euler、CFG)", "Euler更新;CFG合并;注意力1/√d", "LayerScale;注意力1/√d", "注意力1/√d"),
    # 数据搬移
    ("数据搬移", "Embedding查表(gather)", "文本/语音token嵌入", "文本/码本嵌入;codec码本反量化", "文本/码本嵌入;tokenizer码本"),
    ("", "Concat / Split / Chunk", "DiT输入拼接;adaLN拆6份;STFT实虚拼接", "文本+码本双轨拼接", "【待核】"),
    ("", "Reshape / Transpose", "多头拆分;通道/时间转置", "同左", "同左"),
    ("", "Repeat(复制上采样、GQA)", "token→mel ×2;GQA repeat_kv;说话人广播", "GQA repeat_kv(16/2)", ""),
    ("", "KV cache读写", "LLM每步", "talker、MTP每步", "全局/局部每步"),
    # 频域
    ("频域", "STFT", "HiFT对NSF源做STFT(n_fft16,hop4)", "", ""),
    ("", "iSTFT", "HiFT输出(n_fft16,hop4)", "", ""),
    # 控制/采样
    ("控制与采样", "采样(Top-k/Top-p、随机抽样、重复惩罚)", "LLM每步(RAS)", "talker、MTP每步", "全局/局部每步"),
    ("", "Argmax / 比较(停止符)", "LLM判停", "talker判停", "判停"),
    ("", "随机数(高斯噪声)", "flow初始噪声x₀;NSF噪声", "", ""),
    ("", "循环控制(自回归/固定步迭代)", "LLM 25步/秒;Euler 10步×CFG2", "talker 12.5步/秒;MTP每帧15步", "全局12.5步/秒;局部每帧16步"),
]
FORMULA = {
    "Linear / MatMul(激活×权重)": "y = W·x + b",
    "MatMul(激活×激活:Q·Kᵀ、P·V)": "S = Q·Kᵀ/√d;O = softmax(S)·V",
    "Conv1d(含因果、空洞、1×1)": "y[o,t] = Σ_c Σ_k W[o,c,k]·x[c, t·s + k·d] + b(因果:只用t及以前)",
    "分组/深度Conv1d": "同Conv1d,但每个输出通道只看本组输入通道(深度卷积:每组1通道)",
    "ConvTranspose1d(转置卷积上采样)": "y[t·s + k] += W[k]·x[t](每个输入点乘核后按步长s错位叠加)",
    "Pad(零/反射)": "两端补0,或镜像复制边界样点",
    "RMSNorm": "y = x / √(mean(x²) + ε) · γ",
    "LayerNorm": "y = (x − μ) / √(σ² + ε) · γ + β",
    "SiLU(x·sigmoid(x))": "SiLU(x) = x·σ(x),σ(x)=1/(1+e^(−x));SwiGLU = W₂·(SiLU(W₁x) ⊙ W₃x)",
    "GELU": "x·Φ(x) ≈ 0.5x·(1 + tanh(√(2/π)·(x + 0.044715x³)))",
    "Mish": "x·tanh(ln(1 + eˣ))",
    "ELU": "x(x>0);α·(eˣ − 1)(x≤0)",
    "LeakyReLU": "max(x, a·x),a=0.1(HiFT)/0.01(Flow编码)",
    "Snake / SnakeBeta(x+sin²(αx)/β)": "Snake:x + sin²(αx)/α;SnakeBeta:x + sin²(αx)/β(α、β每通道可学)",
    "Tanh": "(eˣ − e^(−x)) / (eˣ + e^(−x))",
    "Softmax(exp+求和+除法)": "pᵢ = e^(xᵢ − max x) / Σⱼ e^(xⱼ − max x)",
    "Exp": "幅度 = e^x",
    "Sin / Cos": "RoPE:[x₁,x₂]→[x₁cosθ − x₂sinθ, x₁sinθ + x₂cosθ],θ = pos·10000^(−2i/d)",
    "Cumsum(累加)": "y_t = Σ_(τ≤t) x_τ;NSF相位 φ_t = 2π·Σ f0_τ / fs,源 = sin(φ_t)",
    "Abs / Clamp": "|x|;min(max(x, −a), a)",
    "Add(残差、偏置、码本求和)": "y = x₁ + x₂",
    "Mul(激活×激活:门控、调制、旋转)": "y = x₁ ⊙ x₂;adaLN:LN(x)·(1 + scale) + shift,输出再 ·gate",
    "Mul/Add(×常量:缩放、Euler、CFG)": "y = c·x + b(c为常数或每步固定标量)",
    "Embedding查表(gather)": "y = E[id, :](取表中第id行)",
    "Concat / Split / Chunk": "按某一维拼接 / 切开,不做计算",
    "Reshape / Transpose": "只改数据排布,不做计算",
    "Repeat(复制上采样、GQA)": "y[t] = x[⌊t/r⌋](每帧复制r次)",
    "KV cache读写": "K = [K_past; k_t],V = [V_past; v_t](每步追加一行)",
    "STFT": "X[f,m] = Σ_n x[n + mH]·w[n]·e^(−j2πfn/N),N=16,H=4",
    "iSTFT": "x[n] = Σ_m w[n − mH]·IDFT(X[:,m])[n − mH] / Σ_m w²[n − mH]",
    "采样(Top-k/Top-p、随机抽样、重复惩罚)": "p = softmax(logits / T),只保留前k个或累计概率≤p的候选,再按p抽样",
    "Argmax / 比较(停止符)": "id = argmax(logits);id == EOS 则停止",
    "随机数(高斯噪声)": "x₀ ~ N(0, I)",
    "循环控制(自回归/固定步迭代)": "自回归:token_(t+1) = f(token_(≤t));Euler迭代见“flow公式”表",
}
assert set(FORMULA) == {o[1] for o in ops}, set(o[1] for o in ops) ^ set(FORMULA)
ops = [(o[0], o[1], FORMULA[o[1]]) + tuple(o[2:]) for o in ops]
rows = [H] + [list(o) for o in ops]
sheet(ws, rows, [11, 28, 46, 36, 36, 24])
USE = [sum(1 for o in ops if (o[3 + j] or "") and "【待核" not in o[3 + j]) for j in range(3)]
note(ws, len(rows) + 2, 6,
     f"共{len(ops)}个基础算子,只列推理;CosyVoice3用到{USE[0]}个、Qwen3-TTS-12Hz用到{USE[1]}个、MOSS-Nano用到{USE[2]}个。"
     "“用在哪”为空=该模型不用;【待核】=MOSS-Nano模型代码随权重发布,待拿到权重核对。参考音/克隆侧算子见“参考音与前端”表。", 36)
md_parts.append(("ops", md_table(rows)))
OPS_SUMMARY = (len(ops), USE)

# ---------------------------------------------------------------- 4 参考音与前端
ws = wb.create_sheet("参考音与前端")
H = ["模型", "环节", "做什么", "主要算子", "何时运行"]
fe = [
    ["CosyVoice3", "文本正则化", "数字/符号读法、分句(wetext或ttsfrd)", "规则匹配、查表", "每句"],
    ["", "说话人向量(CAM++,ONNX)", "参考音 → kaldi fbank(80维) → 192维说话人向量", "STFT/fbank;卷积网络(Conv、BN、ReLU为主)【据CAM++公开结构,待核ONNX】", "克隆新音色时一次"],
    ["", "参考音语音token(speech tokenizer v3,ONNX)", "参考音 → whisper log-mel(128维) → prompt token(25Hz)", "STFT、log;transformer编码器【待核ONNX】", "克隆新音色时一次"],
    ["", "参考音mel", "参考音 → 80维mel(n_fft1920,hop480)作flow的prompt", "STFT、mel滤波矩阵乘、log", "克隆新音色时一次"],
    ["Qwen3-TTS-12Hz", "说话人编码器", "参考音 → mel → 说话人向量", "STFT、sqrt;Conv1d、ReLU、Res2Net、SE(Sigmoid)、注意力统计池化(Tanh、Softmax、sqrt)", "克隆新音色时一次"],
    ["", "codec编码器(ICL克隆模式)", "参考音 → 参考码本", "卷积+transformer编码(基于Mimi)【待核】", "克隆新音色时一次"],
    ["MOSS-TTS-Nano", "文本正则化", "规则清洗", "规则匹配", "每句"],
    ["", "音频tokenizer编码", "参考音 → 参考码本", "【待核对权重代码】", "克隆新音色时一次"],
]
rows = [H] + fe
sheet(ws, rows, [16, 30, 40, 52, 18])
note(ws, len(rows) + 2, 5, "这部分只在登记新音色(声音克隆)时跑一次;固定音色可离线算好存起来。若要实时克隆(12-10电话提到),这部分也要在端侧跑,主要新增STFT/mel提取。", 30)
md_parts.append(("frontend", md_table(rows)))

# ---------------------------------------------------------------- 5 flow公式
ws = wb.create_sheet("flow公式(CosyVoice)")
rows = [["项", "公式/取值", "说明"],
        ["方法", "Conditional Flow Matching(OT-CFM)+CFG", "CosyVoice3(前代v2同此);Qwen3-TTS-12Hz、MOSS-Nano无flow/diffusion"],
        ["两版差异", "仅estimator不同:v2=Matcha U-Net, v3=DiT(22层)", "求解器/步数/CFG完全相同"],
        ["概率路径", "x_t=(1-(1-σ_min)·t)·x_0+t·x_1", "σ_min=1e-6; x_0~N(0,I), x_1目标mel"],
        ["目标向量场", "u_t(x)=x_1-(1-σ_min)·x_0", "直线路径,与t无关"],
        ["推理步数", "n_timesteps=10", "Euler固定步"],
        ["时间表(cosine)", "t=1-cos(t_raw·π/2), t_raw=k/10", "t_scheduler='cosine'"],
        ["Euler更新", "x_{k+1}=x_k+Δt_k·v_θ(x_k,t_k,μ,spk,cond)", "μ=编码器条件,spk=说话人,cond=prompt mel"],
        ["CFG(α=0.7)", "v=(1+α)·v_θ(…cond)-α·v_θ(…∅)", "inference_cfg_rate=0.7"],
        ["每段mel estimator前向次数", "10×2=20次", "flow端侧算力/延迟主要来源"],
        ["基础算子①Euler更新", "标量乘+逐元素加", "每段10次"],
        ["基础算子②CFG合并", "标量乘+逐元素减", "每段10次"],
        ["基础算子③时间表/时间嵌入", "cos、正弦嵌入,只与步号k有关", "可离线预先算好"],
        ["基础算子④初始噪声x_0", "高斯随机数", "每段1次"],
        ["基础算子⑤estimator(DiT 22层)", "Linear、LayerNorm、adaLN调制(激活×激活乘)、RoPE、注意力(Softmax、激活×激活矩阵乘)、GELU、分组Conv1d+Mish", "每段20次(10步×CFG 2路)"],
        ["结论", "flow迭代本身只是标量乘加;算力在estimator的20次前向", "降次数:去CFG(20→10)、少步蒸馏(如MeanFlow 16→4步)"]]
sheet(ws, rows, [26, 52, 42])

# ---------------------------------------------------------------- 6 token消耗
ws = wb.create_sheet("token消耗")
rows = [["模型", "采样率", "主干AR步/秒(决定延迟)", "帧内小模型步/秒", "每帧码本数", "码本token/秒(决定codec解码量)", "每帧音频", "出处"],
        ["CosyVoice3-0.5B", "24kHz", "25", "无(另有flow:DiT前向20次/段)", "1", "25", "40ms", "cosyvoice3.yaml(前代v2同25Hz)"],
        ["Qwen3-TTS-12Hz-0.6B", "24kHz", "12.5", "MTP 12.5×15=187.5", "16(1语义+15声学)", "200", "80ms", "arXiv:2601.15621;modeling_qwen3_tts.py"],
        ["MOSS-TTS-Nano", "48kHz*", "12.5", "局部层 12.5×16=200", "16", "200", "80ms", "arXiv:2603.18090;config n_vq=16"]]
sheet(ws, rows, [22, 9, 20, 26, 16, 24, 10, 32])
note(ws, 6, 8, "“1秒音频多少token”分两问:主干AR步/秒(决定首包/延迟)与码本token/秒(决定codec解码量)。Qwen3的MTP、MOSS的局部层是每帧内的小模型循环,也要逐步跑。"
     "对比文本:中文语速约4字/秒,1秒语音的码本token数是文本token的约6–50倍(估算)。", 42)
md_parts.append(("token", md_table(rows)))

# ---------------------------------------------------------------- 7 前代对照
ws = wb.create_sheet("CosyVoice2前代对照")
rows = [["环节", "CosyVoice2(前代)", "CosyVoice3(正文选用)", "算子差异"],
        ["主干LLM", "Qwen2.5-0.5B(Qwen2LM)", "Qwen2系(CosyVoice3LM),hidden 896", "同类,LLM算子一致"],
        ["Flow编码器", "UpsampleConformerEncoder(6层相对位置注意力)", "PreLookaheadLayer(因果卷积)+repeat上采样", "v3去掉Conformer,相对位置注意力消失"],
        ["Flow estimator", "Matcha 1D U-Net(Conv1d/GroupNorm/Mish/ResnetBlock1D+少量自注意力)", "DiT(22层:adaLN调制+自注意力+RoPE+GELU FF;输入端分组卷积+Mish)", "v3为transformer为主;GroupNorm消失,Mish仍在位置卷积;增adaLN调制"],
        ["声码器", "HiFTGenerator", "CausalHiFTGenerator(全因果)", "Snake/NSF/STFT/iSTFT两版相同,v3流式友好"],
        ["CFM/token率", "Euler10步+CFG0.7,25Hz", "相同", "flow公式两版通用"]]
sheet(ws, rows, [14, 40, 44, 40])

# ---------------------------------------------------------------- 0 总表(一张表放全部内容,放第一页)
ws = wb.create_sheet("总表", 0)
SEC = PatternFill("solid", fgColor="134074")
SUB = PatternFill("solid", fgColor="EAF2F8")
YES = PatternFill("solid", fgColor="D6E4F0")
PEND = PatternFill("solid", fgColor="EDEDED")
WHITEB = Font(name="Microsoft YaHei", color="FFFFFF", bold=True, size=11)
FS = Font(name="Microsoft YaHei", size=10)
FSB = Font(name="Microsoft YaHei", size=10, bold=True)
FM = Font(name="Consolas", size=10)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
MID = Alignment(horizontal="center", vertical="center", wrap_text=True)
for col, w in zip("ABCDEF", [11, 31, 46, 19, 19, 19]):
    ws.column_dimensions[col].width = w
SHORT = {
    "Conv1d(含因果、空洞、1×1)": "y[o,t] = Σ_c Σ_k W[o,c,k]·x[c, t+k·d] + b",
    "分组/深度Conv1d": "同Conv1d,每组只连本组通道",
    "ConvTranspose1d(转置卷积上采样)": "y[t·s+k] += W[k]·x[t](按步长s错位叠加)",
    "Pad(零/反射)": "两端补0或镜像边界",
    "SiLU(x·sigmoid(x))": "x·σ(x);SwiGLU = W₂(SiLU(W₁x) ⊙ W₃x)",
    "Snake / SnakeBeta(x+sin²(αx)/β)": "x + sin²(αx)/β",
    "Sin / Cos": "RoPE:旋转 θ = pos·10000^(−2i/d)",
    "Cumsum(累加)": "y_t = Σ_(τ≤t) x_τ",
    "Mul(激活×激活:门控、调制、旋转)": "y = x₁ ⊙ x₂",
    "Mul/Add(×常量:缩放、Euler、CFG)": "y = c·x + b",
    "Embedding查表(gather)": "y = E[id, :]",
    "Concat / Split / Chunk": "拼接 / 切分,无计算",
    "Reshape / Transpose": "改排布,无计算",
    "Repeat(复制上采样、GQA)": "每帧复制 r 次",
    "KV cache读写": "K = [K_past; k_t],V 同理",
    "STFT": "X[f,m] = Σ_n x[n+mH]·w[n]·e^(−j2πfn/N)",
    "iSTFT": "逐帧 IDFT × 窗 → 重叠相加",
    "采样(Top-k/Top-p、随机抽样、重复惩罚)": "softmax(logits/T) → 截断 → 抽样",
    "Argmax / 比较(停止符)": "argmax(logits);== EOS 停",
    "循环控制(自回归/固定步迭代)": "自回归 / 固定步迭代",
    "MatMul(激活×激活:Q·Kᵀ、P·V)": "S = Q·Kᵀ/√d;O = softmax(S)·V",
    "Softmax(exp+求和+除法)": "pᵢ = e^(xᵢ−max) / Σⱼ e^(xⱼ−max)",
    "Add(残差、偏置、码本求和)": "y = x₁ + x₂",
    "Abs / Clamp": "|x|;min(max(x,−a),a)",
    "GELU": "x·Φ(x),Φ为标准正态分布函数",
    "LeakyReLU": "max(x, a·x)",
    "Tanh": "(eˣ − e⁻ˣ)/(eˣ + e⁻ˣ)",
}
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
    ws.cell(r, 1).alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 24
    r += 1


def head(cols):
    global r
    put(r, cols, fills=[SUB] * 6, fonts=[FSB] * 6, aligns=[LEFT, LEFT, LEFT, MID, MID, MID])
    r += 1


ws.cell(1, 1, "TTS 大模型推理算子总表(3 个 < 1B 模型,只列推理)").font = Font(name="Microsoft YaHei", size=14, bold=True)
ws.row_dimensions[1].height = 26
r = 2

sec("一、模型、推理流程与 token 消耗")
head(["", "项目", "说明", "CosyVoice3", "Qwen3-TTS-12Hz", "MOSS-Nano"])
info = [
    ("模型", "主干参数", "主干 LM / talker", "0.5B", "0.6B", "0.1B"),
    ("", "总参数(估算)", "含声码器 / codec / tokenizer", "≈0.85B", "≈0.8B", "≤0.9B【待核】"),
    ("", "架构", "", "LLM+flow+声码器", "LLM+MTP+codec", "纯自回归+codec"),
    ("推理流程", "① 主干自回归", "每 1 秒音频执行次数", "LLM 25 步", "Talker 12.5 步", "全局层 12.5 步"),
    ("", "② 帧内 / 中间模块", "", "Flow 编码 1 次", "MTP 187.5 步", "局部层 200 步"),
    ("", "③ 声学解码", "", "Flow(DiT) 20 次/段", "Codec 解码 1 次", "Tokenizer 解码 1 次"),
    ("", "④ 声码器", "", "HiFT 1 次", "—", "—"),
    ("token", "主干步 / 秒", "决定首包延迟", "25", "12.5", "12.5"),
    ("", "每帧码本数", "", "1", "16", "16"),
    ("", "码本 token / 秒", "帧率 × 每帧码本数", "25", "200", "200"),
    ("", "每帧音频", "", "40 ms", "80 ms", "80 ms"),
]
for i, row in enumerate(info):
    put(r, list(row), fonts=[FSB, FS, FS, FSB, FSB, FSB])
    r += 1

sec("二、flow 计算公式(只有 CosyVoice3 有 flow:OT-CFM + CFG)")
head(["", "项目", "公式", "取值", "", ""])
ws.merge_cells(start_row=r - 1, start_column=4, end_row=r - 1, end_column=6)
ws.cell(r - 1, 4).alignment = LEFT
flow = [("", "概率路径", "x_t = (1 − (1 − σ_min)·t)·x₀ + t·x₁", "σ_min = 1e-6"),
        ("", "目标向量场", "u_t = x₁ − (1 − σ_min)·x₀", "直线路径"),
        ("", "时间表", "t_k = 1 − cos(π/2 · k/N)", "N = 10"),
        ("", "Euler 更新", "x_(k+1) = x_k + Δt_k · v", "10 步"),
        ("", "CFG 合并", "v = (1+α)·v_θ(cond) − α·v_θ(∅)", "α = 0.7"),
        ("", "estimator 前向", "10 步 × 2 路", "20 次 / 段(DiT 22 层)")]
for row in flow:
    put(r, list(row) + ["", ""], fonts=[FS, FS, FM, FS, FS, FS], aligns=[LEFT, LEFT, LEFT, LEFT, LEFT, LEFT])
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
    r += 1
put(r, ["", "结论", "flow 迭代本身只是标量乘加;算力在 estimator 的 20 次前向", "", "", ""],
    fonts=[FS, FSB, FSB, FS, FS, FS], aligns=[LEFT] * 6)
ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
r += 1

sec(f"三、基础算子({len(ops)} 个;√ = 该模型用到,各自用在哪个模块见“算子大表(推理)”页)")
head(["类别", "算子", "计算公式", f"CosyVoice3({USE[0]})", f"Qwen3-TTS({USE[1]})", f"MOSS-Nano({USE[2]})"])
for o in ops:
    marks, fills = [], []
    for v in o[3:6]:
        v = (v or "").strip()
        if not v or v == "—":
            marks.append(""); fills.append(None)
        elif "【待核" in v:
            marks.append("待核"); fills.append(PEND)
        else:
            marks.append("√"); fills.append(YES)
    name = o[1]
    put(r, [o[0], name, SHORT.get(name, o[2])] + marks, fills=[None, None, None] + fills,
        fonts=[FSB, FS, FM, FSB, FSB, FSB])
    r += 1
r += 1
ws.cell(r, 1, "注:只列推理;参考音(声音克隆)侧算子见“参考音与前端”页。总参数与层数按源码默认配置估算【待核对权重】;MOSS-Nano 的 tokenizer 模型代码随权重发布,4 个算子标“待核”。来源:各模型 GitHub 源码与技术报告。").font = FN
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
ws.cell(r, 1).alignment = WRAP
ws.row_dimensions[r].height = 32
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "portrait"
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 1

wb.save(OUT_XLSX)
with open(OUT_MD, "w", encoding="utf-8") as f:
    for name, t in md_parts:
        f.write(f"<!-- {name} -->\n{t}\n\n")
print("saved", OUT_XLSX, "ops:", OPS_SUMMARY)
