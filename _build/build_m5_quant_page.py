"""生成 M5 量化效果对比单文件网页（音频为 64 kbps MP3 内嵌，断网也能双击播放）。

用法：python _build/build_m5_quant_page.py <试听 wav 目录> <结果 json>
试听目录含 float/ quant/ quant_full/ preset/ clone/ chip_final/ chip_a8/；结果 json 由 code/tts_llm/m5/quant/ 下的脚本汇总。
输出：03_TTS大模型/选型调研/M5量化对比/M5_float_vs_quant.html
"""
import base64
import html
import io
import json
import pathlib
import subprocess
import sys

import numpy as np
import soundfile as sf

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code/tts_llm/m5/quant"))
from sentences import SENTENCES  # noqa: E402

WAV, RES = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8"))
OUT = ROOT / "03_TTS大模型/选型调研/M5量化对比/M5_float_vs_quant.html"
OUT.parent.mkdir(parents=True, exist_ok=True)
TEXT = {n: ({None: "普通话", "yue": "粤语", "chuan": "四川话"}[a] if lang == "Chinese" else "英文", t) for n, a, lang, t in SENTENCES}
NUM = RES["num"]
FLOAT, B16, B8, W8, NAVY = "#8a97a6", "#d97a12", "#138a78", "#2f6db5", "#134074"


# ---------- 音频 ----------
def level(y):
    """有声段响度统一到 -20 dBFS，只改音量。"""
    fr = y[: len(y) // 480 * 480].reshape(-1, 480)
    e = np.sqrt((fr ** 2).mean(1) + 1e-12)
    act = e[e > e.max() * 0.01]
    return y * min(0.1 / np.sqrt((act ** 2).mean()), 0.95 / np.abs(y).max())


def clip(version, name, label, sub="", cls=""):
    y, sr = sf.read(str(WAV / version / f"{name}.wav"), dtype="float32")
    buf = io.BytesIO()
    sf.write(buf, level(y), sr, format="WAV", subtype="PCM_16")
    mp3 = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-c:a", "libmp3lame",
                          "-b:a", "64k", "-f", "mp3", "pipe:1"], input=buf.getvalue(), capture_output=True, check=True).stdout
    small = f"<small>{sub}</small>" if sub else ""
    return (f'<div class="clip {cls}"><div class="lab">{label}{small}</div><div class="player">'
            f'<button class="pp" aria-label="播放：{label}"></button><div class="track"><i></i></div><span>{len(y) / sr:.1f} 秒</span>'
            f'<audio preload="none" src="data:audio/mpeg;base64,{base64.b64encode(mp3).decode()}"></audio></div></div>')


def row(tag, text, clips, note=""):
    note = f'<p class="hint">{html.escape(note)}</p>' if note else ""
    return (f'<div class="row n{len(clips)}"><div class="say"><span class="tag">{tag}</span><p>{html.escape(text)}</p>{note}'
            f'<button class="all">依次播放</button></div>{"".join(clips)}</div>')


# ---------- 图 ----------
def esc_lines(x, y, lines, anchor="middle"):
    return "".join(f'<text x="{x}" y="{y + dy}" text-anchor="{anchor}" font-size="{s}" font-weight="{w}" fill="{c}">{t}</text>'
                   for t, dy, s, w, c in lines)


def box(x, y, w, h, name, size, kind, own=False):
    fill, stroke, tag = {"16": ("#fdf0e0", B16, "中间数据 16 位"), "8": ("#e2f3f0", B8, "中间数据 8 位"),
                         "t": ("#eef1f5", FLOAT, "只查表")}[kind]
    ink = {"16": "#8f4a00", "8": "#0b6255", "t": "#4d5a68"}[kind]
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"{" stroke-dasharray=" + chr(34) + "7 5" + chr(34) if own else ""}/>'
    return out + esc_lines(x + w / 2, y, [(name, 32, 18, 700, "#1d2733"), (size, 55, 13, 400, "#4d5a68"), (tag, 79, 14, 700, ink)])


def pill(x, y, w, h, text, sub):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{NAVY}"/>'
            + esc_lines(x + w / 2, y, [(text, h / 2 - 2 if sub else h / 2 + 5, 15, 700, "#fff"), (sub, h / 2 + 17, 12, 400, "#cfdcea")]))


def arrow(d, label="", lx=0, ly=0, anchor="middle"):
    t = f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="13" fill="#4d5a68">{label}</text>' if label else ""
    return f'<path d="{d}" fill="none" stroke="#5b6877" stroke-width="2" marker-end="url(#ar)"/>{t}'


DEFS = '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#5b6877"/></marker></defs>'
S = {n: f"{a:.0f} → {b:.0f} MB" for n, a, b in NUM["parts"]}
pipeline = f'''<svg viewBox="0 0 1080 356" role="img" aria-label="M5 的六块：参考录音经编码器和音频表提供音色，文字经文字表、主干、预测头、解码器变成语音">{DEFS}
{pill(8, 32, 116, 60, "参考录音", "几秒钟")}{box(168, 14, 150, 96, "编码器", S["编码器"], "16", True)}{box(376, 14, 150, 96, "音频表", S["音频表"], "t", True)}
{pill(8, 208, 116, 60, "要念的文字", "")}{box(168, 190, 150, 96, "文字表", S["文字表"], "t")}{box(376, 190, 150, 96, "主干", S["主干"], "16")}
{box(598, 190, 150, 96, "预测头", S["预测头"], "8")}{box(812, 190, 150, 96, "解码器", S["解码器"], "16")}{pill(990, 208, 84, 60, "语音", "24 kHz")}
{arrow("M124 62H164")}{arrow("M318 62H372")}{arrow("M451 110V186", "音色", 462, 154, "start")}
{arrow("M124 238H164")}{arrow("M318 238H372")}{arrow("M526 238H594")}{arrow("M748 238H808", "16 个码", 778, 228)}{arrow("M962 238H987")}
{arrow("M673 286V322H451V290", "算出一步，接着算下一步（每秒语音 12.5 步）", 562, 343)}
<text x="243" y="132" text-anchor="middle" font-size="13" fill="#4d5a68">虚线框：第三方没有，由我们补压</text></svg>'''


def ver(x, y, w, no, name, src, foot, col, dark=False):
    c1, c2, c3 = ("#fff", "#cfdcea", "#fff") if dark else ("#1d2733", "#4d5a68", "#1d2733")
    return (f'<rect x="{x}" y="{y}" width="{w}" height="104" rx="12" fill="{col if dark else "#fff"}" stroke="{col}" stroke-width="2"/>'
            + esc_lines(x + 18, y, [(f"{no} {name}", 32, 18, 700, c1), (src, 56, 13, 400, c2), (foot, 84, 15, 700, c3)], "start"))


lineage = f'''<svg viewBox="0 0 1080 290" role="img" aria-label="四个版本的关系：第三方量化版和模拟芯片版都从官方浮点版压缩而来，全部量化版是在第三方版上补齐">{DEFS}
{ver(8, 93, 220, "①", "浮点版", "官方原版，没改没压", "1400 MB", FLOAT)}
{ver(424, 14, 246, "②", "第三方量化版", "缺编码器和音频表，用浮点补", "628 MB", W8)}
{ver(826, 14, 246, "③", "全部量化版", "六块全部压缩", "460 MB", W8, True)}
{ver(424, 172, 648, "④", "模拟芯片版", "从官方浮点重新压；中间数据的刻度用 12 句真实语音事先定好，不再变", "最接近芯片的做法，用来判断能不能上板", B16)}
{arrow("M228 130H300V66H420", "只压权重", 360, 56)}{arrow("M670 66H822", "补压另外两块", 746, 56)}{arrow("M228 160H300V224H420", "权重和中间数据都压", 360, 246)}</svg>'''

ax = lambda v: 60 + (v + 261.36) / (261.36 + 82.49) * 960  # noqa: E731
z = ax(0)
outlier = f'''<svg viewBox="0 0 1080 330" role="img" aria-label="主干第一层的一处数据：99% 在正负 0.63 以内，极端值到负 261，8 位刻度下常见的数全挤在一格">
<line x1="60" y1="70" x2="1020" y2="70" stroke="#5b6877" stroke-width="2"/>
<circle cx="60" cy="70" r="8" fill="#b3261e"/><circle cx="1020" cy="70" r="8" fill="#b3261e"/><rect x="{z - 3:.0f}" y="46" width="6" height="48" rx="2" fill="{W8}"/>
{esc_lines(60, 0, [("极端值 −261", 40, 15, 700, "#b3261e")], "start")}{esc_lines(1020, 0, [("82", 40, 15, 700, "#b3261e")])}
{esc_lines(z, 0, [("99% 的数都在 ±0.63 以内", 32, 15, 700, "#1f5594")])}
<path d="M{z - 3:.0f} 98L60 170H1020L{z + 3:.0f} 98z" fill="#e6eef8"/>{esc_lines(540, 0, [("把中间这一小段放大", 156, 13, 400, "#4d5a68")])}
<rect x="60" y="178" width="960" height="44" rx="4" fill="#fbe9e7" stroke="#b3261e" stroke-width="2"/>{esc_lines(540, 0, [("8 位：全挤在 1 格里，分不出大小", 206, 16, 700, "#8c1d17")])}
<defs><pattern id="tk" width="4" height="44" patternUnits="userSpaceOnUse"><rect width="4" height="44" fill="#fdf0e0"/><rect width="1.4" height="44" fill="{B16}" opacity=".75"/></pattern></defs>
<rect x="60" y="250" width="960" height="44" rx="4" fill="url(#tk)" stroke="{B16}" stroke-width="2"/><rect x="400" y="258" width="280" height="28" rx="6" fill="#fff"/>
{esc_lines(540, 0, [("16 位：有约 240 格，分得清", 278, 16, 700, "#8f4a00")])}</svg>'''


def stack(name, use, total):
    seg = "".join(f'<i class="{"w" if q else "f"}" style="width:{v / 14:.2f}%" title="{n} {v} MB">{n if v > 105 else ""}</i>' for n, v, q in use)
    return f'<div class="sb"><b>{name}</b><div class="bar">{seg}<span>{total} MB</span></div></div>'


P = NUM["parts"]
sizes = (stack("① 浮点版", [(n, a, 0) for n, a, _ in P], 1400)
         + stack("② 第三方量化版", [(n, a if n in ("编码器", "音频表") else b, n not in ("编码器", "音频表")) for n, a, b in P], 628)
         + stack("③ 全部量化版", [(n, b, 1) for n, _, b in P], 460))
quality = "".join(f'<div class="panel"><h3>{t}</h3><p class="hint">{h}</p>' + "".join(
    f'<div class="hb"><span>{k}</span><div><i class="v{i}" style="width:{100 * v / top:.0f}%"></i></div><b>{lab}</b></div>'
    for i, (k, lab, v) in enumerate(zip("①②③", labs, vals))) + "</div>" for t, h, labs, vals, top in NUM["quality"])
chip = "".join(f'<div class="cb {c}"><span>{n}</span><div><i style="width:{2 * v}%"></i><b>{ok}</b></div><em>错字率 {e}</em><em>相似度 {s}</em></div>'
               for n, ok, e, s, v, c in NUM["chip"])
drag = "".join(f'<div class="cb d"><span>{n}</span><div><i style="width:{100 * k / m / 0.25:.0f}%"></i><b>约 {100 * k / m:.0f}%</b></div><em>{k} / {m} 次</em></div>'
               for n, k, m in NUM["drag"])
steps = "".join(f"<li><b>{a}</b><p>{b}</p></li>" for a, b in [
    ("串起来跑通", "② 缺的两块用官方浮点补上，照官方脚本连接。全程都是 ONNX，不用和 PyTorch 拼。"),
    ("补压编码器", "照 ② 的参数：权重 8 位，每 32 个数共用一个刻度，卷积用 16 位浮点存。"),
    ("模拟芯片", "12 句语音跑一遍浮点模型，记下每处数据的最大、最小值，把刻度定好，再压成 8 位或 16 位。"),
    ("逐块排查", "每次只把一块换成 8 位，找出是哪一块出问题，再查原因。"),
    ("同条件对比", "句子、参考录音、随机种子都相同，用语音识别数错字，再比音色和噪声。")])


def table(head, rows):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


links = "".join(f'<div><h3>{g}</h3>' + "".join(
    f'<a href="{u}" target="_blank" rel="noopener"><b>{n}</b><span>{t}</span><small>{u.split("://")[1].rstrip("/")}</small></a>' for n, t, u in rows)
    + "</div>" for g, rows in RES["links"])
chipclips = "".join(row(*TEXT[n], [clip("float", n, "浮点版"), clip("chip_final", n, "推荐配置", "预测头 8 位，其余 16 位", "good"),
                                   clip("chip_a8", n, "全部 8 位", "不能用", "bad")], RES["chipclips"]["notes"].get(n, "")) for n in RES["chipclips"]["rows"])
clones = "".join(row(who, "明天上午十点有一个部门会议，需要我提前十五分钟提醒你吗？",
                     [clip("clone", f"{k}_ref", "参考录音"), clip("clone", f"{k}_float", "① 浮点版"), clip("clone", f"{k}_full", "③ 全部量化版", "", "good")])
                 for k, who in RES["clone"]["rows"])
more = "".join(row(*TEXT[n], [clip("float", n, "① 浮点版", "官方原版"), clip("quant", n, "② 第三方量化版", "编码器用浮点补"),
                              clip("quant_full", n, "③ 全部量化版", "六块全部压缩", "good")], note) for n, note in RES["clips"].items())
dia = RES["dialect"]
preset = "".join(row("粤语", t, [clip("preset", a, "1 号声音"), clip("preset", b, "3 号声音")]) for t, a, b in dia["clips"])
CSS = (pathlib.Path(__file__).parent / "m5_quant_page.css").read_text(encoding="utf-8")
JS = (pathlib.Path(__file__).parent / "m5_quant_page.js").read_text(encoding="utf-8")

page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>M5-TTS 量化效果对比</title><style>{CSS}</style></head><body>
<header><div class="in"><p class="kick">M5-TTS 量化效果对比</p>
<h1><span>M5 压到三分之一，没有测出变差；</span><span>按芯片的做法模拟，中间数据要用 16 位</span></h1>
<div class="kpi"><div><span>模型大小（含克隆）</span><b>1400 → 460 <small>MB</small></b></div><div><span>普通话错字率</span><b>1.27 → 0.78<small>%</small></b></div>
<div><span>四川话错字率</span><b>9.6 → 10.3<small>%</small></b></div><div><span>克隆音色相似度</span><b>0.943 → 0.944</b></div></div>
<p class="foot">浮点版 → 全部量化版。各 100 句，差别都在随机波动范围内。</p></div></header>
<nav><div class="in"><a href="#s1">模型结构</a><a href="#s2">四个版本</a><a href="#s3">方法</a><a href="#s4">压缩结果</a><a href="#s5">模拟芯片</a><a href="#s6">试听</a><a href="#s7">粤语</a><a href="#s8">链接</a></div></nav>
<main>
<section id="s1"><h2>M5 由六块组成：预测头的中间数据可以用 8 位，其余要用 16 位</h2><figure><div class="scroll">{pipeline}</div>
<figcaption>大小是浮点版 → 全部量化版；8 位、16 位是模拟芯片版的推荐配置。权重是模型自带的数，中间数据是计算过程中产生的数；两张表只查不算，没有中间数据。</figcaption></figure></section>
<section id="s2"><h2>测了四个版本，第 ④ 个才是按芯片的做法压的</h2><figure><div class="scroll">{lineage}</div>
<figcaption>②③ 的中间数据在运行时临时定刻度，用的是 ONNX Runtime 专有算子，应该不能直接上板。④ 上板前还要用芯片工具链重新压【待确认】。</figcaption></figure></section>
<section id="s3"><h2>怎么做的</h2><ol class="steps">{steps}</ol><p class="hint">都是直接量化，没有重新训练。第 3 步只处理矩阵乘法和卷积，归一化、激活函数和采样仍是浮点，所以模拟结果偏乐观。</p></section>
<section id="s4"><h2>只压权重：小了三分之二，四项指标都没有测出变差</h2>
<div class="card"><h3>模型文件大小</h3><p class="hint">灰色是浮点，蓝色是已压缩（权重 8 位，卷积用 16 位浮点存）；鼠标停在色块上可看每块的大小。不克隆、只用固定音色时为 1142 → 370 MB。</p>{sizes}<p class="hint">在电脑上运行的峰值内存（实测，含整个 Python 进程，不是板上内存）：① 2.1 GB，② 1.7 GB，③ 1.6 GB。</p></div>
<div class="panels">{quality}</div>
<p class="hint">① 浮点版，② 第三方量化版，③ 全部量化版。粤语拖长在浮点版就有，和量化无关。</p>
<details><summary>每一块压缩后和浮点差多少</summary>{table(["模块", "文件大小", "量化方式", "和浮点版的差别（实测）"], RES["modules"])}</details></section>
<section id="s5"><h2>模拟芯片：全用 8 位念不出来，换成 16 位就和浮点差不多</h2>
<div class="card"><h3>50 句普通话里，完全念对的句数</h3>{chip}<p class="hint">权重都是 8 位，只有中间数据的位数不同。推荐配置在四川话 50 句（1099 字）上错 67 字，浮点版错 70 字，也没有测出变差。粤语没有在这一版上测。只试了最简单的定刻度方法，更复杂的校准（如 SmoothQuant）和量化感知训练没有试。</p></div>
<div class="card"><h3>为什么 8 位不行：少数极端值把刻度撑大了</h3><figure><div class="scroll">{outlier}</div>
<figcaption>主干第 1 层的一处真实数据。主干 136 处中间数据里有 8 处是这样，最大值是常见值的 42～415 倍。</figcaption></figure></div>
<details><summary>逐块排查的结果</summary>{table(RES["chipmod"]["head"], RES["chipmod"]["rows"])}<p class="hint">{RES["chipmod"]["lead"]}{RES["chipmod"]["note"]}</p></details></section>
<section id="s6"><h2>试听</h2><h3 class="sub">模拟芯片版</h3><div id="chipclips">{chipclips}</div>
<h3 class="sub">克隆三个人的声音</h3><div id="clone" class="blue">{clones}</div>
<details><summary>更多：普通话、粤语、四川话、英文（7 句）</summary><div id="clips" class="blue">{more}</div></details>
<p class="hint">每句只生成一次，没有挑选，已统一音量。生成带随机性，各版本语气和快慢不同属正常，请重点听错字、杂音和像不像。</p></section>
<section id="s7"><h2>粤语：克隆时念完后容易拖长，量化前就有</h2><div class="card"><h3>念完后拖长的比例</h3>{drag}
<p class="hint">克隆时，剪掉参考录音首尾的静音，拖长了就换随机种子重念一次，可降到约 2%（推算）；重念要等整句生成完才能判断，边生成边播放时不能直接用。</p></div>
<details><summary>试听：M5 自带的声音念粤语（官方 PyTorch 浮点版）</summary><div id="preset">{preset}</div><p class="hint">{dia["note"]}</p></details></section>
<section id="s8"><h2>用到的模型、测试句和工具</h2><div class="links">{links}</div>
<div class="ask"><h3>待确认</h3><ul><li>芯片工具链支持哪种量化格式，中间数据能不能用 16 位，能不能和 8 位混用</li><li>上板后的内存和速度</li><li>方言范围：M5 官方只支持粤语和四川话</li></ul></div>
<details><summary>测试细节和限制</summary><ul class="notes">{"".join(f"<li>{n}</li>" for n in RES["notes"])}</ul></details></section>
</main><script>{JS}</script></body></html>
'''
OUT.write_text(page, encoding="utf-8")
print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB")
