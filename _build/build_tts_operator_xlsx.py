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
        ["Qwen3-TTS-12Hz-0.6B-Base", "0.6B(talker;codec另计)", "LLM talker + MTP码本预测器 + 因果codec解码器", "talker:Qwen3系LM(层数待核权重);MTP:小transformer(源码默认5层);codec解码:8层transformer+ConvNeXt+SnakeBeta卷积上采样", "24kHz", "12.5", "16", "200", "无(codec一次前向出波形)", "97ms/RTF0.288(并发1,vLLM)", "QwenLM/Qwen3-TTS;arXiv:2601.15621"],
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
    ["", "3", "MTP码本预测器(小transformer,自回归)", "talker隐状态+第0码本 → 第1~15码本", "同上(5层,源码默认);每帧内逐个码本生成", "12.5×15=187.5步"],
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
H = ["类别", "基础算子", "计算公式", "CosyVoice3 用在哪", "Qwen3-TTS-12Hz 用在哪", "MOSS-Nano 用在哪", "板端NPU初判(按团队INT8部署流程;✅流程已覆盖/⚠️有代价/❓未覆盖)"]
ops = [
    # 矩阵乘
    ("矩阵乘", "Linear / MatMul(激活×权重)", "LLM的QKVO与FFN;DiT;输出头", "talker、MTP、codec transformer;ConvNeXt点卷积", "全局/局部transformer;输出头", "✅INT8×INT8→INT32累加;权重分通道量化(等价1×1卷积)"),
    ("", "MatMul(激活×激活:Q·Kᵀ、P·V)", "LLM、DiT自注意力", "talker、MTP、codec(滑窗72)注意力", "全局/局部注意力", "❓两边都是激活,zp≠0时多一倍乘法;需对称量化"),
    # 卷积
    ("卷积", "Conv1d(含因果、空洞、1×1)", "PreLookahead;F0预测5层;HiFT ResBlock;conv_post", "codec解码:pre_conv、残差单元(空洞1/3/9)、输出层", "tokenizer解码【待核】", "✅板端主力算子;因果左padding值须为量化0"),
    ("", "分组/深度Conv1d", "DiT位置卷积(分组)", "ConvNeXt深度卷积(k=7)", "", "⚠️卷积类;分组数是否原生支持需确认"),
    ("", "ConvTranspose1d(转置卷积上采样)", "HiFT上采样×8,×5,×3", "codec上采样×2,×2,×8,×5,×4,×3(总×1920)", "tokenizer解码【待核】", "⚠️可真量化;stride≠kernel时累加方式不同,需逐层核对"),
    ("", "Pad(零/反射)", "因果左pad;ReflectionPad1d", "因果左pad", "", "✅零pad;⚠️反射pad为数据搬移"),
    # 归一化
    ("归一化", "RMSNorm", "LLM每层2次", "talker、MTP、codec transformer;QK-norm", "", "❓平方均值+开方+除法;需查表/倒数近似或放CPU"),
    ("", "LayerNorm", "DiT每层2次(无仿射)", "ConvNeXt块", "全局/局部transformer", "❓同RMSNorm(多一次减均值)"),
    # 激活
    ("激活", "SiLU(x·sigmoid(x))", "LLM的SwiGLU;DiT时间嵌入与adaLN的MLP", "talker/MTP/codec的SwiGLU", "", "⚠️PWL分段线性近似"),
    ("", "GELU", "DiT FeedForward", "ConvNeXt", "全局/局部FFN", "⚠️PWL分段线性近似"),
    ("", "Mish", "DiT位置卷积", "", "", "⚠️PWL分段线性近似"),
    ("", "ELU", "F0预测", "", "", "⚠️PWL分段线性近似"),
    ("", "LeakyReLU", "Flow编码、HiFT", "", "", "✅ReLU类,两段线性"),
    ("", "Snake / SnakeBeta(x+sin²(αx)/β)", "HiFT ResBlock(Snake)", "codec解码全程(SnakeBeta)", "【待核】", "⚠️周期函数,PWL拟合难;或换LeakyReLU重训"),
    ("", "Tanh", "NSF源合成", "", "", "⚠️PWL分段线性近似"),
    # 非线性数学
    ("非线性数学", "Softmax(exp+求和+除法)", "LLM、DiT注意力;采样前", "注意力;采样前", "注意力;采样前", "❓需查表或放CPU,宜16bit"),
    ("", "Exp", "HiFT输出幅度exp(·)", "", "", "⚠️查表近似"),
    ("", "Sin / Cos", "RoPE角表;时间嵌入;NSF正弦源;HiFT相位", "RoPE角表;SnakeBeta内的sin", "RoPE角表", "⚠️RoPE、时间嵌入可离线存表;运行时sin需查表"),
    ("", "Cumsum(累加)", "NSF正弦源相位累加", "", "", "❓逐点串行;放CPU/DSP"),
    ("", "Abs / Clamp", "F0输出abs;波形限幅clamp", "波形限幅clamp", "", "✅可由ReLU/饱和实现(判断)"),
    # 逐元素
    ("逐元素", "Add(残差、偏置、码本求和)", "每层残差2次;CFG", "每层残差2次;多码本求和", "每层残差2次", "⚠️两路量化参数不同→反量化·浮点加·再量化"),
    ("", "Mul(激活×激活:门控、调制、旋转)", "SwiGLU门;adaLN x·(1+scale)、gate;RoPE", "SwiGLU门;RoPE", "RoPE", "❓激活×激活逐元素乘"),
    ("", "Mul/Add(×常量:缩放、Euler、CFG)", "Euler更新;CFG合并;注意力1/√d", "LayerScale;注意力1/√d", "注意力1/√d", "✅可折进量化scale"),
    # 数据搬移
    ("数据搬移", "Embedding查表(gather)", "文本/语音token嵌入", "文本/码本嵌入;codec码本反量化", "文本/码本嵌入;tokenizer码本", "❓查表不在板端流程内;放CPU或改写为矩阵乘"),
    ("", "Concat / Split / Chunk", "DiT输入拼接;adaLN拆6份;STFT实虚拼接", "文本+码本双轨拼接", "【待核】", "⚠️拼接两路量化参数需对齐"),
    ("", "Reshape / Transpose", "多头拆分;通道/时间转置", "同左", "同左", "⚠️数据搬移,增加访存"),
    ("", "Repeat(复制上采样、GQA)", "token→mel ×2;GQA repeat_kv;说话人广播", "GQA repeat_kv(16/2)", "", "✅纯复制"),
    ("", "KV cache读写", "LLM每步", "talker、MTP每步", "全局/局部每步", "❓每步变长;板端固定尺寸编译需固定窗口/分块"),
    # 频域
    ("频域", "STFT", "HiFT对NSF源做STFT(n_fft16,hop4)", "", "", "❓无FFT;可改写为固定权重卷积(DFT基)"),
    ("", "iSTFT", "HiFT输出(n_fft16,hop4)", "", "", "❓同上;卷积(IDFT基)+重叠相加"),
    # 控制/采样
    ("控制与采样", "采样(Top-k/Top-p、随机抽样、重复惩罚)", "LLM每步(RAS)", "talker、MTP每步", "全局/局部每步", "❓排序+随机数;放CPU"),
    ("", "Argmax / 比较(停止符)", "LLM判停", "talker判停", "判停", "⚠️量化误差逐步累积,停止符易失效;主干宜QAT/16bit"),
    ("", "随机数(高斯噪声)", "flow初始噪声x₀;NSF噪声", "", "", "❓放CPU生成或预存"),
    ("", "循环控制(自回归/固定步迭代)", "LLM 25步/秒;Euler 10步×CFG2", "talker 12.5步/秒;MTP每帧15步", "全局12.5步/秒;局部每帧16步", "❓CPU调度多次NPU调用,或固定步展开编译"),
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
sheet(ws, rows, [11, 26, 40, 32, 32, 20, 36])
TINT = {"✅": "DFF3E3", "⚠️": "FFF1CC", "❓": "E4E4F7"}
for i, o in enumerate(ops, start=2):
    k = next(t for t in TINT if o[6].startswith(t))
    ws.cell(i, 7).fill = PatternFill("solid", fgColor=TINT[k])
cnt = {k: sum(1 for o in ops if o[6].startswith(k)) for k in ("✅", "⚠️", "❓")}
note(ws, len(rows) + 2, 7,
     f"共{len(ops)}个基础算子:✅{cnt['✅']} / ⚠️{cnt['⚠️']} / ❓{cnt['❓']}(按每行首个标记计)。"
     "本列为初判,不是目标NPU的实测或算子清单结论。依据:团队板端INT8部署流程(INT8权重×INT8数据、INT32累加、固定尺寸离线编译;原生覆盖卷积/反卷积/ReLU/逐元素加,其他激活用PWL或查表近似)。"
     "流程文档直接写到的只有卷积/反卷积/ReLU/逐元素加/PWL激活/固定尺寸编译,其余各行结论为据此推断;❓=流程未覆盖。全部待目标NPU算子清单确认。参考音/克隆侧算子见下一张表。", 44)
md_parts.append(("ops", md_table(rows)))
OPS_SUMMARY = (len(ops), cnt)

# ---------------------------------------------------------------- 4 参考音与前端
ws = wb.create_sheet("参考音与前端")
H = ["模型", "环节", "做什么", "主要算子", "何时运行", "板端NPU初判"]
fe = [
    ["CosyVoice3", "文本正则化", "数字/符号读法、分句(wetext或ttsfrd)", "规则匹配、查表", "每句", "CPU"],
    ["", "说话人向量(CAM++,ONNX)", "参考音 → kaldi fbank(80维) → 192维说话人向量", "STFT/fbank;卷积网络(Conv、BN、ReLU为主)【据CAM++公开结构,待核ONNX】", "克隆新音色时一次", "❓fbank需FFT;卷积部分✅(BN可折进卷积)"],
    ["", "参考音语音token(speech tokenizer v3,ONNX)", "参考音 → whisper log-mel(128维) → prompt token(25Hz)", "STFT、log;transformer编码器【待核ONNX】", "克隆新音色时一次", "❓FFT、log;transformer同主干"],
    ["", "参考音mel", "参考音 → 80维mel(n_fft1920,hop480)作flow的prompt", "STFT、mel滤波矩阵乘、log", "克隆新音色时一次", "❓FFT;mel矩阵乘✅"],
    ["Qwen3-TTS-12Hz", "说话人编码器", "参考音 → mel → 说话人向量", "STFT、sqrt;Conv1d、ReLU、Res2Net、SE(Sigmoid)、注意力统计池化(Tanh、Softmax、sqrt)", "克隆新音色时一次", "❓FFT、sqrt、Softmax;卷积✅;Sigmoid/Tanh⚠️PWL"],
    ["", "codec编码器(ICL克隆模式)", "参考音 → 参考码本", "卷积+transformer编码(基于Mimi)【待核】", "克隆新音色时一次", "卷积✅;transformer同主干"],
    ["MOSS-TTS-Nano", "文本正则化", "规则清洗", "规则匹配", "每句", "CPU"],
    ["", "音频tokenizer编码", "参考音 → 参考码本", "【待核对权重代码】", "克隆新音色时一次", "【待核】"],
]
rows = [H] + fe
sheet(ws, rows, [16, 26, 34, 46, 16, 32])
note(ws, len(rows) + 2, 6, "这部分只在登记新音色(声音克隆)时跑一次;固定音色可离线算好存表,板端不跑。实时克隆(12-10电话提到)则需上板,主要新增FFT类算子。", 30)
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
        ["基础算子①Euler更新", "标量乘+逐元素加,每段10次", "✅板端基础算子"],
        ["基础算子②CFG合并", "标量乘+逐元素减,每段10次", "✅板端基础算子"],
        ["基础算子③时间表/时间嵌入", "只与步号k有关", "✅可离线预算存表"],
        ["基础算子④初始噪声x_0", "高斯随机数,每段1次", "❓放CPU生成或预存"],
        ["基础算子⑤estimator(DiT 22层)", "Linear、LayerNorm、adaLN调制(激活×激活乘)、RoPE、注意力(Softmax、激活×激活矩阵乘)、GELU、分组Conv1d+Mish,每段20次", "❓同Transformer部分,待NPU算子清单"],
        ["结论", "flow本身不需特殊算子;难点是estimator的算子和20倍次数", "降次数:去CFG(20→10)、少步蒸馏(如MeanFlow 16→4步)"]]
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
rows = [["环节", "CosyVoice2(前代)", "CosyVoice3(正文选用)", "算子差异/NPU含义"],
        ["主干LLM", "Qwen2.5-0.5B(Qwen2LM)", "Qwen2系(CosyVoice3LM),hidden 896", "同类,LLM算子一致"],
        ["Flow编码器", "UpsampleConformerEncoder(6层相对位置注意力)", "PreLookaheadLayer(因果卷积)+repeat上采样", "v3去掉Conformer,相对位置注意力消失"],
        ["Flow estimator", "Matcha 1D U-Net(Conv1d/GroupNorm/Mish/ResnetBlock1D+少量自注意力)", "DiT(22层:adaLN调制+自注意力+RoPE+GELU FF;输入端分组卷积+Mish)", "v3为transformer为主;GroupNorm消失,Mish仍在位置卷积;增adaLN调制"],
        ["声码器", "HiFTGenerator", "CausalHiFTGenerator(全因果)", "Snake/NSF/STFT/iSTFT两版相同,v3流式友好"],
        ["CFM/token率", "Euler10步+CFG0.7,25Hz", "相同", "flow公式两版通用"]]
sheet(ws, rows, [14, 40, 44, 40])

wb.save(OUT_XLSX)
with open(OUT_MD, "w", encoding="utf-8") as f:
    for name, t in md_parts:
        f.write(f"<!-- {name} -->\n{t}\n\n")
print("saved", OUT_XLSX, "ops:", OPS_SUMMARY)
