// 把《TTS大模型推理算子分析.md》渲染成完整 PDF（KaTeX 排公式、嵌入图片、A4 横向）。
// 运行：NODE_PATH=<含 katex、marked 的 node_modules>:<含 playwright 的 node_modules> node _build/render_tts_md_pdf.js
const fs = require('fs');
const path = require('path');
const katex = require('katex');
const { marked } = require('marked');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const DIR = path.join(ROOT, '03_TTS大模型', '算子分析');
const MD = path.join(DIR, 'TTS大模型推理算子分析.md');
const OUT = path.join(DIR, 'TTS大模型推理算子分析.pdf');

let src = fs.readFileSync(MD, 'utf8');

// 先把公式换成占位符，避免 markdown 解析改动反斜杠和下划线
const math = [];
src = src.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => {
  math.push(katex.renderToString(tex.trim(), { displayMode: true, throwOnError: true }));
  return `\n\nMATHPH${math.length - 1}END\n\n`;
});
src = src.replace(/\$([^$\n]+?)\$/g, (_, tex) => {
  math.push(katex.renderToString(tex, { displayMode: false, throwOnError: true }));
  return `MATHPH${math.length - 1}END`;
});

let body = marked.parse(src, { gfm: true });
body = body.replace(/MATHPH(\d+)END/g, (_, i) => math[+i]);
if (/\$|MATHPH/.test(body.replace(/<[^>]+>/g, ''))) {
  throw new Error('仍有未渲染的公式标记');
}
// 图片改为绝对路径
body = body.replace(/<img src="([^"]+)"/g, (_, p) =>
  `<img src="file://${path.join(DIR, decodeURI(p))}"`);

const katexCss = fs.readFileSync(require.resolve('katex/dist/katex.min.css'), 'utf8')
  .replace(/url\(fonts\//g, `url(file://${path.dirname(require.resolve('katex/dist/katex.min.css'))}/fonts/`);

const html = `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>${katexCss}
@page { size: A4 landscape; margin: 12mm 12mm 14mm 12mm; }
body { font-family: "Microsoft YaHei","Noto Sans CJK SC","WenQuanYi Zen Hei",sans-serif;
       font-size: 9.5pt; line-height: 1.5; color: #1a1a1a; }
h1 { font-size: 18pt; color: #134074; border-bottom: 2px solid #134074; padding-bottom: 4px; }
h2 { font-size: 14pt; color: #134074; margin-top: 18px; break-after: avoid; }
h3 { font-size: 11.5pt; color: #134074; margin-top: 14px; break-after: avoid; }
blockquote { margin: 6px 0; padding: 6px 12px; background: #F3F6FA; border-left: 4px solid #134074; color: #333; }
blockquote p { margin: 3px 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 8.3pt; }
th { background: #134074; color: #fff; font-weight: bold; padding: 3px 5px; text-align: left; }
td { padding: 3px 5px; border-bottom: 1px solid #d6dde6; vertical-align: top; }
tr:nth-child(even) td { background: #EAF2F8; }
tr { break-inside: avoid; }
img { display: block; max-width: 100%; max-height: 170mm; margin: 8px auto; break-inside: avoid; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 8.5pt; background: #f2f2f2; padding: 0 2px; }
hr { border: none; border-top: 1px solid #ccc; margin: 14px 0; }
.katex { font-size: 1.05em; }
.katex-display { margin: 6px 0; }
</style></head><body>${body}</body></html>`;

(async () => {
  const tmp = path.join(DIR, '_tmp_render.html');
  fs.writeFileSync(tmp, html);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + tmp, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({
    path: OUT, format: 'A4', landscape: true, printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#666;">' +
      'TTS 大模型推理算子分析 · 第 <span class="pageNumber"></span> / <span class="totalPages"></span> 页</div>',
    margin: { top: '12mm', bottom: '14mm', left: '12mm', right: '12mm' },
  });
  await browser.close();
  fs.unlinkSync(tmp);
  console.log('wrote', OUT, 'formulas', math.length);
})();
