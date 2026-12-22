"""生成 Chotu 试听单文件网页（音频为 64 kbps MP3，以 base64 内嵌，双击即可打开播放；整页约 0.7 MB）。

MP3 失真核对（2_ours_female，梅尔倒谱失真）：WAV vs MP3 64k 6.61、48k 12.1、80k 5.24 dB；Chotu vs Kokoro 同句 25.81，Chotu 官网 vs 我们 12.58。

输入：03_TTS大模型/选型调研/Chotu试听/ 下的 wav（Chotu 官网样例、官方 INT8 文件我们运行生成、Kokoro-82M 我们生成）
输出：03_TTS大模型/选型调研/Chotu试听/Chotu_TTS_listen.html
"""
import base64, html, io, pathlib, subprocess, numpy as np, soundfile as sf

ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "03_TTS大模型/选型调研/Chotu试听"
OUT = D / "Chotu_TTS_listen.html"

ROWS = [  # (句子, 音色, Kokoro, Chotu 官网, Chotu 我们)
    ("Good morning everyone, welcome back to the show. Today we have a really interesting story to share.",
     "女声 af_heart · 官网样例句", "kokoro_official_female.wav", "1_official_female.wav", "2_ours_female.wav"),
    ("Wait a second, did you really think a tiny neural network could sound this clear on a normal laptop?",
     "男声 am_michael · 官网样例句", "kokoro_official_male.wav", "3_official_male.wav", "4_ours_male.wav"),
    ("Please dim the living room lights, set the air conditioner to twenty-six degrees, play some relaxing music, and remind me to leave in ten minutes.",
     "女声 af_heart · 我们选的长指令", "kokoro_female_long.wav", None, "5_female_long.wav"),
    ("Hello, I'm your voice assistant. What can I do for you today?",
     "男声 am_michael · 我们选的问候", "kokoro_male_greeting.wav", None, "6_male_greeting.wav"),
]


MP3_KBPS = "64k"  # 控制整页 <1 MB：部分预览器只加载前约 1 MB（4.2 MB 的 WAV 版只显示出第一句）
TARGET_DB = -20.0  # 有声段 RMS 统一到 -20 dBFS（只改音量，不做其他处理）


def loudness_match(y):
    fr = y[: len(y) // 480 * 480].reshape(-1, 480)  # 20 ms 帧
    e = np.sqrt((fr ** 2).mean(1) + 1e-12)
    act = e[e > e.max() * 10 ** (-40 / 20)]  # 去掉比最响帧低 40 dB 的静音帧
    g = 10 ** (TARGET_DB / 20) / np.sqrt((act ** 2).mean())
    g = min(g, 0.95 / np.abs(y).max())  # 不削波
    return y * g


def clip(name, label):
    if not name:
        return f'<td class="na" data-label="{label}">官网样例只有作者选的句子，没有这句</td>'
    y, sr = sf.read(str(D / name), dtype="float32")
    dur = len(y) / sr
    buf = io.BytesIO(); sf.write(buf, loudness_match(y), sr, format="WAV", subtype="PCM_16")
    mp3 = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
                          "-c:a", "libmp3lame", "-b:a", MP3_KBPS, "-f", "mp3", "pipe:1"],
                         input=buf.getvalue(), capture_output=True, check=True).stdout
    b64 = base64.b64encode(mp3).decode()
    return f'<td data-label="{label}"><audio controls preload="none" src="data:audio/mpeg;base64,{b64}"></audio><span class="dur">{dur:.1f} 秒</span></td>'


rows = []
for i, (text, tag, k, off, ours) in enumerate(ROWS):
    rows.append(f'''<tr>
<td class="txt"><div class="tag">{html.escape(tag)}</div><div class="en">{html.escape(text)}</div>
<button onclick="playRow({i})">依次播放这一行</button></td>
{clip(k, 'Kokoro-82M（老师）')}{clip(off, 'Chotu 官网样例（作者生成）')}{clip(ours, 'Chotu 0.99 MB（官方 INT8 文件，我们运行生成）')}</tr>''')

page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chotu-TTS 试听</title>
<style>
:root {{ --navy:#134074; --pale:#EAF2F8; --ink:#1d2733; --muted:#5f6b7a; --line:#d6dee8; --con:#C2410C; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif; color:var(--ink); background:#fff; line-height:1.6; }}
main {{ max-width:1080px; margin:0 auto; padding:28px 20px 40px; }}
h1 {{ font-size:22px; margin:0 0 6px; color:var(--navy); }}
.key {{ font-weight:700; font-size:16px; margin:0 0 18px; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:12px; margin-bottom:20px; }}
.tile {{ background:var(--pale); border-radius:10px; padding:12px 14px; }}
.tile h2 {{ font-size:14px; margin:0 0 6px; color:var(--navy); }}
.tile .big {{ font-size:22px; font-weight:700; }}
.tile .sub {{ font-size:13px; color:var(--muted); }}
.why {{ border:1px solid var(--line); border-radius:10px; padding:12px 14px; margin-bottom:20px; font-size:14px; }}
.why b {{ color:var(--navy); }}
.scroll {{ overflow-x:auto; }}
table {{ border-collapse:collapse; width:100%; min-width:860px; font-size:14px; }}
th {{ background:var(--navy); color:#fff; font-weight:700; padding:8px 10px; text-align:left; }}
th small {{ display:block; font-weight:400; opacity:.85; }}
td {{ padding:10px; vertical-align:top; border-bottom:1px solid var(--line); }}
tr:nth-child(even) td {{ background:var(--pale); }}
td.txt {{ width:34%; }}
.tag {{ font-size:12px; color:var(--muted); }}
.en {{ margin:2px 0 6px; }}
audio {{ width:100%; min-width:200px; height:36px; display:block; }}
.dur {{ font-size:12px; color:var(--muted); }}
td.na {{ color:var(--muted); font-size:13px; }}
button {{ font:inherit; font-size:13px; padding:3px 10px; border:1px solid var(--navy); color:var(--navy); background:#fff; border-radius:6px; cursor:pointer; }}
button:hover {{ background:var(--pale); }}
@media (max-width:700px) {{
  table {{ min-width:0; }} thead {{ display:none; }}
  table, tbody, tr, td {{ display:block; width:100% !important; }}
  tr {{ border:1px solid var(--line); border-radius:10px; margin-bottom:12px; overflow:hidden; }}
  td {{ border-bottom:none; padding:8px 12px; }}
  td[data-label]::before {{ content:attr(data-label); display:block; font-size:12px; font-weight:700; color:var(--navy); margin-bottom:2px; }}
}}
.notes {{ font-size:13px; color:var(--muted); margin-top:18px; }}
.notes li {{ margin:2px 0; }}
</style>
<script>
// 放在页首：即使预览器只加载了前一部分，按钮也不会报错
document.addEventListener("play", e => document.querySelectorAll("audio").forEach(b => {{ if (b !== e.target) b.pause(); }}), true);
function playRow(i) {{
  const all = document.querySelectorAll("audio");
  all.forEach(a => {{ a.pause(); a.currentTime = 0; a.onended = null; }});
  const row = document.querySelectorAll("tbody tr")[i];
  if (!row) return;
  const list = [...row.querySelectorAll("audio")];
  let k = 0;
  const next = () => {{ if (k >= list.length) return; const a = list[k++]; a.onended = () => setTimeout(next, 400); a.play(); }};
  next();
}}
</script>
</head><body><main>
<h1>Chotu-TTS 试听：0.99 MB 的小模型 vs 它的老师模型 Kokoro-82M</h1>
<p class="key">同一音色、同一句话：Chotu 的参数只有 Kokoro 的约 1/100，第三方盲听偏好分 50.5 对 81.3；用官方 0.99 MB 的 INT8 文件生成的音频，与官网样例的时长、频谱基本一致（实测）。</p>

<div class="tiles">
<div class="tile"><h2>Chotu-TTS v0.3（学生）</h2><div class="big">80 万参数 · 0.99 MB</div>
<div class="sub">INT8 模型文件；运行时约 1.3 MB；单线程 99–141&nbsp;倍实时，首包约 9&nbsp;ms（实测）</div></div>
<div class="tile"><h2>Kokoro-82M（老师）</h2><div class="big">8180 万参数 · 327 MB</div>\n<div class="sub">FP32 权重文件；单线程 1.1–1.7&nbsp;倍实时（实测）；Chotu 的训练数据全部由它合成</div></div>
<div class="tile"><h2>盲听偏好分（第三方 tts-bench）</h2><div class="big">50.5 对 81.3</div>
<div class="sub">0–100，越高越受听众偏好；60 个模型中 Chotu 约第&nbsp;30，Kokoro 第&nbsp;3</div></div>
</div>

<div class="why"><b>为什么这么小：</b>只有约 80 万参数并按 8 比特存储；网络只在每秒 80 帧上算出声音参数，24 kHz 波形由公式直接合成，编码器、解码器各 1 层重复使用 4 次。<br>
<b>代价：</b>只支持英文、8 个预设音色、不能克隆，音质低于老师模型。</div>

<div class="scroll"><table>
<thead><tr><th>句子</th><th>Kokoro-82M<small>老师模型，我们生成</small></th><th>Chotu 官网样例<small>作者生成，未写用的哪个模型文件</small></th><th>Chotu 0.99 MB<small>官方 INT8 文件，我们运行生成</small></th></tr></thead>
<tbody>
{"".join(rows)}
</tbody></table></div>

<ul class="notes">
<li>格式：24 kHz、单声道。为公平对比，各条统一到相同响度（有声段 RMS −20 dBFS）；为控制文件大小，网页内为 64&nbsp;kbps MP3，压缩带来的频谱差别约为 Chotu 与 Kokoro 之间差别的 1/4（实测）。模型只支持英文。</li>
<li>官网提供 4 个模型文件：PyTorch 4.40&nbsp;MB、FP32 ONNX 3.69&nbsp;MB、只量化矩阵乘的 INT8 ONNX 1.25&nbsp;MB、全部量化的 INT8 ONNX 0.99&nbsp;MB。我们没有自己量化，直接用官方的 0.99&nbsp;MB 文件。</li>
<li>Chotu（我们运行生成）：官方推理代码默认流式设置，服务器 CPU 单线程；英文语音识别（Whisper small.en）转写每个词都对。</li>
<li>Kokoro：官方 kokoro 0.9.4 推理包、官方权重 v1.0，同名音色，同一台服务器 CPU 单线程；语音识别转写每个词都对。</li>
<li>Chotu 官网样例与我们生成的同一句：时长差不超过 0.05 秒，频谱差别（梅尔倒谱失真）与我们自己换设置（整句 / 流式、FP32 / INT8）相当（实测）。</li>
<li>盲听偏好分：第三方评测 tts-bench（2026-12-16），由盲听 A/B 投票训练的评分模型给出，按其 4 句英文测试句平均。</li>
<li>来源：huggingface.co/KingNish/Chotu-TTS-v0.3（Apache-2.0）；huggingface.co/hexgrad/Kokoro-82M（Apache-2.0）；github.com/5uck1ess/tts-bench。</li>
<li>在线试用（可自己输入英文）：<a href="https://huggingface.co/spaces/KingNish/Chotu-TTS" target="_blank">huggingface.co/spaces/KingNish/Chotu-TTS</a>，默认加载的就是上表的 0.99&nbsp;MB 文件，在浏览器本地运行。页面上还列出了 v0.5（1.30&nbsp;MB）和支持克隆的 v0.6，这两个版本的模型尚未公开，本页为 v0.3。</li>
</ul>
</main>
</body></html>
'''
OUT.write_text(page, encoding="utf-8")
print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB")
# 选型页内的副本：加返回链接
SEL = ROOT / "03_TTS大模型/选型调研/选型页/chotu_listen.html"
SEL.write_text(page.replace("<main>\n<h1>", '<main>\n<p style="margin:0 0 8px;font-size:14px"><a href="chotu.html">← Chotu 总结页</a> · <a href="index.html">选型页</a></p>\n<h1>', 1), encoding="utf-8")
print(SEL)
