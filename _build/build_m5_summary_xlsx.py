"""M5-TTS 参数量 / 内存 / 效果 / 算子 汇总表。

用法：python build_m5_summary_xlsx.py <模型目录（含 float/、quant/、quant_full/）> <输出.xlsx>
参数量、文件大小、算子从 ONNX 文件里数；内存和效果是实测值（来源见表内说明）。
"""
import collections
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto as T
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

D, OUT = Path(sys.argv[1]), sys.argv[2]
MOD = [("主干", "backbone"), ("预测头", "depth_frame"), ("解码器", "codec_decoder_cached"), ("编码器", "codec_encoder")]
ops, par, dup = {}, {}, 0
for zh, f in MOD:
    m = onnx.load(D / "float" / f"{f}.onnx")
    ops[zh] = collections.Counter(n.op_type for n in m.graph.node if n.op_type not in ("Constant", "Identity"))
    par[zh] = sum(int(np.prod(t.dims)) for t in m.graph.initializer if t.data_type == T.FLOAT)
    if f == "depth_frame":
        dup = sum(int(np.prod(t.dims)) for t in m.graph.initializer if t.name in ("projected_audio", "audio_embeddings.weight"))
        par[zh] -= dup
for zh, f in (("文字表", "text_embeddings"), ("音频表", "audio_embeddings")):
    par[zh] = int(np.load(D / "float" / f"{f}.npy", mmap_mode="r").size)
LM = par["主干"] + par["预测头"] + par["文字表"] + par["音频表"]
TOTAL = LM + par["解码器"] + par["编码器"]
size = lambda v, f: round((D / v / f).stat().st_size / 1e6, 1)
kinds = sorted(set().union(*ops.values()))
print("LM %.2fM 总 %.2fM 不含编码器 %.2fM 重复存 %.2fM 算子 %d 种" % (LM / 1e6, TOTAL / 1e6, (TOTAL - par["编码器"]) / 1e6, dup / 1e6, len(kinds)))
print({k: round(v / 1e6, 2) for k, v in par.items()})
M = lambda n: f"{n / 1e6:.1f}M"

thin = Side(style="thin", color="C9D6E2")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
def font(**k): return Font(name="Microsoft YaHei", size=k.pop("size", 10), **k)
wb = Workbook()

def title(ws, r, text, size=12):
    ws.cell(r, 1, text).font = font(size=size, bold=True, color="134074")
    ws.row_dimensions[r].height = 26 if size > 12 else 22
    return r + 1

def width_units(s): return sum(2 if ord(c) > 255 else 1.1 for c in s)

def table(ws, r, rows, widths, bold_last=False):
    for i, row in enumerate(rows):
        lines = 1
        for c, v in enumerate(row, 1):
            x = ws.cell(r, c, v); x.border = box
            x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if c in (1, 2, len(row)) and not (len(row) > 2 and c == 2 and ws.title == "算子") else "center")
            if isinstance(v, float): x.number_format = "0.00" if v < 10 else "0.0"
            if i == 0:
                x.font = font(bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor="134074")
            else:
                x.font = font(bold=c == 1 or (bold_last and i == len(rows) - 1)); x.fill = PatternFill("solid", fgColor="EAF2F8" if i % 2 else "FFFFFF")
            lines = max(lines, sum(int(-(-width_units(p) // (widths[c - 1] - 1.5))) or 1 for p in str(v).split("\n")))
        ws.row_dimensions[r].height = 17 * lines + 5
        r += 1
    return r + 1

def note(ws, r, text):
    ws.cell(r, 1, text).font = font(size=9, color="5B6B7B")
    return r + 1

# ---------- 总表 ----------
ws = wb.active; ws.title = "总表"
W = [23, 46, 14, 15, 16, 48]
for i, w in enumerate(W): ws.column_dimensions["ABCDEF"[i]].width = w
r = title(ws, 1, "M5-TTS：参数量、内存、效果、算子", 15)
r = table(ws, r + 0, [
    ["项目", "结论"],
    ["参数量", f"{M(TOTAL)}（约 0.31B）；不带克隆 {M(TOTAL - par['编码器'])}"],
    ["权重大小", "1400 → 460 MB（全部压成 8 位）"],
    ["运行内存", "每包最大中间数据 0.71 MB；加上缓存约 2.4 MB"],
    ["效果", "8 位权重：没有测出明显变差；公司服务器已跑通"],
    ["算子", f"ONNX 共 {len(kinds)} 种；相对 Qwen3-TTS 没有新算子"],
], W)
r = title(ws, r, "1. 参数量和大小")
sz = lambda zh, f, v3: [size("float", f), v3]
rows = [["模块", "做什么", "参数量", "浮点（MB）", "8 位量化（MB）", "说明"],
    ["文字表", "把文字编号查成向量", M(par["文字表"]), size("float", "text_embeddings.npy"), 67.1, "只查表，不参与矩阵乘"],
    ["音频表", "把声音码查成向量", M(par["音频表"]), size("float", "audio_embeddings.npy"), 16.9, "克隆时查参考录音的声音码"],
    ["主干", "每 80 ms 走一步，定下这一帧", M(par["主干"]), size("float", "backbone.onnx"), size("quant", "backbone.onnx"), "8 层，512 维，8 头 / 2 KV 头，FFN 2048"],
    ["预测头", "补齐这一帧其余的声音码", M(par["预测头"]), size("float", "depth_frame.onnx"), size("quant", "depth_frame.onnx"), f"5 层，512 维；文件里另存了 2 份音频表（{M(dup)}），没有算进参数量"],
    ["解码器", "把声音码还原成 24 kHz 波形", M(par["解码器"]), size("float", "codec_decoder_cached.onnx"), size("quant", "codec_decoder_cached.onnx"), "与 Qwen3-TTS 12Hz 相同；卷积权重是 fp16，所以比 1 字节 / 参数大"],
    ["编码器（仅克隆）", "把参考录音变成声音码", M(par["编码器"]), size("float", "codec_encoder.onnx"), size("quant_full", "codec_encoder.onnx"), "只在登记新声音时跑一次"],
    ["合计", "", M(TOTAL), 1400, 460, "含分词表（17.5 / 5.5 MB）；如果每个参数正好 1 字节，是 311 MB，多出来的是 fp16 卷积、重复存的音频表和刻度"]]
r = table(ws, r, rows, W, True)
r = title(ws, r, "2. 内存（不含权重）")
r = table(ws, r, [["项目", "什么时候占用", "INT8（MB）", "FP16（MB）", "依据", "说明"],
    ["最大中间数据：解码器", "每 320 ms 一包", 0.71, 1.42, "ONNX 实测", "96 × 7734，最后一级卷积的输入；克隆的第 1 包是 2.11 MB"],
    ["最大中间数据：主干", "每句开头读入提示", 0.27, 0.54, "ONNX 实测", "137 × 2048，FFN；之后每步只算 1 个位置"],
    ["最大中间数据：预测头", "每 80 ms 一次", 0.02, 0.04, "ONNX 实测", "KV 缓存拼接"],
    ["主干 KV 缓存", "整句期间", 0.46, 0.92, "按形状计算", "10 秒回复 + 3 秒参考录音"],
    ["解码器缓存", "整句期间", 1.24, 2.48, "PyTorch 实测", "KV 1.11 + 卷积历史 0.13"],
    ["编码器：官方写法", "登记新声音时一次", 19.0, 38.0, "ONNX 实测", "38 × 2048 × 256，查码本时逐个相减；按 3 秒参考录音，越长越大"],
    ["编码器：改写后", "登记新声音时一次", 4.39, 8.78, "ONNX 实测 + 核对", "查码本改用矩阵乘算距离，3 段录音 2880 个声音码完全一致；剩下最大的是 64 × 72004 的卷积"]], W)
r = note(ws, r - 1, "“最大中间数据”是单个张量。每包约 2.4 MB = 0.71 + 主干缓存 0.46 + 解码器缓存 1.24；真实峰值还要加同时存在的其他张量，需在芯片工具链上测【待确认】。")
r = title(ws, r + 1, "3. 效果和速度")
r = table(ws, r, [["项目", "怎么测的", "浮点（官方）", "第三方量化", "全部 8 位权重", "说明"],
    ["正常念完的句数", "公司服务器，13 句", "13", "13", "13", "普通话 8、粤语 2、四川话 2、英文 1；39 个语音文件与云端完全相同"],
    ["生成 1 秒语音的计算时间", "公司服务器，CPU 4 线程", "1.67 秒", "1.46 秒", "1.54 秒", "13 句的中位数；大于 1 秒表示慢于实时。只用来比较三个版本，不代表板上速度"],
    ["普通话错字率", "云端，与服务器同一运行包，100 句", "1.3%", "0.9%", "1.0%", "共 2040 字，错 26 / 18 / 20 字；差距在误差范围内，不能说量化后更好"],
    ["四川话错字率", "云端，100 句", "9.6%", "10.5%", "10.3%", "没有测出明显差别；自动识别方言本身有误差，只看相对值"],
    ["克隆音色相似度", "云端，与服务器同一运行包，100 句", "0.943", "0.948", "0.946", "1 为完全一样"],
    ["粤语念完后拖长", "云端，80 遍", "15 遍", "15 遍", "10 遍", "克隆版本身的问题，没有测出与量化有关"],
    ["中间数据也用定点", "云端，普通话 50 句，电脑模拟", "1.3%", "—", "0.9%", "预测头 8 位、其余 16 位；如果全部 8 位，错字率 99.5%，不能用"]], W)
r = title(ws, r, "4. 待确认")
for t in ["芯片支持的量化格式：权重 int8 + 激活 int16，还是全 int8【待确认】",
          "芯片算子清单，用来和“算子”页逐项对照【待确认】",
          "板上的速度和真实内存峰值【待测】"]:
    ws.cell(r, 1, "· " + t).font = font(); ws.row_dimensions[r].height = 19; r += 1
r = note(ws, r + 1, "单位：文件大小按 1 MB = 1000 × 1000 字节；内存按 1024 × 1024 字节。模型：ASLP-lab/M5-TTS-50M-ONNX（浮点）、watertang/M5-TTS-50M-ONNX-iOS-Lite（第三方量化）。")

# ---------- 算子 ----------
wo = wb.create_sheet("算子"); WO = [22, 11, 11, 11, 11, 52]
for i, w in enumerate(WO): wo.column_dimensions["ABCDEF"[i]].width = w
CAT = [("计算量大的", {"MatMul": "所有线性层、注意力", "Conv": "编解码器的卷积（含空洞、分组、1 × 1）", "ConvTranspose": "解码器上采样 ×2、×2、×8、×5、×4、×3"}),
    ("归一化", {"LayerNormalization": "解码器 ConvNeXt、编码器", "ReduceMean": "RMSNorm", "ReduceSum": "查码本求距离、声音码向量求和"}),
    ("非线性", {"Softmax": "注意力、采样", "Sigmoid": "SiLU（SwiGLU）", "Sin": "SnakeBeta、旋转位置编码", "Cos": "旋转位置编码", "Exp": "SnakeBeta 的两个参数", "Erf": "GELU",
              "Elu": "编码器激活", "Pow": "平方", "Sqrt": "RMSNorm、查码本求距离", "Reciprocal": "SnakeBeta 的 1 / β"}),
    ("逐元素", {"Add": "", "Sub": "", "Mul": "", "Div": "", "Neg": "", "Clip": "限幅", "Ceil": "编码器算补零长度"}),
    ("选择和比较", {"ArgMax": "采样取编号", "ArgMin": "编码器查最近的码本", "TopK": "采样只留前 k 个", "Where": "", "Equal": "", "Less": "", "LessOrEqual": "", "GreaterOrEqual": "", "And": "", "Not": ""}),
    ("搬数据和改形状", {"Reshape": "", "Transpose": "", "Concat": "拼缓存", "Slice": "切缓存", "Split": "", "Gather": "查表", "Squeeze": "", "Unsqueeze": "", "Expand": "KV 头复制",
                "Pad": "编码器补零", "Cast": "", "Shape": "", "ConstantOfShape": "", "Range": ""})]
listed = [o for _, d in CAT for o in d]; assert sorted(listed) == kinds, set(listed) ^ set(kinds)
r = title(wo, 1, f"M5-TTS 用到的算子：共 {len(kinds)} 种（官方浮点 ONNX 里数出来的个数）", 13)
for cat, d in CAT:
    r = title(wo, r, f"{cat}（{len(d)} 种）", 11)
    r = table(wo, r, [["算子", "主干", "预测头", "解码器", "编码器", "用在哪"]] + [[o] + [ops[z].get(o) or "—" for z, _ in MOD] + [u] for o, u in d.items()], WO)
r = title(wo, r, "几个组合算子由哪些基础算子拼成", 11)
r = table(wo, r, [["组合算子", "主干", "预测头", "解码器", "编码器", "拆开是什么"],
    ["RMSNorm", "有", "有", "有", "—", "Pow → ReduceMean → Add → Sqrt → Div → Mul"],
    ["SwiGLU", "有", "有", "有", "—", "MatMul × 3 + Sigmoid + Mul"],
    ["旋转位置编码 RoPE", "有", "有", "有", "有", "Sin、Cos、Mul、Add、Neg、Slice、Concat"],
    ["SnakeBeta", "—", "—", "有", "—", "x + sin²(e^α · x) / e^β：Exp、Mul、Sin、Pow、Reciprocal、Add"],
    ["GELU", "—", "—", "有", "有", "Erf、Div、Add、Mul"]], WO)
for t in ["个数是模型文件里的节点数，不是每秒执行次数；没有列常量（Constant）和直通（Identity）。预测头把 15 步循环展开写，所以节点多。",
          "8 位量化版把大部分 MatMul 换成 MatMulNBits，这是 ONNX Runtime 专用算子，不能直接上芯片，要用芯片工具链从浮点模型重新量化。",
          "Sin、Cos、Exp、Softmax、TopK 等能否在芯片上直接跑，要对照芯片算子清单【待确认】。"]:
    r = note(wo, r, t)
for s in (ws, wo):
    s.sheet_view.showGridLines = False; s.page_setup.orientation = "landscape"; s.page_setup.paperSize = 9
    s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
