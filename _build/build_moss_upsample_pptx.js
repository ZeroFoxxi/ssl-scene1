// MOSS-TTS-Nano 解码器上采样讲解 PPT（7 页）
// 运行：node _build/build_moss_upsample_pptx.js（先运行两张图的脚本，NO_TITLE=1 生成无标题版）
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const DIR = path.join(ROOT, "03_TTS大模型", "算子分析");
const OUT = path.join(DIR, "MOSS解码器上采样讲解.pptx");
const FIG1 = path.join(DIR, "图", "MOSS上采样对比_无标题.png");
const FIG2 = path.join(DIR, "图", "MOSS重排示意_无标题.png");

const FONT = "Microsoft YaHei";
const LANG = "zh-CN";
const HEX = { ink: "1F2937", navy: "134074", pale: "EAF2F8", moss: "2F6DB5", conv: "D9822B", red: "C0392B",
  muted: "6B7280", line: "D1D5DB", mossL: "DCE8F6", convL: "FDEBD0", grayL: "F3F4F6", greenL: "E8F1E4" };
const THEME = { name: "MOSS 上采样讲解", headFontFace: FONT, bodyFontFace: FONT,
  colors: { dk1: HEX.ink, lt1: "FFFFFF", dk2: HEX.navy, lt2: HEX.pale, accent1: HEX.moss, accent2: HEX.conv,
    accent3: HEX.red, accent4: "2E8B57", accent5: HEX.muted, accent6: HEX.greenL, hlink: HEX.moss, folHlink: HEX.navy } };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";          // 13.333 × 7.5 英寸
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "MOSS-TTS-Nano 解码器的上采样";
const C = pres.SchemeColor;
const W = 13.333;

pres.defineSlideMaster({
  title: "TITLE", background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.3, w: 11.7, h: 1.2, fontSize: 36, bold: true, color: C.background1, fontFace: FONT, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.6, w: 11.7, h: 0.8, fontSize: 18, color: C.background2, fontFace: FONT, align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: "FFFFFF" },
  margin: [0.4, 0.6, 0.5, 0.6],
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: 0.6, y: 0.3, w: 12.1, h: 0.4, fontSize: 14, color: C.accent5, fontFace: FONT, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.7, w: 12.1, h: 0.95, fontSize: 22, bold: true, color: C.text2, fontFace: FONT, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muted, fontFace: FONT },
});

const T = (o) => Object.assign({ fontFace: FONT, lang: LANG, isTextBox: true }, o);
function content(kicker, title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(kicker, { placeholder: "kicker", lang: LANG });
  s.addText(title, { placeholder: "title", lang: LANG });
  return s;
}
function source(s, text) {
  s.addText(text, T({ x: 0.6, y: 6.95, w: 11.5, h: 0.4, fontSize: 10, color: C.accent5, margin: 0, valign: "middle" }));
}
function box(s, x, y, w, h, text, fill, edge, opt = {}) {
  s.addText(text, T(Object.assign({ x, y, w, h, shape: pres.ShapeType.roundRect, rectRadius: 0.08, align: "center", valign: "middle",
    fill: { color: fill }, line: { color: edge, width: opt.lw || 1 }, fontSize: opt.fs || 13, color: opt.color || HEX.ink, bold: !!opt.bold, margin: 2 }, opt.extra || {})));
}
function arrowR(s, x, y, w) {
  s.addShape(pres.ShapeType.line, { x, y, w, h: 0, line: { color: HEX.muted, width: 1.5, endArrowType: "triangle" } });
}

// ---------- 1 封面
pres.addSection({ title: "封面" });
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: "封面" });
  s.addText("MOSS-TTS-Nano 解码器的上采样", { placeholder: "title", lang: LANG });
  s.addText("线性层 + 重排：为什么中间数据小，对 8 kHz 小模型有什么启发", { placeholder: "body", lang: LANG });
  s.addText("2026-12-16 · TTS 大模型 demo", T({ x: 0.8, y: 6.4, w: 8, h: 0.4, fontSize: 14, color: HEX.pale, margin: 0 }));
}

// ---------- 2 背景
pres.addSection({ title: "背景" });
{
  const s = content("背景 · TTS 分两段", "TTS 分两段：前一段决定“说什么、怎么说”，后一段变成波形；这次讲的方法用在后一段", "背景");
  const items = [["文本", HEX.grayL, HEX.line], ["第一段\n决定说什么、怎么说", HEX.greenL, "97BC62"], ["中间结果\n（低帧率）", HEX.grayL, HEX.line],
    ["第二段\n变成波形", HEX.convL, HEX.red], ["波形\n（采样率）", HEX.grayL, HEX.line]];
  const bw = 2.05, gap = 0.48, y = 1.95;
  items.forEach(([t, f, e], i) => {
    const x = 0.6 + i * (bw + gap);
    box(s, x, y, bw, 0.95, t, f, e, { fs: 14, bold: i === 3, color: i === 3 ? HEX.red : HEX.ink, lw: i === 3 ? 2 : 1 });
    if (i < 4) arrowR(s, x + bw + 0.06, y + 0.475, gap - 0.12);
  });
  s.addText("从帧率放大到采样率：上采样在这里，最大的中间数据一般也在这里", T({ x: 0.6 + 2 * (bw + gap), y: 2.95, w: 3 * bw + 2 * gap, h: 0.4, fontSize: 12, color: HEX.red, align: "center", margin: 0 }));

  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy }, fontFace: FONT, lang: LANG, fontSize: 13, align: "center", valign: "middle" } });
  const rows = [
    ["传统 TTS（我们之前的模型）", "声学模型", "Mel 频谱（帧级）", "声码器"],
    ["CosyVoice3", "LLM + flow", "Mel 频谱，50 帧/秒", "HiFT 声码器"],
    ["Qwen3-TTS-12Hz", "Talker 大模型", "码本 token，12.5 帧/秒", "Codec 解码器"],
    ["MOSS-TTS-Nano", "GPT 大模型", "码本 token，12.5 帧/秒", "Tokenizer 解码器（本次讲）"],
  ];
  const body = rows.map((r, i) => r.map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? "FFFFFF" : HEX.pale }, color: HEX.ink, fontFace: FONT, lang: LANG, fontSize: 13,
    bold: j === 0 || (i === 3 && j === 3), valign: "middle", align: j === 0 ? "left" : "center" } })));
  s.addTable([[hdr("系统"), hdr("第一段：决定说什么"), hdr("中间结果"), hdr("第二段：变成波形")], ...body],
    { x: 0.6, y: 3.6, w: 12.1, colW: [3.4, 2.8, 3.0, 2.9], rowH: 0.52, border: { type: "solid", pt: 0.75, color: HEX.line } });
  source(s, "大模型 TTS 没有“声学模型 / 声码器”的叫法，但分工相同。Qwen3、MOSS 的最大 feature map 都出在第二段（见内存估算）。");
}

// ---------- 3 图 1
pres.addSection({ title: "两种上采样" });
{
  const s = content("对比 · 两种上采样（1 秒音频）", "卷积声码器逐级放大到采样率，最大约 230 万个数；MOSS 到每秒 400 个位置就停，每级只有十几万", "两种上采样");
  const iw = 12.1, ih = iw * 714 / 1909;
  s.addImage({ path: FIG1, x: (W - iw) / 2, y: 1.95, w: iw, h: ih, altText: "卷积声码器与 MOSS 各级数据量对比" });
  source(s, "注：MOSS 每秒输出 96000 点（48 kHz × 2 声道），是 Qwen3（24 kHz 单声道，24000 点）的 4 倍，中间数据仍小得多。均为 1 秒音频、无缓存。");
}

// ---------- 4 结构
pres.addSection({ title: "细节" });
{
  const s = content("细节 · MOSS 解码器结构", "4 段 Transformer 夹 4 次重排：位置数从每秒 12.5 升到 400，最后每个位置输出 240 个采样点", "细节");
  const row1 = [["码本解码\n768 维 × 12.5/秒", "g"], ["重排 ×4", "r"], ["Transformer 1\n4 层 · 50/秒", "t"], ["重排 ×2", "r"], ["Transformer 2\n2 层 · 100/秒", "t"]];
  const row2 = [["重排 ×2", "r"], ["Transformer 3\n2 层 · 200/秒", "t"], ["重排 ×2", "r"], ["Transformer 4\n4 层 · 400/秒\n输出 240 维", "t"], ["重排 ×240", "r"], ["波形\n96000 点/秒", "g"]];
  const style = { g: [HEX.grayL, HEX.line, HEX.ink, false], r: ["FFFFFF", HEX.muted, HEX.muted, false], t: [HEX.mossL, HEX.moss, HEX.navy, true] };
  const lay = (row, y, x0) => {
    let x = x0; const out = [];
    row.forEach(([t, k], i) => {
      const w = k === "r" ? 1.05 : 1.75, h = k === "t" && t.split("\n").length > 2 ? 1.15 : 0.95;
      const [f, e, c, b] = style[k];
      box(s, x, y + (0.95 - h) / 2, w, h, t, f, e, { fs: k === "r" ? 12 : 13, color: c, bold: b });
      out.push([x, w]);
      if (i < row.length - 1) arrowR(s, x + w + 0.05, y + 0.475, 0.3);
      x += w + 0.4;
    });
    return out;
  };
  const r1 = lay(row1, 1.95, 0.6);
  const r2 = lay(row2, 3.45, 0.6);
  // 行间折返箭头
  const [lx, lw] = r1[r1.length - 1];
  s.addShape(pres.ShapeType.line, { x: lx + lw / 2, y: 2.9, w: 0, h: 0.3, line: { color: HEX.muted, width: 1.5 } });
  s.addShape(pres.ShapeType.line, { x: 0.6 + 0.525, y: 3.2, w: lx + lw / 2 - 1.125, h: 0, line: { color: HEX.muted, width: 1.5 } });
  s.addShape(pres.ShapeType.line, { x: 0.6 + 0.525, y: 3.2, w: 0, h: 0.25, line: { color: HEX.muted, width: 1.5, endArrowType: "triangle" } });

  const facts = [
    ["每段 Transformer", "输入线性层 → 256 维；4 头因果自注意力（RoPE，滑动窗口 10 / 8 / 6 / 4 秒）；FFN 1024（GELU）；输出线性层 → 768（最后一段 240）"],
    ["总放大倍数", "4 × 2 × 2 × 2 × 240 = 7680 = 每帧 3840 个采样 × 2 声道；最后一段每个位置对应 2.5 ms"],
    ["双声道", "左右声道交织成一路（L R L R…），每秒 96000 点，最后再拆成两路 48 kHz"],
    ["参数", "解码器约 1045 万（官方 README），四段约 340 / 190 / 190 / 330 万（按维度估算）"],
  ];
  facts.forEach(([k, v], i) => {
    const y = [4.75, 5.4, 5.85, 6.3][i], h = i === 0 ? 0.6 : 0.4;
    s.addText(k, T({ x: 0.6, y, w: 2.0, h, fontSize: 13, bold: true, color: HEX.navy, margin: 0, valign: "top" }));
    s.addText(v, T({ x: 2.6, y, w: 10.1, h, fontSize: 13, color: HEX.ink, margin: 0, valign: "top" }));
  });
  source(s, "来源：MOSS-Audio-Tokenizer-Nano 官方 config.json、modeling_moss_audio_tokenizer.py、README。");
}

// ---------- 5 图 2
{
  const s = content("细节 · “重排”是什么，算不算卷积", "MOSS 解码器里没有卷积层：线性层算出一段点，重排只换顺序\n两步合起来等价于“核长 = 步长”的转置卷积，各段不重叠", "细节");
  const ih = 4.35, iw = ih * 1803 / 1001;
  s.addImage({ path: FIG2, x: (W - iw) / 2, y: 1.7, w: iw, h: ih, altText: "线性层加重排的小例子与转置卷积对比" });
  s.addText([{ text: "等价关系：", options: { bold: true, color: HEX.navy } },
    { text: "y[t·s + k] = W_k · x_t（k = 0 … s−1），即核长 = 步长 = s 的转置卷积；核长 > s 时相邻输出重叠相加。MOSS 最后一级 s = 240。", options: { color: HEX.ink } }],
    T({ x: 0.6, y: 6.15, w: 12.1, h: 0.38, fontSize: 13, margin: 0, valign: "middle" }));
  s.addText([{ text: "源码（PatchedPretransform.decode）：", options: { bold: true, color: HEX.navy } },
    { text: "x.reshape(b, d, h, L).permute(0, 1, 3, 2).reshape(b, d, L * h)", options: { fontFace: "Consolas", color: HEX.ink } }],
    T({ x: 0.6, y: 6.55, w: 12.1, h: 0.38, fontSize: 12, margin: 0, valign: "middle" }));
  source(s, "注：前面的量化器里有 Conv1d，但核长均为 1，等同线性层；整个 tokenizer 没有核长 > 1 的卷积。");
}

// ---------- 6 代价
pres.addSection({ title: "代价与启发" });
{
  const s = content("代价", "省的是中间数据；代价是计算集中在最后一段、流式要存 KV 缓存、对前面网络要求高", "代价与启发");
  const cards = [
    ["≈ 4 GFLOPs", "每秒音频（线性层，估算）", "约 2/3 在最后一段（每秒 400 个位置）：省了内存，但计算没有省多少"],
    ["≈ 6 MB", "流式 KV 缓存（INT8）", "4 段窗口 10 / 8 / 6 / 4 秒；比最大 feature map（流式一包约 1.6 MB）还大。换成因果卷积时，每层只需存核长那点历史"],
    ["≈ 1045 万", "解码器参数", "每个位置一次出 240 点、段间不重叠，衔接靠前面看得到上下文的 Transformer，网络不能太小"],
  ];
  const cw = 3.85, gap = 0.275;
  cards.forEach(([big, lab, desc], i) => {
    const x = 0.6 + i * (cw + gap), y = 1.95;
    s.addShape(pres.ShapeType.roundRect, { x, y, w: cw, h: 3.9, rectRadius: 0.1, fill: { color: HEX.pale }, line: { color: HEX.pale } });
    s.addText(big, T({ x: x + 0.3, y: y + 0.35, w: cw - 0.6, h: 0.95, fontSize: 40, bold: true, color: HEX.moss, margin: 0 }));
    s.addText(lab, T({ x: x + 0.3, y: y + 1.35, w: cw - 0.6, h: 0.45, fontSize: 15, bold: true, color: HEX.navy, margin: 0 }));
    s.addText(desc, T({ x: x + 0.3, y: y + 1.95, w: cw - 0.6, h: 2.3, fontSize: 14, color: HEX.ink, margin: 0, valign: "top", lineSpacingMultiple: 1.15 }));
  });
  source(s, "计算量、KV 缓存为按官方 config 估算；参数来自官方 README。");
}

// ---------- 7 启发
{
  const s = content("对我们 8 kHz 模型（判断）", "一个想法：声码器最后一级也可以“每帧直接输出一段采样点再拼接”；能省多少取决于现有内存构成，音质需实验验证", "代价与启发");
  // 左：示意
  s.addText("思路", T({ x: 0.6, y: 1.9, w: 6.6, h: 0.45, fontSize: 16, bold: true, color: HEX.navy, margin: 0 }));
  box(s, 0.6, 2.45, 1.9, 0.85, "Mel\n每 10 ms 一帧", HEX.grayL, HEX.line, { fs: 13 });
  arrowR(s, 2.55, 2.875, 0.45);
  box(s, 3.05, 2.45, 2.0, 0.85, "线性层\n每帧输出 80 点", HEX.mossL, HEX.moss, { fs: 13, color: HEX.navy, bold: true });
  arrowR(s, 5.1, 2.875, 0.45);
  box(s, 5.6, 2.45, 1.6, 0.85, "重排\n8000 点/秒", "FFFFFF", HEX.muted, { fs: 13 });
  s.addText("8 kHz × 10 ms = 80 点。最后一级的长度从每秒 8000 降到 100，这一层的中间数据约降 80 倍。",
    T({ x: 0.6, y: 3.45, w: 6.6, h: 0.75, fontSize: 14, color: HEX.ink, margin: 0, valign: "top" }));
  s.addText("风险", T({ x: 0.6, y: 4.3, w: 6.6, h: 0.45, fontSize: 16, bold: true, color: HEX.red, margin: 0 }));
  s.addText([
    { text: "直接出波形要把相位也预测对，比出 Mel 难", options: { bullet: true, breakLine: true } },
    { text: "模型只有 50 多万参数，段间不重叠可能有不连续，音质要实验", options: { bullet: true, breakLine: true } },
    { text: "稳妥做法：先只把声码器最后一级上采样换成这种方式，对比音质和内存", options: { bullet: true } },
  ], T({ x: 0.6, y: 4.8, w: 6.6, h: 1.5, fontSize: 14, color: HEX.ink, margin: 0, valign: "top", paraSpaceAfter: 6 }));
  // 右：下一步
  const rx = 7.75, rw = 4.95;
  s.addShape(pres.ShapeType.roundRect, { x: rx, y: 1.9, w: rw, h: 4.9, rectRadius: 0.1, fill: { color: HEX.pale }, line: { color: HEX.pale } });
  s.addText("下一步（建议）", T({ x: rx + 0.3, y: 2.1, w: rw - 0.6, h: 0.45, fontSize: 16, bold: true, color: HEX.navy, margin: 0 }));
  const steps = [
    ["拆清现有内存", "权重、中间数据、声码器各占多少，决定这个方法最多能省多少"],
    ["小实验", "只把声码器最后一级上采样换成“线性层 + 重排”，对比内存和音质"],
    ["对照公开做法", "Vocos（iSTFT 输出）、WaveNeXt（线性层直接输出采样点）的结构和音质，再决定要不要整体换"],
  ];
  steps.forEach(([k, v], i) => {
    const y = 2.75 + i * 1.3;
    s.addText(String(i + 1), T({ x: rx + 0.3, y, w: 0.45, h: 0.45, shape: pres.ShapeType.ellipse, fill: { color: HEX.moss }, color: "FFFFFF", bold: true, fontSize: 14, align: "center", valign: "middle", margin: 0 }));
    s.addText(k, T({ x: rx + 0.9, y: y - 0.02, w: rw - 1.2, h: 0.45, fontSize: 15, bold: true, color: HEX.navy, margin: 0, valign: "middle" }));
    s.addText(v, T({ x: rx + 0.9, y: y + 0.45, w: rw - 1.2, h: 0.8, fontSize: 13, color: HEX.ink, margin: 0, valign: "top" }));
  });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("saved", OUT);
})();
