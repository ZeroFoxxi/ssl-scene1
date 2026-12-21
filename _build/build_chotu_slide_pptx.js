// Chotu-TTS 单页总结 PPT
// 运行：PPTX_SKILL=<pptx 技能目录> node _build/build_chotu_slide_pptx.js
const path = require("path");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const { FaWaveSquare, FaSyncAlt, FaHistory, FaDatabase } = require("react-icons/fa");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "03_TTS大模型", "选型调研", "Chotu-TTS总结.pptx");

const FONT = "Microsoft YaHei";
const LANG = "zh-CN";
// 颜色含义：蓝 = 声学模型；绿 = 声码器 / Chotu；灰 = 现网 / 卷积上采样；橙 = MOSS 线性头；紫 = 训练数据
const HEX = { ink: "1F2937", navy: "134074", pale: "EAF2F8", am: "2F6DB5", amL: "DCE8F6", voc: "1E9E73", vocL: "DDF3EA",
  gray: "8A919A", grayL: "F3F4F6", moss: "D9822B", data: "7B5EA7", muted: "6B7280", line: "D1D5DB" };
const THEME = { name: "Chotu-TTS 总结", headFontFace: FONT, bodyFontFace: FONT,
  colors: { dk1: HEX.ink, lt1: "FFFFFF", dk2: HEX.navy, lt2: HEX.pale, accent1: HEX.am, accent2: HEX.voc,
    accent3: HEX.moss, accent4: HEX.data, accent5: HEX.muted, accent6: HEX.gray, hlink: HEX.am, folHlink: HEX.navy } };

async function icon(Comp) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#FFFFFF", size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 × 7.5 英寸
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
  pres.title = "Chotu-TTS 总结";
  const C = pres.SchemeColor;

  pres.defineSlideMaster({
    title: "CONTENT", background: { color: "FFFFFF" },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.6, y: 0.28, w: 12.1, h: 0.35, fontSize: 13, color: C.accent5, fontFace: FONT, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.62, w: 12.1, h: 0.95, fontSize: 22, bold: true, color: C.text2, fontFace: FONT, valign: "top", align: "left", margin: 0 }, text: "" } },
    ],
  });

  const T = (o) => Object.assign({ fontFace: FONT, lang: LANG, isTextBox: true }, o);
  const s = pres.addSlide({ masterName: "CONTENT" });
  s.addText("TTS 大模型 demo · 小模型参照 · 2026-12-21", { placeholder: "kicker", lang: LANG });
  s.addText("Chotu-TTS：80 万参数、0.99 MB 做到 24 kHz 流式，和现网 TTS 同一量级；只有英文不能直接用，可借鉴声码器做法和训练数据来源",
    { placeholder: "title", lang: LANG });

  // ---------- 左：怎么做到的
  const LX = 0.6, LW = 7.3;
  s.addText("怎么做到的（事实）", T({ x: LX, y: 1.72, w: LW, h: 0.35, fontSize: 15, bold: true, color: C.text2, margin: 0 }));
  const flow = [
    ["音素", "英文 179 个", HEX.grayL, HEX.line, 1.1],
    ["声学模型", "45 万参数", HEX.amL, HEX.am, 1.45],
    ["声音参数", "每 12.5 ms 88 个", HEX.grayL, HEX.line, 1.5],
    ["声码器", "35 万参数 + 公式", HEX.vocL, HEX.voc, 1.5],
    ["波形", "24 kHz", HEX.grayL, HEX.line, 0.86],
  ];
  let fx = LX; const fy = 2.17, fh = 0.82, gap = 0.22;
  flow.forEach(([a, b, fill, edge, w], i) => {
    s.addText([{ text: a, options: { bold: true, fontSize: 13, breakLine: true } }, { text: b, options: { fontSize: 11, color: HEX.muted } }],
      T({ x: fx, y: fy, w, h: fh, shape: pres.ShapeType.roundRect, rectRadius: 0.08, align: "center", valign: "middle",
        fill: { color: fill }, line: { color: edge, width: 1 }, color: HEX.ink, margin: 2, objectName: "flow-" + i }));
    if (i < flow.length - 1)
      s.addShape(pres.ShapeType.line, { x: fx + w + 0.03, y: fy + fh / 2, w: gap - 0.06, h: 0, line: { color: HEX.muted, width: 1.5, endArrowType: "triangle" } });
    fx += w + gap;
  });

  const rows = [
    [FaWaveSquare, HEX.voc, "声码器不逐级上采样：", "网络只在每秒 80 帧上算参数，波形用谐波 + 噪声公式和 512 点逆 FFT 一步合成，24 kHz 处没有宽特征"],
    [FaSyncAlt, HEX.am, "一层网络用 4 次：", "编码器、解码器各只有 1 层，同一组权重连跑 4 遍；这部分参数 35.7 万，若 4 层各自独立约 142 万（估算）"],
    [FaHistory, HEX.am, "注意力只看最近 1.5 秒：", "更早的直接丢掉，流式缓存固定 0.21 MB（实测），句子再长也不增长"],
    [FaDatabase, HEX.data, "训练数据由大模型合成：", "音频和对齐全部来自 Kokoro-82M（8200 万参数）；效果上限就是这个老师模型"],
  ];
  const ry0 = 3.28, rh = 0.76;
  for (let i = 0; i < rows.length; i++) {
    const [Ic, col, head, body] = rows[i];
    const y = ry0 + i * rh;
    s.addShape(pres.ShapeType.ellipse, { x: LX, y: y + 0.08, w: 0.48, h: 0.48, fill: { color: col }, line: { color: col, width: 0 }, objectName: "icon-bg-" + i });
    s.addImage({ data: await icon(Ic), x: LX + 0.12, y: y + 0.2, w: 0.24, h: 0.24, altText: head.replace("：", ""), objectName: "icon-" + i });
    s.addText([{ text: head, options: { bold: true, color: HEX.ink } }, { text: body, options: { color: HEX.ink } }],
      T({ x: LX + 0.65, y, w: LW - 0.65, h: 0.66, fontSize: 13, valign: "middle", margin: 0, objectName: "row-" + i }));
  }

  // ---------- 右上：和现网比
  const RX = 8.25, RW = 4.48;
  s.addText("和现网 TTS 比", T({ x: RX, y: 1.72, w: RW, h: 0.35, fontSize: 15, bold: true, color: C.text2, margin: 0 }));
  const hd = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy }, fontFace: FONT, lang: LANG } });
  const cell = (t, i, o = {}) => ({ text: t, options: Object.assign({ fill: { color: i % 2 ? "FFFFFF" : HEX.pale }, color: HEX.ink, fontFace: FONT, lang: LANG }, o) });
  const tbl = [
    [hd(""), hd("现网 TTS"), hd("Chotu-TTS v0.3")],
    ...[["参数", "515K", "80.6 万"], ["板端内存", "1.8 MB", "≈1.3 MB（实测）"], ["采样率", "8 kHz", "24 kHz"], ["语言 / 音色", "中文，固定音色", "英文，8 个预设"]]
      .map((r, i) => [cell(r[0], i, { bold: true }), cell(r[1], i), cell(r[2], i, { bold: true, color: HEX.voc })]),
  ];
  s.addTable(tbl, { x: RX, y: 2.17, w: RW, colW: [1.12, 1.48, 1.88], rowH: 0.3, fontSize: 11, valign: "middle",
    border: { type: "solid", pt: 0.5, color: "FFFFFF" }, margin: [0.03, 0.06, 0.03, 0.08], autoPage: false, objectName: "compare-table" });

  // ---------- 右下：能借鉴到现网声码器（估算）
  s.addText("借鉴到现网 8 kHz 声码器（估算）", T({ x: RX, y: 3.9, w: RW, h: 0.35, fontSize: 15, bold: true, color: C.text2, margin: 0 }));
  s.addChart(pres.ChartType.bar, [{ name: "每秒最大张量（万个数）", labels: ["卷积逐级上采样", "Chotu 式", "MOSS 式线性头"], values: [12.8, 3.9, 1.28] }], {
    x: RX, y: 4.22, w: RW, h: 1.62, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: [HEX.gray, HEX.voc, HEX.moss], showLegend: false,
    showTitle: true, title: "每秒最大张量（万个数）", titleFontSize: 11, titleColor: HEX.muted, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0#", dataLabelFontSize: 11, dataLabelColor: HEX.ink, dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 11, catAxisLabelColor: HEX.ink, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
    valAxisHidden: true, valAxisMaxVal: 15, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    barGapWidthPct: 45, objectName: "vocoder-chart",
  });
  s.addText("8 kHz 示意配置；Chotu 式约 ÷3、MOSS 式约 ÷10。前提：现网声码器占大头【待确认】；需重训",
    T({ x: RX, y: 5.88, w: RW, h: 0.45, fontSize: 10, color: HEX.muted, margin: 0, valign: "top" }));

  // ---------- 底部：结论
  s.addText([
    { text: "结论（判断）：", options: { bold: true, color: HEX.navy } },
    { text: "不能直接用（只有英文、8 个预设音色，个人开发者发布，UTMOS 4.35 为作者自测）。建议先拿到现网 1.8 MB 的构成，再决定是否试训 8\u00A0kHz 帧率声码器；也可用 Qwen3-TTS / M5 合成中文数据照此训练小模型（老师模型输出能否商用【待确认】）。" },
  ], T({ x: 0.6, y: 6.5, w: 12.13, h: 0.62, fontSize: 12, color: HEX.ink, fill: { color: HEX.pale }, margin: [4, 8, 4, 8], valign: "middle", objectName: "conclusion" }));
  s.addText("实测：CPU 跑官方 INT8 ONNX；现网数据：《2027 语音合成技术规划》第 2 页；来源链接与推导见备注",
    T({ x: 0.6, y: 7.14, w: 12.13, h: 0.26, fontSize: 10, color: HEX.muted, margin: 0, valign: "middle" }));

  s.addNotes([
    "来源：",
    "Chotu-TTS v0.3 权重、ONNX、模型卡：https://huggingface.co/KingNish/Chotu-TTS-v0.3",
    "源码：https://github.com/KingNish24/chotu-tts（predictor.py、vocoder.py；data/README.md：训练集用 Kokoro-82M 生成合成音频与对齐）",
    "Kokoro-82M：https://huggingface.co/hexgrad/Kokoro-82M",
    "",
    "推导：",
    "参数 80.6 万 = 声学部分 45.4 万 + 声码器 35.2 万（权重逐张量求和），另有 9.3 万个固定 DSP 常数。",
    "运行时 ≈1.3 MB = 权重 0.99 + 流式状态 0.21 + 一包最大张量 0.09（ONNX Runtime 实测，INT8 计）。",
    "4 层独立约 142 万：编码器、解码器各 1 层 × 4 次循环，若改为 4 个独立层，按每层参数 × 4 估算。",
    "8 kHz 声码器示意：卷积逐级上采样每秒最大张量 12.8 万；MOSS 式线性头最大在帧率主干 128 × 100 = 1.28 万；Chotu 式每帧输出 3 × 129（256 点 FFT 的复增益与噪声幅度）× 100 帧 = 3.87 万。",
    "UTMOS 4.348、MCD 3.28 dB 来自模型卡，作者自测。",
  ].join("\n"));

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  // 图表文字：pptxgenjs 固定写 en-US 和 Arial，改成 zh-CN 和微软雅黑
  const fs = require("fs");
  const JSZip = require("jszip");
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    const xml = (await zip.file(name).async("string")).replace(/lang="en-US"/g, 'lang="zh-CN"').replace(/typeface="Arial"/g, 'typeface="' + FONT + '"');
    zip.file(name, xml);
  }
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("written", OUT);
})();
