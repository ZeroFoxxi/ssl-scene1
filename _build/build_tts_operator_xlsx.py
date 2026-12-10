import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
wb = openpyxl.Workbook()
HDR = PatternFill("solid", fgColor="134074"); WHITE=Font(name="Microsoft YaHei",color="FFFFFF",bold=True,size=10)
A1=PatternFill("solid",fgColor="EAF2F8"); A2=PatternFill("solid",fgColor="FFFFFF")
F=Font(name="Microsoft YaHei",size=10); FB=Font(name="Microsoft YaHei",size=10,bold=True)
thin=Side(style="thin",color="BFC9D4"); BORD=Border(left=thin,right=thin,top=thin,bottom=thin)
WRAP=Alignment(wrap_text=True,vertical="center"); CEN=Alignment(horizontal="center",vertical="center")
def sheet(ws,rows,widths):
    for j,w in enumerate(widths,1): ws.column_dimensions[chr(64+j)].width=w
    for i,row in enumerate(rows):
        for j,val in enumerate(row,1):
            c=ws.cell(i+1,j,val); c.border=BORD; c.font=F; c.alignment=WRAP
            if i==0: c.fill=HDR; c.font=WHITE; c.alignment=CEN
            else:
                c.fill=A1 if i%2 else A2
                if j==1: c.font=FB

# Sheet1 概览
ws=wb.active; ws.title="模型概览"
rows=[["模型","参数(主干LM)","架构类别","采样率","主干AR步/秒","每帧码本数","码本token/秒","flow/DiT","首包(报告自测)","出处"],
["CosyVoice2-0.5B","~0.5B(LM;flow+声码器另计)","LLM(Qwen2.5-0.5B)+flow matching(U-Net)+HiFi-GAN","24kHz","25","1","25","有:flow(U-Net),10步×2","报告未给可比端侧","FunAudioLLM/CosyVoice;arXiv:2412.10117"],
["CosyVoice3-0.5B(最新)","~0.5B(另有1.5B档超限)","LLM+flow matching(DiT,22层)+因果HiFi-GAN","24kHz","25","1","25","有:flow(DiT),10步×2","报告未给可比端侧","cosyvoice3.yaml;arXiv:2505.17589"],
["Qwen3-TTS-12Hz-0.6B-Base","0.6B(talker;codec另计)","LLM backbone+MTP多码本+因果codec解码器","24kHz","12.5","16","200","无(codec一步出波形)","97ms/RTF0.288(并发1,内部vLLM)","QwenLM/Qwen3-TTS;arXiv:2601.15621"],
["MOSS-TTS-Nano","0.1B(LM主干;tokenizer另计)","纯自回归 Global-Latent+Local(GPT2全局12层+局部1层)","48kHz*","12.5","16","200","无","ONNX单核M4可流式(README)","OpenMOSS/MOSS-TTS-Nano;arXiv:2603.18090"]]
sheet(ws,rows,[24,22,40,10,12,10,11,20,26,30])
ws.cell(7,1,"参数口径:各模型\"参数\"=主干LM/talker;音频侧(声码器/codec/tokenizer)另计、也跑端侧。MOSS完整版tokenizer~0.8B/32层,Nano版更小[待核对]。CosyVoice列2与3两版:v3最新,flow estimator由U-Net换DiT、编码器由Conformer换因果卷积,声码器全因果;CFM公式两版相同。").font=Font(name="Microsoft YaHei",size=9,italic=True)
ws.merge_cells("A7:J7"); ws.cell(7,1).alignment=WRAP; ws.row_dimensions[7].height=58

# Sheet2 算子大表(4列模型)
ws=wb.create_sheet("算子大表(推理)")
H=["模块","算子","CosyVoice2","CosyVoice3","Qwen3-TTS-12Hz","MOSS-Nano","NPU/量化提示(判断)"]
rows=[H]
llm=[("主干LLM/Transformer","Embedding查表(文本/码本)","√","√","√","√","查表走DDR;码本多gather多"),
("","MatMul/Linear(QKVO,FFN)","√","√","√","√","主算力;INT8友好"),
("","Add(残差)","√","√","√","√","逐元素,友好"),
("","RMSNorm","√","√","√","","含1/sqrt;NPU需支持或拆分"),
("","LayerNorm","","","","√","友好"),
("","SwiGLU/SiLU","√","√","√","","SiLU=x·σ(x);查表或近似"),
("","GELU(gelu_new)","","","","√","近似tanh;友好"),
("","RoPE","√","√","√","√","sin/cos+逐元素;预存角表"),
("","Softmax","√","√","√","√","含exp+归一;注意量化溢出"),
("","SDPA注意力","√","√","√","√","两次大MatMul;KV cache"),
("","GQA(repeat_kv)","√(14/2公开规格)","√(Qwen2系,待核)","√(16/2默认)","","省KV cache"),
("","KV Cache读写","√","√","√","√","concat/scatter;INT8省带宽"),
("","采样(top-k/p,重复惩罚)","√RAS","√RAS","√","√","sort+随机;通常放CPU"),
("","argmax/比较(EOS)","√","√","√","√","0.6B量化后结束符易失效(规划v2)")]
ac=[("声学/声码/codec","Conv1d","√","√","√","√","友好;因果需padding"),
("","CausalConv1d","√","√(声码器全因果)","√","√","流式必需;左padding缓存"),
("","ConvTranspose1d(转置卷积上采样)","√HiFT[8,5,3]","√因果HiFT","√×1920","√","棋盘效应;部分NPU需拆"),
("","repeat_interleave上采样","","√(25→50Hz)","","","纯复制,友好(替v2 Conformer)"),
("","相对位置Conformer编码器(6层)","√","","","","v3已去掉;rel_pos复杂"),
("","PreLookaheadLayer(因果卷积前瞻)","","√","","","轻,友好(v3替Conformer)"),
("","GroupNorm","√U-Net","","","","NPU支持不一;v3 DiT用LayerNorm"),
("","U-Net:ResnetBlock1D+Mish+自注意力块","√estimator","","","","Mish=x·tanh(softplus),NPU常无原生"),
("","DiT:AdaLayerNormZero调制(scale/shift/gate)","","√22层","","","含SiLU+Linear+逐元素;条件注入核心"),
("","DiT:自注意力+RoPE+GELU FF","","√22层","","","纯transformer;NPU擅长attention则友好"),
("","TimestepEmbedding(正弦+SiLU MLP)","√U-Net","√DiT","","","友好"),
("","滑动窗口注意力(窗=72)","","","√codec","","省算力;需mask支持"),
("","LayerNorm(因果Block/codec/tokenizer)","√","√DiT","√codec8层","√","友好"),
("","Snake激活 x+sin²(αx)/α","√HiFT","√因果HiFT","","","声码器专用,NPU基本无原生"),
("","SineGen/NSF正弦激励源","√HiFT","√因果HiFT","","","含cumsum+sin;串行难并行"),
("","F0预测(ConvRNN)","√HiFT","√CausalConvRNN","","","含RNN,时序串行,NPU不友好"),
("","LeakyReLU","√HiFT","√HiFT","可能","可能","友好"),
("","反量化/RVQ码本lookup","","","√16码本","√16码本","gather+累加;多码本多次查表"),
("","Euler ODE迭代(flow matching)","√10步×2","√10步×2","","","见flow sheet;迭代×CFG算力翻倍"),
("","Classifier-Free Guidance(两路前向)","√","√","","","estimator每步前向2次"),
("","iSTFT(逆STFT,n_fft16/hop4)","√HiFT","√因果HiFT","","","含IFFT;NPU多无原生FFT,落CPU/DSP"),
("","逐元素add/mul/scale","√","√","√","√","友好")]
rows+=llm+ac
sheet(ws,rows,[20,36,15,16,15,12,32])

# Sheet3 flow公式
ws=wb.create_sheet("flow公式(CosyVoice2与3)")
rows=[["项","公式/取值","说明"],
["方法","Conditional Flow Matching(OT-CFM)+CFG","CosyVoice2与3两版通用;另两个模型无flow/diffusion"],
["两版差异","仅estimator网络不同:v2=Matcha 1D U-Net, v3=DiT(22层)","求解器/步数/CFG完全相同"],
["概率路径","x_t=(1-(1-σ_min)·t)·x_0+t·x_1","σ_min=1e-6; x_0~N(0,I), x_1目标mel"],
["目标向量场","u_t(x)=x_1-(1-σ_min)·x_0","直线路径,与t无关"],
["推理步数","n_timesteps=10","Euler固定步(v2/v3都是10)"],
["时间表(cosine)","t=1-cos(t_raw·π/2), t_raw=k/10","t_scheduler='cosine'"],
["Euler更新","x_{k+1}=x_k+Δt_k·v_θ(x_k,t_k,μ,spk,cond)","μ=编码器条件,spk=说话人,cond=prompt mel"],
["CFG(α=0.7)","v=(1+α)·v_θ(…cond)-α·v_θ(…∅)","inference_cfg_rate=0.7"],
["每段mel estimator前向次数","10×2=20次","flow端侧算力/延迟主要来源"]]
sheet(ws,rows,[26,48,42])

# Sheet4 token消耗
ws=wb.create_sheet("token消耗")
rows=[["模型","采样率","主干AR步/秒(决定延迟)","每帧码本数","码本token/秒(决定codec解码量)","每token音频","出处"],
["CosyVoice2-0.5B","24kHz","25","1","25","40ms","cosyvoice2.yaml token_frame_rate=25"],
["CosyVoice3-0.5B","24kHz","25","1","25","40ms","cosyvoice3.yaml(同25Hz)"],
["Qwen3-TTS-12Hz-0.6B","24kHz","12.5(其余MTP单帧生成)","16(1语义+15声学)","200","80ms","arXiv:2601.15621 §2.2"],
["MOSS-TTS-Nano","48kHz*","12.5(主干)+局部层每帧16步","16","200","80ms","arXiv:2603.18090;config.py n_vq=16"]]
sheet(ws,rows,[22,10,28,16,28,14,30])
ws.cell(6,1,"注:'1秒音频多少token'分两问——主干AR步/秒(决定首包/延迟)与码本token/秒(决定codec解码量)。CosyVoice2/3每token后还跑flow(20次U-Net/DiT)+声码器,算力不在token数上。").font=Font(name="Microsoft YaHei",size=9,italic=True)
ws.merge_cells("A6:G6"); ws.cell(6,1).alignment=WRAP; ws.row_dimensions[6].height=42

wb.save("03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx")
print("saved")
