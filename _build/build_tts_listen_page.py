"""生成 TTS 小模型试听对比页：03_TTS大模型/选型调研/试听/index.html

音频：试听/audio/*.mp3（已统一 24 kHz 单声道、-20 LUFS、128 kbps）。
客观测评：试听/客观测评.json（ASR 错字、音色相似度、时长），由 code/tts_llm/listening_test/ 的脚本产生。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_TTS大模型" / "选型调研" / "试听"
EVAL = json.loads((OUT / "客观测评.json").read_text(encoding="utf-8"))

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

# key = 音频文件前缀；数字来源见《TTS小模型候选_0.5B以下》§2、§3
CLONE = [
    dict(key="qwen_clone", name="Qwen3-TTS-0.6B Base", tag="现用 · 对照", size="1.03 / 1.09B",
         flow="无", ops="基准", pub="Seed 中文 CER 0.92%"),
    dict(key="hojov2", name="Hojo-TTS-Light V2", tag="克隆首选", size="0.18 / 0.25B",
         flow="DiT 1 步", ops="0", pub="CER 1.13% · SIM 0.725"),
    dict(key="m5_clone", name="M5-TTS VoiceClone", tag="克隆第二", size="0.26 / 0.32B",
         flow="无", ops="0", pub="CER 1.37% · SIM 0.647"),
    dict(key="cute", name="CuteTTS-distill", tag="备选", size="0.28 / 0.39B",
         flow="DiT 4 步", ops="0", pub="CER 1.47% · SIM 0.756"),
    dict(key="zipvoice", name="ZipVoice-Distill", tag="备选", size="0.14B",
         flow="整句 4 步", ops="6", pub="CER 1.39% · SIM 0.748"),
]
PRESET = [
    dict(key="m5_custom", name="M5-TTS CustomVoice", tag="预设首选", size="0.26B",
         flow="无", ops="0", pub="Seed 中文 CER 1.26%", voice="说话人 1"),
    dict(key="libra", name="Libra-TTS", tag="预设第二", size="0.42B",
         flow="无", ops="0", pub="MiniMax 中文 CER 0.98%（同表 Qwen3-0.6B 1.15%）", voice="aliya"),
    dict(key="hojo40m", name="Hojo-TTS-Light-40M-V2", tag="备选", size="0.08B",
         flow="无", ops="待确认", pub="Seed 中文 CER 1.78%", voice="hojo_zh_f_01"),
]

for m in CLONE + PRESET:
    e = EVAL["errors"][m["key"]]
    m["err"], m["len"] = e["err"], e["len"]
    m["bad"] = {k: v["hyp"] for k, v in e["bad"].items()}
    m["sim"] = EVAL["sim"].get(m["key"])

DATA = dict(texts=TEXTS, kind=KIND, clone=CLONE, preset=PRESET)

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TTS 小模型试听</title>
<meta name="claude:search" content="中文语音合成小模型的试听对比页：同样 8 句中文、同一段参考音，比较 8 个 0.5B 以下的 TTS 模型和现用对照模型。点击每句下的按钮逐个播放，或一键依次播放同一句；页面同时列出模型大小、新算子、公开指标和自动识别出的错字。类似 TTS 评测的 A/B 试听表。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Source+Serif+4:wght@600&display=swap">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#10191e);--ink:light-dark(#121212,#e8edf0);--mute:light-dark(#555c63,#9fb0ba);--red:light-dark(#e3120b,#ff6b5e);--slate:light-dark(#2e6f8e,#7fb8d4);--panel:light-dark(#e3ecf0,#1b2830);--rule:light-dark(#c9d5db,#2c3c46)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif;overflow-x:clip}
.band{padding:clamp(24px,4vw,56px) max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
h1,h2{font-family:"Source Serif 4","Songti SC","Noto Serif CJK SC",serif;font-weight:600;line-height:1.1;margin:0 0 12px}
h1{font-size:clamp(32px,5vw,48px)}h2{font-size:clamp(24px,3vw,32px);margin-top:8px}
.tab{display:inline-block;background:var(--red);color:#fff;font-size:13px;padding:2px 10px;margin-bottom:14px}
.lead{font-size:18px;max-width:62em;margin:0 0 10px}
.mute{color:var(--mute);font-size:14px}
.ref{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;background:var(--panel);padding:16px;margin:20px 0 0}
.ref p{margin:0;flex:1 1 280px}
section{border-top:1px solid var(--rule)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:12px;margin:16px 0 24px}
.card{background:var(--panel);padding:12px 14px}
.card b{display:block;font-size:16px}
.card .t{font-size:13px;color:var(--slate);font-weight:600}
.card .t.base{color:var(--mute)}
.card dl{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin:8px 0 0;font-size:13px}
.card dt{color:var(--mute)}.card dd{margin:0}
.card dd.bad{color:var(--red);font-weight:600}
.sent{padding:14px 0;border-top:1px solid var(--rule)}
.sent .k{font-size:13px;color:var(--mute)}
.sent .k.hard{color:var(--red)}
.sent p{margin:2px 0 10px;font-size:17px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
button{font:inherit;font-size:14px;color:var(--ink);background:var(--bg);border:1.5px solid var(--slate);min-height:44px;padding:6px 12px;cursor:pointer;position:relative;overflow:hidden}
button:focus-visible{outline:3px solid var(--red);outline-offset:2px}
button .bar{position:absolute;left:0;bottom:0;height:3px;width:0;background:var(--slate)}
button.on{background:var(--slate);color:var(--bg)}
button.on .bar{background:var(--bg)}
button.err{border-color:var(--red)}
button.err::after{content:attr(data-e);margin-left:6px;font-size:12px;color:var(--red);font-weight:600}
button.on.err::after{color:var(--bg)}
button.all{border-style:dashed;color:var(--slate)}
.hyp{margin:10px 0 0;font-size:14px;color:var(--mute)}
.hyp div{margin:2px 0}
.hyp em{font-style:normal;color:var(--red);font-weight:600}
.find{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:12px 28px;padding:0;margin:12px 0 0;list-style:none}
.find li{border-top:3px solid var(--slate);padding-top:8px}
.find li.key{border-color:var(--red)}
.set{font-size:14px;color:var(--mute);columns:2 320px;gap:32px;padding-left:18px}
.set li{break-inside:avoid;margin-bottom:4px}
@media(prefers-reduced-motion:reduce){button .bar{transition:none}}
</style>
</head>
<body>
<header class="band"><div class="wrap">
<span class="tab">TTS 小模型选型 · 试听</span>
<h1>同样 8 句中文，8 个 0.5B 以下模型和现用 Qwen3-TTS 对照</h1>
<p class="lead"><b>日常句 8 个模型都读对；差距出在难句：第 6 句（“银行行长……”）Qwen3 对照、Hojo V2、ZipVoice、Libra 没有错字，M5 两个版本、CuteTTS、Hojo-40M 出现吞字或重复字。</b></p>
<p class="mute">输出统一为 24 kHz 单声道、同响度（-20 LUFS）。克隆类共用同一段公开参考音；预设类用各自自带的中文音色。每句只生成一次，未挑选。错字为自动识别结果，同音字不算错。</p>
<div class="ref">
<button id="ref" data-src="audio/ref.mp3">▶ 参考音（8.7 s）<span class="bar"></span></button>
<p><span class="mute">参考文本：</span>又顺着床沿摸到了台灯的开关，按了下去，屋子里仍然漆黑一片。<br><span class="mute">来源：Audio8_TTS 仓库公开样例 sample-18-reference.wav（Apache-2.0），原 44.1 kHz，非候选模型的输出。</span></p>
</div>
</div></header>

<section class="band" id="clone"><div class="wrap">
<h2>A. 能克隆：给一段参考音换音色</h2>
<p class="mute">大小写“合成 / 全部组件”：合成部分每句都跑；全部组件另含注册新音色时跑一次的参考音编码器、说话人编码器。“本次”两行为本页样例的自动测评。</p>
<div class="cards" id="cards-clone"></div>
<div id="sents-clone"></div>
</div></section>

<section class="band" id="preset"><div class="wrap">
<h2>B. 只有预设音色：不需要参考音</h2>
<p class="mute">预设音色与参考音不是同一个人，不比音色相似度；它们的音色由模型自带，不代表克隆能力。</p>
<div class="cards" id="cards-preset"></div>
<div id="sents-preset"></div>
</div></section>

<section class="band" id="find"><div class="wrap">
<h2>怎么读这些结果</h2>
<ul class="find">
<li class="key"><b>难句才拉开差距。</b>第 6 句同时有多音字和重复词，M5（两版）、CuteTTS、Hojo-40M 出现吞字或重复字，与 M5 论文自己报的“中文难句是短板”（Seed 难句 CER 17.48%）一致。日常对话句没有区别。</li>
<li class="key"><b>多音字读得对不对，要人耳听。</b>“行长 háng zhǎng”“长远 cháng”“重视 zhòng”这类读音，自动识别会按上下文写出正确汉字，判断不了，请听第 6 句。</li>
<li><b>克隆音色相似度都在 0.90–0.93，差距很小。</b>所用评分模型（WavLM-base-plus-sv）分数整体偏高，只能说明 5 个模型都克隆到了参考音；相互排序以论文 SIM（同一评测流程）和试听为准。</li>
<li><b>ZipVoice 的句子比其他模型平均长约 35%。</b>它按参考音的语速估整句时长，这段参考音偏慢（约 3 字 / 秒），所以生成的语速也慢；换参考音会变。</li>
<li><b>8 个模型原生输出都是 24 kHz 单声道。</b>按生成文件头核对，没有经过重采样；只有参考音从 44.1 kHz 降到 24 kHz。</li>
<li><b>试听只反映听感和读字。</b>上板速度、内存、量化后效果要另测；本页是 CPU fp32 推理，不代表板端。</li>
</ul>
</div></section>

<section class="band"><div class="wrap">
<h2>生成设置</h2>
<ul class="set">
<li>CPU（x86，4 线程）、fp32；各模型用官方推理代码与默认参数。</li>
<li>flow 步数：Hojo V2 1 步；CuteTTS-distill 4 步；ZipVoice-Distill 4 步（论文 4 NFE 版本）。</li>
<li>M5 官方推荐 GPU bf16 + flash-attn，这里用 CPU fp32 + SDPA，结果可能与官方略有差别。</li>
<li>测试句已写成汉字（数字写作“二十三”），各模型的文本正规化关闭。</li>
<li>克隆类都输入参考音和参考文本（Hojo V2、CuteTTS 只用参考音）。</li>
<li>随机种子：第 i 句用 i−1；每句只生成一次，没有挑选。</li>
<li>后处理：转单声道、24 kHz，响度归一到 -20 LUFS，峰值限 0.95；MP3 128 kbps。</li>
<li>错字：Paraformer-zh（FunASR）识别后逐字比对，同音字（如“订 / 定”“视 / 事”）不算错；8 句共 203 字。</li>
<li>音色相似度：WavLM-base-plus-sv 说话人向量与参考音的余弦，8 句平均。</li>
<li>Qwen3-TTS 对照用的是 0.6B Base（克隆版）；现用的是 Base 还是 CustomVoice【待确认】。</li>
</ul>
</div></section>

<script id="data" type="application/json">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const player = new Audio();
let cur = null, queue = [];

function card(m, clone) {
  const rows = [['大小', m.size], ['flow', m.flow], ['新算子', m.ops], ['公开指标', m.pub]];
  if (m.voice) rows.push(['音色', m.voice]);
  const bad = m.err > 0;
  rows.push(['本次错字', `${m.err} / ${m.len}`]);
  if (clone && m.sim != null) rows.push(['本次相似度', m.sim.toFixed(3)]);
  return `<div class="card"><span class="t${m.tag.includes('对照') ? ' base' : ''}">${esc(m.tag)}</span><b>${esc(m.name)}</b><dl>` +
    rows.map(([k, v]) => `<dt>${k}</dt><dd${k === '本次错字' && bad ? ' class="bad"' : ''}>${esc(v)}</dd>`).join('') + '</dl></div>';
}

function sents(models, id) {
  return D.texts.map((t, i) => {
    const n = i + 1, hard = D.kind[i] !== '日常';
    const chips = models.map(m => {
      const e = m.bad[n];
      return `<button data-src="audio/${m.key}_${n}.mp3" data-s="${id}-${n}"${e ? ` class="err" data-e="有错字"` : ''}>▶ ${esc(m.name.replace('-TTS', '').replace('Hojo-Light', 'Hojo'))}<span class="bar"></span></button>`;
    }).join('');
    const hyps = models.filter(m => m.bad[n]).map(m => `<div>${esc(m.name)} 识别为：<em>${esc(m.bad[n])}</em></div>`).join('');
    return `<div class="sent"><span class="k${hard ? ' hard' : ''}">第 ${n} 句 · ${D.kind[i]}</span><p>${esc(t)}</p>` +
      `<div class="chips">${chips}<button class="all" data-s="${id}-${n}" data-all="1">▶ 依次播放本句</button></div>` +
      (hyps ? `<div class="hyp">${hyps}</div>` : '') + '</div>';
  }).join('');
}

document.getElementById('cards-clone').innerHTML = D.clone.map(m => card(m, true)).join('');
document.getElementById('cards-preset').innerHTML = D.preset.map(m => card(m, false)).join('');
document.getElementById('sents-clone').innerHTML = sents(D.clone, 'c');
document.getElementById('sents-preset').innerHTML = sents(D.preset, 'p');

function stop() {
  if (cur) { cur.classList.remove('on'); cur.querySelector('.bar').style.width = '0'; }
  cur = null; player.pause();
}
function play(btn) {
  stop(); cur = btn; btn.classList.add('on');
  player.src = btn.dataset.src;
  player.play().catch(() => stop());
}
player.addEventListener('timeupdate', () => {
  if (cur && player.duration) cur.querySelector('.bar').style.width = (100 * player.currentTime / player.duration) + '%';
});
player.addEventListener('ended', () => { stop(); if (queue.length) play(queue.shift()); });

document.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b) return;
  if (b.dataset.all) {
    queue = [...document.querySelectorAll(`button[data-src][data-s="${b.dataset.s}"]`)];
    play(queue.shift()); return;
  }
  queue = [];
  if (b === cur) { stop(); return; }
  play(b);
});
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    (OUT / "index.html").write_text(HTML.replace("__DATA__", json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/")),
                                    encoding="utf-8")
    print("written", OUT / "index.html")
