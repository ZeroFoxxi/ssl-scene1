// 把 _build/_out_tts_total.json 排成两页总表 PDF（第 1 页概览，第 2 页算子）（公式用 KaTeX 排版）。
// 依赖：katex（npm i katex）与 playwright。运行（先跑 build_tts_operator_xlsx.py）：
//   NODE_PATH=<katex 所在 node_modules> node _build/render_tts_total_pdf.js
// 输出：03_TTS大模型/算子分析/TTS大模型推理算子分析_总表.pdf（中间 HTML 用后删除）
const fs = require('fs');
const path = require('path');
const katex = require('katex');
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');

const D = JSON.parse(fs.readFileSync('_build/_out_tts_total.json', 'utf8'));
const OUT = '03_TTS大模型/算子分析/TTS大模型推理算子分析_总表';
const cssPath = path.join(path.dirname(require.resolve('katex')), 'katex.min.css');
const css = fs.readFileSync(cssPath, 'utf8').replace(/url\(fonts\//g, `url(file://${path.dirname(cssPath)}/fonts/`);

const tex = (s, display = false) => katex.renderToString(s, { throwOnError: true, displayMode: display, strict: false });
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

const KEY = `<table class="key">${D.key.map((k, i) => `<tr><td class="lab">要点 ${i + 1}</td><td>${esc(k)}</td></tr>`).join('')}</table>`;
// 第 1 页：要点 + 模型 / 流程 / token / 计算量 + flow 公式 + 待确认
let p1 = `<h1>${esc(D.title)}</h1>` + KEY;
p1 += `<div class="sec">一、模型、推理流程、token 消耗与计算量</div><table><tr class="sub"><th style="width:9%"></th><th style="width:31%">项目</th>${D.models.map(m => `<th>${esc(m)}</th>`).join('')}</tr>`;
for (const [a, b, vals] of D.info) p1 += `<tr><td class="cat">${esc(a)}</td><td>${esc(b)}</td>${vals.map(v => `<td class="c b">${esc(v)}</td>`).join('')}</tr>`;
p1 += `</table>`;
p1 += `<div class="sec">二、flow 计算公式（只有 CosyVoice3 有：其语音 token 只含内容，要靠 flow 生成 mel；另两个模型的 token 是完整 codec 编码，由帧内小模型逐码本生成）</div><table><tr class="sub"><th style="width:15%">项目</th><th style="width:52%">公式</th><th>取值 / 说明</th></tr>`;
for (const [a, l, d] of D.flow) p1 += `<tr><td>${esc(a)}</td><td class="m">${tex(l)}</td><td>${esc(d)}</td></tr>`;
p1 += `<tr><td class="b">结论</td><td colspan="2" class="b">flow 迭代本身只是常量乘加；算力在 estimator（DiT 22 层）的 20 次前向</td></tr></table>`;
p1 += `<div class="sec">待确认</div><table class="todo">${D.todo.map(([lab, t]) => `<tr><td class="lab">${esc(lab)}</td><td>${esc(t)}</td></tr>`).join('')}</table>`;
p1 += `<div class="foot">${esc(D.foot)}</div>`;
// 第 2 页：35 个基础算子 + 记号
let p2 = `<h1>${esc(D.title)}（续）</h1>`;
p2 += `<div class="sec">三、基础算子（${D.ops.length} 个；√ = 该模型用到；各自用在哪个模块见 Excel“算子大表(推理)”页）</div>`;
p2 += `<table><tr class="sub"><th style="width:8%">类别</th><th style="width:19%">算子</th><th>计算公式</th>${D.models.map((m, j) => `<th style="width:10%">${esc(m)}<br><span class="mute">用到 ${D.use[j]} 个</span></th>`).join('')}</tr>`;
for (const [cat, name, l, ...u] of D.ops) {
  p2 += `<tr${cat ? ' class="top"' : ''}><td class="cat">${esc(cat)}</td><td>${esc(name)}</td><td class="m">${tex(l)}</td>${u.map(x => x ? '<td class="yes">√</td>' : '<td></td>').join('')}</tr>`;
}
p2 += `</table>`;
p2 += `<div class="legend"><b>记号约定：</b>${D.notation.map(([l, m]) => `${tex(l)}&nbsp;${esc(m)}`).join('；&ensp;')}。</div>`;

const html = `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>${css}
@page { size: A4; margin: 9mm 9mm; }
body { font-family: "Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei", sans-serif; font-size: 8.6px; color: #1f1f1f; margin: 0; }
h1 { font-size: 15px; margin: 0 0 5px 0; }
.sec { background: #134074; color: #fff; font-weight: bold; font-size: 10px; padding: 3px 6px; margin-top: 6px; }
table { border-collapse: collapse; width: 100%; table-layout: fixed; }
td, th { border: 0.6px solid #BFC9D4; padding: 1.6px 4px; vertical-align: middle; text-align: left; }
tr.sub th { background: #EAF2F8; font-weight: bold; }
tr.sub th:nth-child(n+4) { text-align: center; }
td.c { text-align: center; } .b { font-weight: bold; } .cat { font-weight: bold; }
.mute { color: #6b6b6b; font-weight: normal; }
td.m { font-size: 9px; }
td.m .katex { font-size: 1.02em; }
td.yes { background: #D6E4F0; text-align: center; font-weight: bold; color: #134074; }
tr.top td { border-top: 1px solid #8a9bb0; }
.legend { margin-top: 5px; font-size: 8.2px; line-height: 1.55; }
.legend .katex { font-size: 1em; }
.foot { margin-top: 4px; font-size: 7.6px; color: #6b6b6b; }
table.key td, table.todo td { text-align: left; }
table.key td { background: #FFF4D6; font-weight: bold; }
table.key td.lab, table.todo td.lab { width: 9%; white-space: nowrap; }
table.todo td { background: #F2F2F2; }
</style></head><body>BODY</body></html>`;

async function render(page, body, out) {
  fs.writeFileSync(OUT + '.html', html.replace('BODY', body));
  await page.goto('file://' + path.resolve(OUT + '.html'));
  await page.evaluate(() => document.fonts.ready);
  // 缩放到一页 A4：按缩放后的版心宽度重新排版、量高度，迭代到收敛
  const pw = (210 - 18) / 25.4 * 96, avail = (297 - 18) / 25.4 * 96;
  let scale = 1;
  for (let i = 0; i < 8; i++) {
    await page.setViewportSize({ width: Math.round(pw / scale), height: 1000 });
    const px = await page.evaluate(() => document.body.scrollHeight);
    const next = Math.min(1.6, avail / px);
    if (Math.abs(next - scale) < 0.002) { scale = next; break; }
    scale = next;
  }
  scale *= 0.97;
  await page.pdf({ path: out, format: 'A4', printBackground: true, scale, margin: { top: '9mm', bottom: '9mm', left: '9mm', right: '9mm' } });
  return scale;
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const s1 = await render(page, p1, OUT + '_p1.pdf');
  const s2 = await render(page, p2, OUT + '_p2.pdf');
  await browser.close();
  fs.unlinkSync(OUT + '.html');
  execFileSync('pdfunite', [OUT + '_p1.pdf', OUT + '_p2.pdf', OUT + '.pdf']);
  fs.unlinkSync(OUT + '_p1.pdf'); fs.unlinkSync(OUT + '_p2.pdf');
  console.log('saved', OUT + '.pdf', 'scale', s1.toFixed(3), s2.toFixed(3));
})();
