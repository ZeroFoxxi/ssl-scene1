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

# Sheet 1 概览
ws=wb.active; ws.title="模型概览"
rows=[["模型","参数","架构类别","采样率","主干AR步/秒","每帧码本数","码本token/秒","有无flow/DiT","首包(报告自测)","源/出处"],
["CosyVoice2-0.5B","~0.5B(LM;flow+声码器另计)","LLM+flow matching+HiFi-GAN声码器","24kHz","25","1","25","有(flow,10步×2)","报告未给可比端侧首包","FunAudioLLM/CosyVoice @074ca6d；cosyvoice2.yaml"],
["Qwen3-TTS-12Hz-0.6B-Base","0.6B(talker;codec另计)","LLM backbone+MTP多码本+因果codec解码器","24kHz","12.5","16","200","无(codec一步出波形)","97ms / RTF0.288(并发1,内部vLLM)","QwenLM/Qwen3-TTS；arXiv:2601.15621"],
["MOSS-TTS-Nano","0.1B(LM主干;tokenizer另计)","纯自回归 Global-Latent+Local(GPT2全局12层+局部1层)","48kHz*(报告tokenizer24kHz/12.5fps)","12.5","16","200","无","ONNX单核M4可流式(README)","OpenMOSS/MOSS-TTS-Nano；arXiv:2603.18090"]]
# 参数口径：各模型"参数"=主干LM/talker;音频侧(声码器/codec/tokenizer)另计、也跑端侧。MOSS完整版tokenizer~0.8B/32层,Nano版更小[待核对]。
sheet(ws,rows,[22,10,34,14,12,10,11,20,26,34])

# Sheet 2 算子大表
ws=wb.create_sheet("算子大表(推理)")
rows=[["模块","算子","CosyVoice2","Qwen3-TTS-12Hz-0.6B","MOSS-Nano","NPU/量化提示(判断)"]]
mod1=[("主干LLM/Transformer","Embedding查表(文本/码本)","√","√","√","查表,走DDR;码本多时gather多"),
("","MatMul/Linear(QKVO,FFN)","√","√","√","主算力;INT8友好"),
("","Add(残差)","√","√","√","逐元素,友好"),
("","RMSNorm","√(Qwen2)","√(Qwen3)","","含1/sqrt;NPU需支持或拆分"),
("","LayerNorm","","","√(GPT2)","友好"),
("","SwiGLU/SiLU","√","√","","SiLU=x·σ(x);查表或近似"),
("","GELU(gelu_new)","","","√","近似tanh;友好"),
("","RoPE旋转位置编码","√","√","√","sin/cos+逐元素;预存角表"),
("","Softmax(注意力)","√","√","√","含exp+归一;注意量化溢出"),
("","SDPA注意力(QKᵀ,·V)","√","√","√","两次大MatMul;KV cache"),
("","GQA(repeat_kv)","√(14/2,公开规格)","√(16/2,源码默认)","","省KV cache;expand/reshape"),
("","KV Cache读写","√","√","√","concat/scatter;INT8省带宽"),
("","采样(top-k/p,multinomial,重复惩罚)","√(RAS)","√","√","sort+随机;通常放CPU"),
("","argmax/比较(EOS)","√","√","√","0.6B量化后结束符易失效(规划v2)")]
mod2=[("声学/声码/codec解码","Conv1d","√","√","√","友好;因果需padding"),
("","CausalConv1d","√","√","√","流式必需;左padding缓存"),
("","ConvTranspose1d(转置卷积上采样)","√(HiFT[8,5,3])","√(×1920)","√","棋盘效应;部分NPU需拆upsample+conv"),
("","GroupNorm","√(U-Net)","","","NPU支持不一;可折进conv"),
("","LayerNorm(因果Block/codec)","√","√(codec8层)","√","友好"),
("","相对位置多头注意力(Conformer)","√(6层)","","","rel_pos复杂;注意算子覆盖"),
("","滑动窗口注意力(窗=72)","","√(codec)","","省算力;需mask支持"),
("","BasicTransformerBlock(U-Net内自注意力+GELU)","√(estimator)","","","flow estimator内,迭代多次"),
("","Mish激活 x·tanh(softplus(x))","√(U-Net)","","","NPU常无原生;近似/查表"),
("","Snake激活 x+sin²(αx)/α","√(HiFT)","","","声码器专用,NPU基本无原生;展开或换激活"),
("","SineGen/NSF正弦激励源","√(HiFT)","","","含cumsum+sin;串行难并行"),
("","F0预测(ConvRNN)","√(HiFT)","","","含RNN,时序串行,NPU不友好"),
("","LeakyReLU","√(HiFT)","可能","可能","友好"),
("","反量化/RVQ码本lookup","","√(16码本)","√(16码本)","gather+累加;多码本多次查表"),
("","Euler ODE迭代(flow matching)","√(10步×2)","","","迭代×CFG,算力翻倍,延迟敏感"),
("","Classifier-Free Guidance(两路前向加权)","√","","","estimator每步前向2次"),
("","iSTFT(逆STFT,n_fft16/hop4)","√(HiFT出波形)","","","含IFFT;NPU多无原生FFT,常落CPU/DSP"),
("","逐元素add/mul/scale(调制,残差,CFG)","√","√","√","友好")]
rows+=mod1+mod2
sheet(ws,rows,[20,34,16,20,14,34])
for i in range(2,2+len(mod1)+len(mod2)):
    ws.cell(i,1).alignment=Alignment(wrap_text=True,vertical="center")

# Sheet 3 flow公式
ws=wb.create_sheet("flow公式(CosyVoice2)")
rows=[["项","公式 / 取值","说明"],
["方法","Conditional Flow Matching (OT-CFM) + CFG","只CosyVoice2有;另两个模型无flow/diffusion"],
["概率路径","x_t = (1-(1-σ_min)·t)·x_0 + t·x_1","σ_min=1e-6; x_0~N(0,I)噪声, x_1目标mel"],
["目标向量场","u_t(x) = x_1 - (1-σ_min)·x_0","直线路径,与t无关"],
["推理步数","n_timesteps = 10","Euler固定步"],
["时间表(cosine)","t = 1 - cos(t_raw·π/2), t_raw=k/10","t_scheduler='cosine'"],
["Euler更新","x_{k+1} = x_k + Δt_k·v_θ(x_k,t_k,μ,spk,cond)","μ=编码器条件,spk=说话人,cond=prompt mel"],
["CFG(α=0.7)","v=(1+α)·v_θ(…cond) - α·v_θ(…∅)","inference_cfg_rate=0.7"],
["每段mel的estimator前向次数","10 × 2 = 20 次","flow端侧算力/延迟主要来源"]]
sheet(ws,rows,[26,46,40])


# Sheet: token消耗
ws=wb.create_sheet("token消耗")
rows=[["模型","采样率","主干AR步/秒(决定延迟)","每帧码本数","码本token/秒(决定codec解码量)","每token对应音频","出处"],
["CosyVoice2-0.5B","24kHz","25","1(单码本)","25","40ms(1/25)","cosyvoice2.yaml token_frame_rate=25"],
["Qwen3-TTS-12Hz-0.6B","24kHz","12.5(主干只跑码本0,其余MTP单帧生成)","16(1语义+15声学)","200","80ms(1/12.5)","arXiv:2601.15621 §2.2"],
["MOSS-TTS-Nano","48kHz*","12.5(主干)+局部层每帧16步","16","200","80ms(1/12.5)","arXiv:2603.18090;config.py n_vq=16"]]
sheet(ws,rows,[22,10,30,14,28,16,30])
ws.cell(6,1,"注：'1秒音频多少token'分两问——主干AR步/秒(决定首包与延迟)与码本token/秒(决定codec解码量),两列都给。CosyVoice2每token后还跑flow(20次U-Net)+声码器,算力不在token数上。").font=Font(name="Microsoft YaHei",size=9,italic=True)
ws.merge_cells("A6:G6"); ws.cell(6,1).alignment=Alignment(wrap_text=True,vertical="center")
ws.row_dimensions[6].height=42

wb.save("03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx")
print("saved")
