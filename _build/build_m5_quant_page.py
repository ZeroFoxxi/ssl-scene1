"""生成 M5 浮点版 vs 量化版试听对比单文件网页（音频为 64 kbps MP3 内嵌，双击即可播放）。

用法：python _build/build_m5_quant_page.py <试听 wav 目录（含 float/ quant/ preset/ clone/）> <结果 json>
输出：03_TTS大模型/选型调研/M5量化对比/M5_float_vs_quant.html
结果 json 由 code/tts_llm/m5/quant/ 下的脚本汇总。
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
TAG = {None: "普通话", "yue": "粤语", "chuan": "四川话"}


def level(y):
    """有声段响度统一到 -20 dBFS，只改音量。"""
    fr = y[: len(y) // 480 * 480].reshape(-1, 480)
    e = np.sqrt((fr ** 2).mean(1) + 1e-12)
    act = e[e > e.max() * 0.01]
    return y * min(0.1 / np.sqrt((act ** 2).mean()), 0.95 / np.abs(y).max())


def clip(version, name, label):
    y, sr = sf.read(str(WAV / version / f"{name}.wav"), dtype="float32")
    buf = io.BytesIO()
    sf.write(buf, level(y), sr, format="WAV", subtype="PCM_16")
    mp3 = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-c:a", "libmp3lame",
                          "-b:a", "64k", "-f", "mp3", "pipe:1"], input=buf.getvalue(), capture_output=True, check=True).stdout
    return (f'<td data-label="{label}"><audio controls preload="none" src="data:audio/mpeg;base64,'
            f'{base64.b64encode(mp3).decode()}"></audio><span class="dur">{len(y) / sr:.1f} 秒</span></td>')


rows = []
for name, accent, lang, text in SENTENCES:
    if name not in RES["clips"]:
        continue
    tag = "英文" if lang == "English" else TAG[accent]
    note = RES["clips"][name]
    rows.append(f'<tr><td class="txt"><div class="tag">{tag}{" · " + html.escape(note) if note else ""}</div>'
                f'<div class="t">{html.escape(text)}</div><button onclick="playRow(this)">依次播放这一行</button></td>'
                + clip("float", name, "浮点版") + clip("quant", name, "量化版") + "</tr>")

dia = RES["dialect"]
drows = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in dia["rows"])
dclips = "".join(f'<tr><td class="txt"><div class="t">{html.escape(t)}</div><button onclick="playRow(this)">依次播放这一行</button></td>'
                 + clip("preset", a, "1 号声音") + clip("preset", b, "3 号声音") + "</tr>" for t, a, b in dia["clips"])
clones = "".join(f'<tr><td class="txt"><div class="t">{html.escape(who)}</div><button onclick="playRow(this)">依次播放这一行</button></td>'
                 + clip("clone", f"{k}_ref", "参考录音") + clip("clone", f"{k}_float", "浮点版") + clip("clone", f"{k}_full", "全部量化版") + "</tr>"
                 for k, who in RES["clone"]["rows"])


TEXT = {n: (TAG[a], t) for n, a, _, t in SENTENCES}
chipclips = "".join(f'<tr><td class="txt"><div class="tag">{TEXT[n][0]}</div><div class="t">{html.escape(TEXT[n][1])}</div>'
                    '<button onclick="playRow(this)">依次播放这一行</button></td>' + clip("float", n, "浮点版")
                    + clip("chip_final", n, "推荐配置") + clip("chip_a8", n, "全部 8 位") + "</tr>" for n in RES["chipclips"]["rows"])


def tbl(block, cls="cards"):
    head = "".join(f"<th>{h}</th>" for h in block["head"])
    body = "".join("<tr>" + "".join(f'<td data-label="{block["head"][i]}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in block["rows"])
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def sect(key, title):
    b = RES.get(key)
    if not b:
        return ""
    out = f'<h2 class="sec">{title}</h2>'
    if b.get("key"):
        out += f'<p class="key">{b["key"]}</p>'
    if b.get("lead"):
        out += f'<p>{b["lead"]}</p>'
    if b.get("head"):
        out += tbl(b)
    if b.get("note"):
        out += f'<p class="notes" style="padding-left:0">{b["note"]}</p>'
    return out


tiles = "".join(f'<div class="tile"><h2>{h}</h2><div class="big">{b}</div><div class="sub">{s}</div></div>' for h, b, s in RES["tiles"])
mods = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in RES["modules"])
page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>M5-TTS 量化效果对比</title>
<style>
:root {{ --navy:#134074; --pale:#EAF2F8; --ink:#1d2733; --muted:#566272; --line:#d6dee8; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif; color:var(--ink); background:#fff; line-height:1.6; }}
main {{ max-width:1000px; margin:0 auto; padding:28px 20px 40px; }}
h1 {{ font-size:22px; margin:0 0 6px; color:var(--navy); }}
h2.sec {{ font-size:17px; margin:26px 0 8px; color:var(--navy); }}
.key {{ font-weight:700; font-size:16px; margin:0 0 18px; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }}
.tile {{ background:var(--pale); border-radius:10px; padding:12px 14px; }}
.tile h2 {{ font-size:14px; margin:0 0 4px; color:var(--navy); }}
.tile .big {{ font-size:21px; font-weight:700; }}
.tile .sub {{ font-size:13px; color:var(--muted); }}
table {{ border-collapse:collapse; width:100%; font-size:14px; }}
th {{ background:var(--navy); color:#fff; padding:8px 10px; text-align:left; }}
th small {{ display:block; font-weight:400; opacity:.9; }}
td {{ padding:10px; vertical-align:top; border-bottom:1px solid var(--line); }}
tr:nth-child(even) td {{ background:var(--pale); }}
td.txt {{ width:38%; }}
.tag,.dur {{ font-size:12px; color:var(--muted); }}
.t {{ margin:2px 0 6px; }}
audio {{ width:100%; min-width:200px; height:36px; display:block; }}
button {{ font:inherit; font-size:13px; padding:3px 10px; border:1px solid var(--navy); color:var(--navy); background:#fff; border-radius:6px; cursor:pointer; }}
button:hover {{ background:var(--pale); }}
.notes {{ font-size:13px; color:var(--muted); padding-left:20px; }}
a {{ color:var(--navy); }}
td.no {{ color:#9b2226; font-weight:700; }}
td.ok {{ color:#1b5e20; font-weight:700; }}
@media (max-width:700px) {{
  .cards thead {{ display:none; }}
  .cards, .cards tbody, .cards tr, .cards td {{ display:block; width:100% !important; }}
  .cards tr {{ border:1px solid var(--line); border-radius:10px; margin-bottom:12px; overflow:hidden; }}
  .cards td {{ border-bottom:none; padding:8px 12px; }}
  .cards td[data-label]::before {{ content:attr(data-label); display:block; font-size:12px; font-weight:700; color:var(--navy); }}
}}
</style>
<script>
document.addEventListener("play", e => document.querySelectorAll("audio").forEach(b => {{ if (b !== e.target) b.pause(); }}), true);
function playRow(btn) {{
  document.querySelectorAll("audio").forEach(a => {{ a.pause(); a.onended = null; }});
  const row = btn.closest("tr");
  const list = [...row.querySelectorAll("audio")];
  let k = 0;
  const next = () => {{ if (k >= list.length) return; const a = list[k++]; a.currentTime = 0; a.onended = () => setTimeout(next, 400); a.play(); }};
  next();
}}
</script>
</head><body><main>
<h1>M5-TTS 量化效果对比（含上板可行性）</h1>
<p class="key">{RES["key"]}</p>
<div class="tiles">{tiles}</div>
{sect("versions","一、测了哪几个版本")}
{sect("method","二、怎么做的")}
{sect("links","三、用到的模型、测试集和工具（都可点开）")}
{sect("size","四、结果：大小和运行时内存")}
{sect("acc","五、结果：念得准不准")}
{sect("chip","六、结果：模拟芯片的做法")}
{sect("chipmod","七、哪些地方不能用 8 位")}
<h2 class="sec">八、试听：模拟芯片版</h2>
<p>{RES["chipclips"]["note"]}</p>
<table class="cards" id="chipclips"><thead><tr><th>句子</th><th>浮点版</th><th>推荐配置<small>中间数据 16 位，预测头 8 位</small></th><th>全部 8 位<small>不能用</small></th></tr></thead><tbody>{chipclips}</tbody></table>
<h2 class="sec">九、试听：克隆 3 个人的声音</h2>
<p>{RES["clone"]["note"]}</p>
<table class="cards" id="clone"><thead><tr><th>说话人</th><th>参考录音</th><th>浮点版<small>官方 FP32</small></th><th>全部量化版<small>含编码器</small></th></tr></thead><tbody>{clones}</tbody></table>
<h2 class="sec">十、试听：普通话、方言、英文（同一参考音、同一随机种子）</h2>
<table class="cards" id="clips"><thead><tr><th>句子</th><th>浮点版<small>官方 FP32</small></th><th>量化版<small>第三方 8 比特</small></th></tr></thead><tbody>
{"".join(rows)}
</tbody></table>
<h2 class="sec">十一、粤语：固定音色版稳定，克隆版容易拖长</h2>
<p class="key">{dia["key"]}</p>
<table class="cards"><thead><tr><th>念粤语的方式</th><th>念完后拖长的比例</th></tr></thead><tbody>{drows}</tbody></table>
<p class="notes" style="padding-left:0">{dia["note"]}</p>
<h2 class="sec">十二、试听：M5 自带的声音念粤语（官方 PyTorch 浮点版，未量化）</h2>
<table class="cards" id="preset"><thead><tr><th>句子</th><th>1 号声音<small>M5 自带</small></th><th>3 号声音<small>M5 自带</small></th></tr></thead><tbody>{dclips}</tbody></table>
<h2 class="sec">十三、只压权重时，每个模块和浮点差多少</h2>
<table class="cards"><thead><tr><th>模块</th><th>文件大小</th><th>量化方式</th><th>和浮点版的差别（实测）</th></tr></thead><tbody>{mods}</tbody></table>
<h2 class="sec">十四、说明与待确认</h2>
<ul class="notes">{"".join(f"<li>{n}</li>" for n in RES["notes"])}</ul>
</main></body></html>
'''
OUT.write_text(page, encoding="utf-8")
print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB")
