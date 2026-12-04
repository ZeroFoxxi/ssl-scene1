// 会议中屏麦克风阵列：学术界主流方法与我们的选择（mentor 12-03：主流方法是哪些、怎么摆放、我们该怎么做；PPT 少字多图）。
// 数字来源：01_场景一_摄像头声源定位/竞品调研/学术界_麦克风阵列与波束主流方法.md（第 6 节统计、第 7 节全文精读）
//   与 01_场景一_摄像头声源定位/方案选型/会议中屏麦克风阵列与波束.pptx（我们的房间仿真）。
// 颜色含义：经典方法 深蓝 134074；含神经网络 青绿 2A9D8F；我们 / 推荐 橙 E07B39；风险 红 C0392B；文献中性 灰。
// 运行：NODE_PATH=<含 pptxgenjs jszip react react-dom react-icons sharp 的 node_modules> node _build/build_academic_deck.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const Md = require("react-icons/md");

const OUT = path.join(__dirname, "..", "01_场景一_摄像头声源定位", "竞品调研", "会议中屏麦克风阵列_学术界主流方法.pptx");
const F = "Microsoft YaHei";
const K = {
  dark: "0B2545", ink: "1B2A3A", mute: "6B7785", faint: "A3ADB8", hair: "DDE2E8", bg: "FFFFFF", soft: "F4F6F9",
  classic: "134074", classicLt: "8DA9C4", neural: "2A9D8F", ours: "E07B39", oursLt: "FDF0E6", oursMid: "F3C5A2", risk: "C0392B", pale: "EAF2F8",
};
const W = 13.333, X0 = 0.7, CW = W - 2 * X0;

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";
p.title = "会议室中屏麦克风阵列：学术界主流方法";

// ───────── 基础工具
const T = (s, text, o) => s.addText(text, Object.assign({ fontFace: F, lang: "zh-CN", fontSize: 12, color: K.ink, margin: 0, valign: "top", isTextBox: true }, o));
const R = (s, x, y, w, h, fill, o) => s.addShape(p.shapes.RECTANGLE, Object.assign({ x, y, w, h, fill: { color: fill }, line: { type: "none" } }, o || {}));
const RR = (s, x, y, w, h, fill, o) => s.addShape(p.shapes.ROUNDED_RECTANGLE, Object.assign({ x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { type: "none" } }, o || {}));
const L = (s, x1, y1, x2, y2, color, wd) => s.addShape(p.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width: wd || 0.75 } });
const dot = (s, cx, cy, d, color) => s.addShape(p.shapes.OVAL, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color }, line: { type: "none" } });
const ring = (s, cx, cy, r, color) => s.addShape(p.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { type: "none" }, line: { color, width: 1, dashType: "dash" } });
// 富文本：[[文字, {b, c}], ...]
const RT = (s, arr, o) => s.addText(arr.map(([t, q]) => ({ text: t, options: Object.assign({ fontFace: F, lang: "zh-CN" }, q && q.b ? { bold: true } : {}, q && q.c ? { color: q.c } : {}) })),
  Object.assign({ fontFace: F, lang: "zh-CN", fontSize: 12, color: K.ink, margin: 0, valign: "top", isTextBox: true }, o));

// 圆阵符号：n 个麦克风均布在半径 r 的圆上
function glyph(s, cx, cy, r, n, color, o) {
  o = o || {};
  ring(s, cx, cy, r, o.ringColor || K.faint);
  const d = o.d || 0.1;
  for (let i = 0; i < n; i++) {
    const a = Math.PI / 2 + (2 * Math.PI * i) / n;
    dot(s, cx + r * Math.cos(a), cy - r * Math.sin(a), d, color);
  }
  if (o.center) dot(s, cx, cy, d, color);
}

// 波束瓣：从 (ox, oy) 指向 phi 度（90° = 朝房间），半宽 half 度，长 len 英寸
function lobe(s, ox, oy, len, phi, half, color, transp) {
  const pts = [];
  const N = 36;
  for (let k = 0; k <= N; k++) {
    const d = -half + (2 * half * k) / N;
    const r = len * Math.pow(Math.cos((Math.PI / 2) * (d / half)), 1.6);
    const th = ((phi + d) * Math.PI) / 180;
    pts.push([ox + r * Math.cos(th), oy - r * Math.sin(th)]);
  }
  pts.push([ox, oy]);
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
  const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x || 0.01, h = Math.max(...ys) - y || 0.01;
  s.addShape(p.shapes.CUSTOM_GEOMETRY, {
    x, y, w, h,
    points: pts.map(([px, py]) => ({ x: px - x, y: py - y })).concat([{ close: true }]),
    fill: { color, transparency: transp || 0 }, line: { type: "none" },
  });
}

// 图标（react-icons → PNG）
const iconCache = {};
async function icon(name, color) {
  const key = name + color;
  if (!iconCache[key]) {
    const svg = RDS.renderToStaticMarkup(React.createElement(Md[name], { color: "#" + color, size: 256 }));
    iconCache[key] = "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
  }
  return iconCache[key];
}
async function ic(s, name, color, x, y, d) { s.addImage({ data: await icon(name, color), x, y, w: d, h: d }); }
async function icCircle(s, name, bg, cx, cy, d) { dot(s, cx, cy, d, bg); await ic(s, name, "FFFFFF", cx - d * 0.3, cy - d * 0.3, d * 0.6); }

// 表格（按 mentor 调研 PPT：表头 #134074 白字加粗，正文 #EAF2F8 与白色交替，颜色逐格写死）
function table(s, rows, x, y, colW, rowH, fs, center) {
  const B = { type: "solid", pt: 0.75, color: "FFFFFF" };
  const data = rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
    fontFace: F, lang: "zh-CN", fontSize: fs, valign: "middle", margin: [0.03, 0.08, 0.03, 0.08], border: [B, B, B, B],
    align: center && j > 0 ? "center" : "left",
    color: i === 0 ? "FFFFFF" : K.ink, bold: i === 0, fill: { color: i === 0 ? "134074" : (i % 2 ? "EAF2F8" : "FFFFFF") },
  } })));
  s.addTable(data, { x, y, colW, rowH, autoPage: false });
}

// ───────── 正文页版式：小标签 + 一句结论（加粗大字）+ 页脚来源
let pageNo = 0;
function body(kicker, headline, source) {
  const s = p.addSlide();
  pageNo += 1;
  s.background = { color: K.bg };
  R(s, X0, 0.5, 0.3, 0.05, K.ours);
  T(s, kicker, { x: X0 + 0.42, y: 0.38, w: 8, h: 0.28, fontSize: 11, bold: true, color: K.ours, charSpacing: 1, valign: "middle" });
  T(s, headline, { x: X0, y: 0.78, w: CW, h: 0.95, fontSize: 23, bold: true, color: K.dark });
  L(s, X0, 6.9, W - X0, 6.9, K.hair);
  if (source) T(s, source, { x: X0, y: 6.97, w: CW - 0.7, h: 0.45, fontSize: 8.5, color: K.mute });
  T(s, String(pageNo), { x: W - X0 - 0.5, y: 6.97, w: 0.5, h: 0.25, fontSize: 9, color: K.mute, align: "right" });
  return s;
}

(async () => {
// ═════════ 1 封面
{
  const s = p.addSlide();
  pageNo += 1;
  s.background = { color: K.dark };
  const ox = 9.75, oy = 6.15;
  [[30, 80, 3.0], [60, 72, 3.5], [120, 72, 3.5], [150, 80, 3.0]].forEach(([phi, tr, ln]) => lobe(s, ox, oy, ln, phi, 17, K.classicLt, tr));
  lobe(s, ox, oy, 4.7, 90, 17, K.ours, 10);
  L(s, 6.6, 6.55, 12.9, 6.55, "3E5C7E", 2);
  glyph(s, ox, oy, 0.22, 6, "FFFFFF", { ringColor: "5E7A99", d: 0.09 });
  T(s, "前墙 / 屏幕", { x: 11.4, y: 6.62, w: 1.5, h: 0.25, fontSize: 9, color: K.classicLt, align: "right" });

  R(s, 0.8, 1.75, 0.45, 0.06, K.ours);
  T(s, "场景一 · 声源定位与波束成形", { x: 0.8, y: 1.98, w: 7, h: 0.35, fontSize: 13, color: "CADCFC" });
  T(s, "会议室中屏麦克风阵列", { x: 0.8, y: 2.45, w: 7.5, h: 0.9, fontSize: 40, bold: true, color: "FFFFFF" });
  T(s, "学术界主流方法与我们的选择", { x: 0.8, y: 3.38, w: 7.5, h: 0.6, fontSize: 24, color: "CADCFC" });
  let tx = 0.8;
  ["主流方法", "摆放方式", "2 / 4 / 6 麦", "波束方向"].forEach((t) => {
    const w = 0.4 + [...t].reduce((a, ch) => a + (/[\x00-\x7F]/.test(ch) ? (ch === " " ? 0.05 : 0.1) : 0.17), 0);
    RR(s, tx, 4.4, w, 0.4, "17365D");
    T(s, t, { x: tx, y: 4.4, w, h: 0.4, fontSize: 12, color: "FFFFFF", align: "center", valign: "middle" });
    tx += w + 0.15;
  });
  T(s, "2026 年 12 月", { x: 0.8, y: 6.45, w: 3, h: 0.3, fontSize: 12, color: K.classicLt });
}

// ═════════ 2 结论
{
  const s = body("结论", "方案与学术主流一致；中屏上怎么摆，学术界没有现成答案，靠我们的仿真",
    "文献：9 个会议 / 期刊 2024–2026 年全量统计 + 34 篇核心论文全文精读；仿真：120 个会议室房间仿真（麦克风误差 1 dB / 5°），见《会议中屏麦克风阵列与波束》第 8–11 页");
  const cols = [
    { q: "主流方法是哪些", big: "经典为主", c: K.classic, cap: "会议设备的前端",
      pts: [[["论文数量：含神经网络 ", {}], ["60%", { b: true, c: K.neural }], ["、经典 ", {}], ["40%", { b: true, c: K.classic }]],
            [["会议评测 CHiME-8 前三名的前端都是经典方法（GSS + MVDR）", {}]]] },
    { q: "学术界怎么摆放", big: "0 篇", c: K.risk, cap: "353 篇中专门研究前墙 / 屏幕上阵列的",
      pts: [[["会议数据集都是", {}], ["桌面中央 6–8 麦小圆阵", { b: true }]],
            [["唯一靠墙实测：建模墙面反射后 +0.5–1.5 dB", {}]]] },
    { q: "我们该怎么做", big: "+7.0 dB", c: K.ours, cap: "6 麦环形双讲拾音提升（仿真）",
      pts: [[["摄像头模组 ", {}], ["6 麦环形", { b: true }], ["，4 麦做低成本版", {}]],
            [["5 个预设波束按测向切换", { b: true }], ["，与学术主线一致", {}]]] },
  ];
  const cw = 3.75, gap = 0.4;
  cols.forEach((c, i) => {
    const x = X0 + i * (cw + gap), y = 2.0;
    T(s, "0" + (i + 1), { x, y, w: 0.5, h: 0.35, fontSize: 14, bold: true, color: K.ours, valign: "middle" });
    T(s, c.q, { x: x + 0.5, y, w: cw - 0.5, h: 0.35, fontSize: 15, bold: true, color: K.dark, valign: "middle" });
    L(s, x, y + 0.5, x + cw, y + 0.5, K.hair);
    T(s, c.big, { x, y: y + 0.68, w: cw, h: 0.85, fontSize: 40, bold: true, color: c.c, valign: "middle" });
    T(s, c.cap, { x, y: y + 1.55, w: cw, h: 0.3, fontSize: 11, color: K.mute });
    c.pts.forEach((pt, k) => {
      const yy = y + 2.15 + k * 0.72;
      dot(s, x + 0.06, yy + 0.12, 0.08, c.c);
      RT(s, pt, { x: x + 0.24, y: yy, w: cw - 0.24, h: 0.62, fontSize: 12 });
    });
  });
  RR(s, X0, 5.85, CW, 0.68, K.soft);
  RT(s, [["还差两项验证：", { b: true, c: K.dark }], ["两人相隔 < 90° 时固定波束组的效果；前墙反射对测向与拾音的影响。另有三个问题需要讨论（第 8 页）", {}]],
    { x: X0 + 0.25, y: 5.85, w: CW - 0.5, h: 0.68, fontSize: 12, valign: "middle" });
}

// ═════════ 3 调研范围
{
  const s = body("调研范围", "覆盖近三年 9 个会议 / 期刊的全部论文，从中精读 34 篇核心论文",
    "篇数来自 OpenAlex、Crossref 与 ISCA 官方目录，逐会核对（ICASSP 2024 官方录用 2826 篇，本统计收到 2712 篇，96%）；EUSIPCO 2026 论文集尚未收录；筛选与复核见附录 A");
  const steps = [
    ["22083", "全部论文", "9 个会议 / 期刊\n2024–2026 年", 2.3, "C9D6E3", K.dark],
    ["353", "阵列 / 波束相关", "关键词初筛后\n逐篇看摘要", 1.95, K.classicLt, "FFFFFF"],
    ["160", "与四个问题相关", "形态、麦数\n摆放、波束方向", 1.7, "4F7CAC", "FFFFFF"],
    ["73", "核心论文", "人工挑选", 1.45, "2E5C8A", "FFFFFF"],
    ["34", "全文精读", "另浏览 11 篇", 1.25, K.classic, "FFFFFF"],
  ];
  const cy = 3.2, slot = CW / 5;
  steps.forEach(([n, t, sub, d, fill, fc], i) => {
    const cx = X0 + slot * i + slot / 2;
    dot(s, cx, cy, d, fill);
    T(s, n, { x: cx - d / 2, y: cy - 0.35, w: d, h: 0.7, fontSize: 28, bold: true, color: fc, align: "center", valign: "middle" });
    T(s, t, { x: cx - slot / 2, y: 4.55, w: slot, h: 0.32, fontSize: 13, bold: true, color: K.dark, align: "center" });
    T(s, sub, { x: cx - slot / 2, y: 4.9, w: slot, h: 0.5, fontSize: 10.5, color: K.mute, align: "center" });
    if (i < 4) T(s, "›", { x: cx + slot / 2 - 0.2, y: cy - 0.3, w: 0.4, h: 0.6, fontSize: 28, color: K.faint, align: "center", valign: "middle" });
  });
  let vx = X0;
  const vy = 5.72;
  T(s, "覆盖", { x: vx, y: vy, w: 0.5, h: 0.34, fontSize: 10.5, color: K.mute, valign: "middle" });
  vx += 0.55;
  ["ICASSP", "Interspeech", "WASPAA", "IWAENC", "EUSIPCO", "IEEE/ACM TASLP", "IEEE SPL", "JASA", "JASA Express Letters"].forEach((v) => {
    const w = 0.3 + v.length * 0.085;
    RR(s, vx, vy, w, 0.34, K.pale);
    T(s, v, { x: vx, y: vy, w, h: 0.34, fontSize: 10, color: K.classic, align: "center", valign: "middle" });
    vx += w + 0.1;
  });
  RT(s, [["分类经第二遍规则复核：“经典 / 含神经网络”两分一致 ", {}], ["86%", { b: true }], ["；只看 arXiv 会把经典方法的占比从 40% 低估到 21%", {}]],
    { x: X0, y: 6.25, w: CW, h: 0.32, fontSize: 10.5, color: K.mute });
}

// ═════════ 4 主流方法
{
  const s = body("01  主流方法", "论文数量上神经网络约占六成，但会议设备的前端仍以经典波束为主",
    "353 篇按主方法各归一类，有争议论文改归另一类后各类变动 ≤ 13 篇（附录 A）；会议评测：NOTSOFAR-1 / CHiME-8 总结（Computer Speech & Language 2025）；神经滤波算力：NDF（JASA 2026）14.1 G 次乘加 / s，我们阶段一约 26 M 次 / s（估算）");
  [["40%", "经典方法  141 篇", K.classic], ["60%", "含神经网络  212 篇", K.neural]].forEach(([n, t, c], i) => {
    const x = X0 + i * 2.6;
    T(s, n, { x, y: 1.95, w: 2.4, h: 0.7, fontSize: 36, bold: true, color: c, valign: "middle" });
    T(s, t, { x, y: 2.65, w: 2.4, h: 0.3, fontSize: 11, color: K.mute });
  });
  T(s, "2024–2026 年 353 篇相关论文 · 按主方法分类（篇）", { x: X0, y: 3.15, w: 7.2, h: 0.3, fontSize: 11, bold: true, color: K.ink });
  const cats = ["经典自适应 / 盲分离（MVDR、GSS）", "固定 / 差分 / 区域波束设计", "全神经多通道（网络直接出语音）", "方向可控的神经空间滤波", "神经网络 + 线性波束", "与阵列几何无关 / 分布式"];
  s.addChart(p.charts.BAR, [
    { name: "经典", labels: cats, values: [85, 56, 0, 0, 0, 0] },
    { name: "含神经网络", labels: cats, values: [0, 0, 73, 49, 45, 45] },
  ], {
    x: X0 - 0.1, y: 3.45, w: 7.45, h: 3.3, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 55,
    chartColors: [K.classic, K.neural], catAxisOrientation: "maxMin",
    catAxisLabelFontFace: F, valAxisLabelFontFace: F, titleFontFace: F, legendFontFace: F, catAxisLabelFontSize: 11, catAxisLabelColor: K.ink, catAxisLineShow: false,
    valAxisHidden: true, valAxisMaxVal: 90, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "inEnd", dataLabelFontFace: F, dataLabelFontSize: 11, dataLabelColor: "FFFFFF", dataLabelFontBold: true,
    dataLabelFormatCode: "0;;;", showLegend: false,
  });
  const xr = 8.45, wr = W - X0 - xr;
  RR(s, xr, 1.95, wr, 4.75, K.soft);
  T(s, "落到会议设备上", { x: xr + 0.3, y: 2.12, w: wr - 0.6, h: 0.35, fontSize: 14, bold: true, color: K.dark });
  const items = [
    ["MdGroups", K.classic, [["会议评测", { b: true }], ["（CHiME-8 / NOTSOFAR-1）前三名的前端都是 GSS + MVDR", {}]]],
    ["MdBlurCircular", K.classic, [["会议阵列构型研究", { b: true }], ["（同心圆阵、稀疏圆弧阵、区域波束）都是经典固定波束设计", {}]]],
    ["MdMemory", K.neural, [["神经可转向滤波", { b: true }], ["增长最快，但算力约为我们阶段一的 ", {}], ["500 倍", { b: true, c: K.risk }]]],
  ];
  for (let i = 0; i < items.length; i++) {
    const [nm, c, txt] = items[i];
    const y = 2.68 + i * 1.02;
    await icCircle(s, nm, c, xr + 0.55, y + 0.3, 0.5);
    RT(s, txt, { x: xr + 0.95, y, w: wr - 1.2, h: 0.9, fontSize: 11.5 });
  }
  L(s, xr + 0.3, 5.8, xr + wr - 0.3, 5.8, K.hair);
  RT(s, [["对 12-03 结论的补充：", { b: true, c: K.dark }], ["“主流是神经网络”只按论文数量成立；含神经网络的占比三年 61% → 60% → 65%，增长缓慢", {}]],
    { x: xr + 0.3, y: 5.9, w: wr - 0.6, h: 0.72, fontSize: 10.5, color: K.mute });
}

// ═════════ 5 摆放
{
  const s = body("02  摆放方式", "学术界几乎只研究桌面中央的圆阵；中屏贴着前墙怎么摆，要靠我们的仿真",
    "数据集：AMI、LibriCSS、DiPCo、NOTSOFAR-1、DICIT（LOCATA 文档）、Eigenmike（DCASE）、Project Denmark；靠墙实测：EUSIPCO 2018《Acoustic Beamforming in Front of a Reflective Plane》（8 麦，墙前 12 / 20 cm，混响 0.7 s）；我们：120 个会议室房间仿真");
  const slot = CW / 6, gy = 2.75;
  const lab = [
    ["桌面圆阵", "AMI：8 麦，半径 10 cm"],
    ["圆阵 + 圆心", "LibriCSS、DiPCo 等：6 + 1 麦"],
    ["电视线阵", "DICIT：15 麦，孔径 2.24 m"],
    ["球阵", "Eigenmike：32 麦，直径 8.4 cm"],
    ["分布式", "手机、笔记本拼成阵列"],
    ["中屏贴前墙", "我们的场景"],
  ];
  const cxs = lab.map((_, i) => X0 + slot * i + slot / 2);
  RR(s, cxs[5] - slot / 2 + 0.06, 1.85, slot - 0.12, 2.9, K.oursLt);
  const people = (cx) => { for (let k = 0; k < 6; k++) { const a = (2 * Math.PI * k) / 6 + 0.5; dot(s, cx + 0.72 * Math.cos(a), gy - 0.72 * Math.sin(a), 0.14, K.faint); } };
  glyph(s, cxs[0], gy, 0.42, 8, K.classic); people(cxs[0]);
  glyph(s, cxs[1], gy, 0.42, 6, K.classic, { center: true }); people(cxs[1]);
  R(s, cxs[2] - 0.75, gy - 0.5, 1.5, 0.55, "E3EAF2", { line: { color: K.classicLt, width: 0.75 } });
  [-0.68, -0.52, -0.36, -0.2, -0.12, -0.06, -0.02, 0.02, 0.06, 0.12, 0.2, 0.36, 0.52, 0.68].forEach((dx) => dot(s, cxs[2] + dx, gy + 0.16, 0.06, K.classic));
  [-0.4, 0, 0.4].forEach((dx) => dot(s, cxs[2] + dx, gy + 0.65, 0.14, K.faint));
  s.addShape(p.shapes.OVAL, { x: cxs[3] - 0.45, y: gy - 0.45, w: 0.9, h: 0.9, fill: { color: "E3EAF2" }, line: { color: K.classicLt, width: 0.75 } });
  [[-0.18, -0.15], [0.18, -0.15], [-0.18, 0.18], [0.18, 0.18]].forEach(([dx, dy]) => dot(s, cxs[3] + dx, gy + dy, 0.1, K.classic));
  RR(s, cxs[4] - 0.42, gy - 0.25, 0.84, 0.5, "E3EAF2", { line: { color: K.classicLt, width: 0.75 } });
  [[-0.7, -0.45], [0, -0.62], [0.7, -0.45], [-0.72, 0.38], [0.72, 0.38], [0, 0.55]].forEach(([dx, dy]) => R(s, cxs[4] + dx - 0.06, gy + dy - 0.1, 0.12, 0.2, K.classic));
  // 我们的场景：前墙 + 屏幕 + 模组环形 + 屏前的人
  L(s, cxs[5] - 0.8, gy - 0.6, cxs[5] + 0.8, gy - 0.6, K.ours, 2.25);
  R(s, cxs[5] - 0.62, gy - 0.58, 1.24, 0.12, K.oursMid);
  glyph(s, cxs[5], gy - 0.22, 0.14, 6, K.ours, { ringColor: K.ours, d: 0.065 });
  [-0.45, 0, 0.45].forEach((dx) => dot(s, cxs[5] + dx, gy + 0.55, 0.14, K.faint));
  T(s, "前墙", { x: cxs[5] + 0.35, y: gy - 0.88, w: 0.5, h: 0.22, fontSize: 8.5, color: K.ours });
  lab.forEach(([t, sub], i) => {
    T(s, t, { x: cxs[i] - slot / 2, y: 3.75, w: slot, h: 0.3, fontSize: 12.5, bold: true, color: i === 5 ? K.ours : K.dark, align: "center" });
    T(s, sub, { x: cxs[i] - slot / 2 + 0.03, y: 4.07, w: slot - 0.06, h: 0.5, fontSize: 9.5, color: K.mute, align: "center" });
  });
  T(s, "俯视示意，未按比例  ·  蓝点 = 麦克风，灰点 = 说话人", { x: X0, y: 4.88, w: 8, h: 0.25, fontSize: 9, color: K.faint });

  const bw = (CW - 0.6) / 3, by = 5.28;
  [{ big: "0 / 353", c: K.risk, t: "相关论文中专门研究前墙 / 屏幕上阵列摆放的篇数（41 篇涉及会议）" },
   { big: "+0.5–1.5 dB", c: K.classic, t: "唯一靠墙实测：把墙面反射写进模型、现场标定后的指向性提升" }].forEach((b, i) => {
    const x = X0 + i * (bw + 0.3);
    L(s, x, by, x, by + 1.35, b.c, 2.5);
    T(s, b.big, { x: x + 0.2, y: by, w: bw - 0.2, h: 0.6, fontSize: 26, bold: true, color: b.c, valign: "middle" });
    T(s, b.t, { x: x + 0.2, y: by + 0.65, w: bw - 0.3, h: 0.7, fontSize: 11 });
  });
  const x3 = X0 + 2 * (bw + 0.3);
  L(s, x3, by, x3, by + 1.35, K.ours, 2.5);
  T(s, "我们仿真 · 双讲拾音提升", { x: x3 + 0.2, y: by, w: bw - 0.2, h: 0.3, fontSize: 11, bold: true, color: K.ours });
  [["摄像头模组 6 麦环形", 7.0, K.ours], ["下边框 6 麦线阵", 1.0, K.oursMid]].forEach(([n, v, c], k) => {
    const yy = by + 0.42 + k * 0.48, L0 = x3 + 1.95, maxW = bw - 2.85;
    T(s, n, { x: x3 + 0.2, y: yy, w: 1.75, h: 0.36, fontSize: 10.5, valign: "middle" });
    R(s, L0, yy + 0.06, (maxW * v) / 7.0, 0.24, c);
    T(s, "+" + v.toFixed(1) + " dB", { x: L0 + (maxW * v) / 7.0 + 0.08, y: yy, w: 0.8, h: 0.36, fontSize: 11, bold: true, color: K.ours, valign: "middle" });
  });
}

// ═════════ 6 2 / 4 / 6 麦
{
  const s = body("03  麦克风数量", "6 麦为主、4 麦做低成本版；2 麦的经典波束几乎没有增益",
    "我们：120 个会议室房间仿真，麦克风误差 1 dB / 5°；2 麦为下边框 6 cm 线阵，4 / 6 麦为摄像头模组环形（半径 5 cm）；拾音 = 5 个预设波束按测向选、双讲（2 麦加稳健 MVDR 也 ≤ 0.9 dB）；计算量为估算。文献：2N+1 规则 arXiv 2602.23119；双麦 ICASSP 2025 CDUNet；4 麦扇区唤醒 ICASSP 2024；Spatial-Magnifier Interspeech 2026");
  const lw = 2.55, cx0 = X0 + lw + 0.1, gap = 0.15, cw = (CW - lw - 0.1 - 2 * gap) / 3;
  const colX = (i) => cx0 + i * (cw + gap);
  RR(s, colX(2) - 0.05, 1.85, cw + 0.1, 4.95, K.oursLt);
  [[2, "2 麦", "下边框线阵 6 cm"], [4, "4 麦", "模组小环 · 低成本版"], [6, "6 麦", "模组环形 · 主方案"]].forEach(([n, t, sub], i) => {
    const mid = colX(i) + cw / 2;
    if (n === 2) { L(s, mid - 0.35, 2.3, mid + 0.35, 2.3, K.faint); dot(s, mid - 0.18, 2.3, 0.12, K.classic); dot(s, mid + 0.18, 2.3, 0.12, K.classic); }
    else glyph(s, mid, 2.3, 0.28, n, i === 2 ? K.ours : K.classic, { d: 0.11 });
    T(s, t, { x: colX(i), y: 2.68, w: cw, h: 0.38, fontSize: 18, bold: true, color: i === 2 ? K.ours : K.dark, align: "center" });
    T(s, sub, { x: colX(i), y: 3.05, w: cw, h: 0.26, fontSize: 10, color: K.mute, align: "center" });
  });
  const rows = [
    ["双讲拾音提升", "仿真", ["+0.1 dB", "+6.6 dB", "+7.0 dB"], 22],
    ["测向误差 ≤ 10° 的比例", "仿真 · 远端安静", ["72%", "67%", "80%"], 22],
    ["环形可连续转向的阶数", "理论：N 阶需 ≥ 2N+1 麦", ["—", "1 阶", "2 阶"], 18],
    ["阶段一计算量", "估算 · M 次 / s", ["7", "16", "26"], 18],
  ];
  const ry0 = 3.45, rh = 0.66;
  rows.forEach(([t, sub, vals, fs], r) => {
    const y = ry0 + r * rh;
    L(s, X0, y, W - X0, y, K.hair);
    T(s, t, { x: X0, y: y + 0.08, w: lw, h: 0.3, fontSize: 12, bold: true, color: K.dark });
    T(s, sub, { x: X0, y: y + 0.36, w: lw, h: 0.25, fontSize: 9, color: K.mute });
    vals.forEach((v, i) => T(s, v, { x: colX(i), y, w: cw, h: rh, fontSize: fs, bold: true, color: i === 2 ? K.ours : (i === 0 && r === 0 ? K.faint : K.dark), align: "center", valign: "middle" }));
  });
  const yl = ry0 + 4 * rh;
  L(s, X0, yl, W - X0, yl, K.hair);
  T(s, "文献", { x: X0, y: yl + 0.1, w: lw, h: 0.3, fontSize: 12, bold: true, color: K.dark });
  T(s, "同麦数下的公开结果", { x: X0, y: yl + 0.38, w: lw, h: 0.25, fontSize: 9, color: K.mute });
  [
    [["双麦 3 cm：延迟求和 PESQ 2.08 → 2.09，几乎不变；神经网络到 2.50", {}]],
    [["4 麦小圆阵分 3 个扇区各跑唤醒词：检出率 ", {}], ["+24%", { b: true }]],
    [["噪声大时 2 → 6 麦：SI-SDR ", {}], ["3.1 → 9.5 dB", { b: true }], ["；噪声小时差别很小", {}]],
  ].forEach((t, i) => RT(s, t, { x: colX(i) + 0.15, y: yl + 0.1, w: cw - 0.3, h: 0.8, fontSize: 10.5, align: "center" }));
}

// ═════════ 7 波束方向
{
  const s = body("04  波束方向", "“一组固定波束 + 按测向选”算力最小、效果够用，我们采用这种",
    "固定波束组：IWAENC 2026《Circular Differential Beamformer Fusion with Target DOA Estimation》，8 麦圆阵半径 2 cm，8 × 6 × 3 m，混响 0.3 s，两个干扰人（相对目标 90°–180° 移动 + 210° 固定），仿真；最早见 Kellermann ICASSP 1991。风险：SPL 2026 圆阵 LCMV 转向限制；WASPAA 2025 自转向空间选择滤波");
  const lw = 6.75;
  const ap = [
    { t: "一组固定波束里选", d: "事先算好几个朝向，按测向或输出功率选一个", cost: 1, ours: true },
    { t: "连续转向的差分波束", d: "环形阵实时改权重，指向任意角度；6 麦最多 2 阶", cost: 1 },
    { t: "神经网络可转向滤波", d: "输入目标方向，网络直接输出该方向的语音", cost: 3 },
  ];
  ap.forEach((a, i) => {
    const y = 1.95 + i * 1.12, hh = 1.0;
    RR(s, X0, y, lw, hh, a.ours ? K.oursLt : K.soft, a.ours ? { line: { color: K.ours, width: 1.25 } } : {});
    const ox = X0 + 0.75, oy = y + hh - 0.14;
    if (i === 0) [50, 70, 110, 130].forEach((phi) => lobe(s, ox, oy, 0.6, phi, 9, K.classicLt, 30));
    if (i === 0) lobe(s, ox, oy, 0.78, 90, 9, K.ours, 0);
    if (i === 1) {
      lobe(s, ox, oy, 0.78, 65, 20, K.classic, 15);
      s.addShape(p.shapes.ARC, { x: ox - 0.5, y: oy - 0.5, w: 1.0, h: 1.0, angleRange: [210, 330], line: { color: K.mute, width: 1, dashType: "dash" } });
    }
    if (i === 2) {
      lobe(s, ox, oy, 0.78, 90, 16, K.neural, 15);
      RR(s, ox - 0.25, oy - 0.25, 0.5, 0.22, K.neural);
      T(s, "NN", { x: ox - 0.25, y: oy - 0.25, w: 0.5, h: 0.22, fontSize: 8, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    }
    dot(s, ox, oy, 0.09, K.dark);
    T(s, a.t, { x: X0 + 1.6, y: y + 0.15, w: 3.5, h: 0.36, fontSize: 14, bold: true, color: K.dark });
    T(s, a.d, { x: X0 + 1.6, y: y + 0.52, w: 3.6, h: 0.42, fontSize: 10.5, color: K.mute });
    T(s, "算力", { x: X0 + 5.3, y: y + 0.18, w: 0.5, h: 0.3, fontSize: 9.5, color: K.mute, valign: "middle" });
    for (let k = 0; k < 3; k++) dot(s, X0 + 5.9 + k * 0.22, y + 0.33, 0.14, k < a.cost ? (a.cost === 3 ? K.risk : K.classic) : K.hair);
    if (a.ours) { RR(s, X0 + 5.3, y + 0.58, 1.2, 0.3, K.ours); T(s, "我们采用", { x: X0 + 5.3, y: y + 0.58, w: 1.2, h: 0.3, fontSize: 10.5, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); }
    if (a.cost === 3) T(s, "约 500 倍", { x: X0 + 5.3, y: y + 0.58, w: 1.3, h: 0.3, fontSize: 10.5, bold: true, color: K.risk, valign: "middle" });
  });
  const xr = X0 + lw + 0.45, wr = W - X0 - xr;
  T(s, "固定波束组的效果", { x: xr, y: 1.95, w: wr, h: 0.32, fontSize: 13, bold: true, color: K.dark });
  T(s, "文献 · 8 麦圆阵 · 信干比 SIR（dB）", { x: xr, y: 2.27, w: wr, h: 0.26, fontSize: 9.5, color: K.mute });
  const nameW = 1.85, bx = xr + nameW, bwMax = wr - nameW - 0.95;
  [["不处理", 5.4, 5.4, "5.4", K.faint], ["单个固定波束", 9.8, 14.9, "9.8–14.9", K.classicLt], ["按测向 + 输出功率选", 18.4, 18.4, "18.4", K.classic]].forEach(([n, lo, hi, lab, c], i) => {
    const y = 2.75 + i * 0.62;
    T(s, n, { x: xr, y, w: nameW - 0.1, h: 0.4, fontSize: 11, valign: "middle" });
    R(s, bx, y + 0.06, (bwMax * lo) / 18.4, 0.28, c);
    if (hi > lo) R(s, bx + (bwMax * lo) / 18.4, y + 0.06, (bwMax * (hi - lo)) / 18.4, 0.28, c, { fill: { color: c, transparency: 55 } });
    T(s, lab, { x: bx + (bwMax * hi) / 18.4 + 0.08, y, w: 0.95, h: 0.4, fontSize: 12, bold: true, color: i === 2 ? K.classic : K.mute, valign: "middle" });
  });
  RT(s, [["PESQ 1.75 → ", {}], ["2.24", { b: true }], ["；测向误差 3.6° 时与用真实方向几乎一样（2.24 vs 2.25）", {}]], { x: xr, y: 4.65, w: wr, h: 0.5, fontSize: 10.5, color: K.mute });
  const ry = 5.42;
  T(s, "文献没覆盖、需要注意", { x: X0, y: ry, w: 4, h: 0.3, fontSize: 12, bold: true, color: K.risk });
  const risks = [
    [["干扰都离目标 ≥ 90°", { b: true }], ["：会议室发言人都在屏前，常相隔不到 90°，没人测过", {}]],
    [["小圆阵对扬声器方向置零", { b: true }], ["：1 kHz 附近主瓣偏离目标，要加主瓣约束", {}]],
    [["测向误差 3° → 14°", { b: true }], ["：神经空间滤波增益 3.5 → 2.7 dB，定位与波束要联调", {}]],
  ];
  const rw = (CW - 0.4) / 3;
  for (let i = 0; i < 3; i++) {
    const x = X0 + i * (rw + 0.2);
    await ic(s, "MdWarningAmber", K.risk, x, ry + 0.42, 0.3);
    RT(s, risks[i], { x: x + 0.4, y: ry + 0.4, w: rw - 0.45, h: 0.95, fontSize: 10.5 });
  }
}

// ═════════ 8 下一步与讨论
{
  const s = body("下一步", "补两项仿真、做一组对照；有三个问题需要讨论确定",
    "唤醒扇区：ICASSP 2024《Sector-Based Interference Cancellation for Robust Keyword Spotting Applications Using an Informed MPDR Beamformer》（4 麦圆阵半径 2.05 cm，仿真，声源功率用真值）；扬声器位置与环形半径见《会议中屏麦克风阵列与波束》第 12 页");
  const cw = (CW - 0.6) / 2;
  const cols = [
    { h: "下一步仿真", icon: "MdScience", c: K.ours, items: [
      ["两人相隔 < 90°", "固定波束组能否压住另一位发言人"],
      ["前墙反射", "把墙面镜像写进波束与测向，看贴墙能补回多少"],
      ["对照：6 麦环形差分（1–2 阶）", "加按输出功率选波束，与现方案比较"],
    ] },
    { h: "需要讨论", icon: "MdForum", c: K.classic, items: [
      ["测向算法是否作为下一步调研重点", "本次只覆盖阵列与波束"],
      ["唤醒阶段是否用多扇区波束分别跑唤醒词", "文献检出率 +24%（单波束 +9%），需与唤醒模块约定接口"],
      ["扬声器装在屏下还是两侧", "决定环形半径取 4 cm 还是 5 cm"],
    ] },
  ];
  for (let j = 0; j < 2; j++) {
    const c = cols[j], x = X0 + j * (cw + 0.6), y0 = 2.0;
    await icCircle(s, c.icon, c.c, x + 0.3, y0 + 0.28, 0.56);
    T(s, c.h, { x: x + 0.75, y: y0 + 0.08, w: cw - 0.8, h: 0.4, fontSize: 17, bold: true, color: K.dark, valign: "middle" });
    L(s, x, y0 + 0.75, x + cw, y0 + 0.75, c.c, 1.5);
    c.items.forEach(([t, d], i) => {
      const y = y0 + 1.0 + i * 1.22;
      T(s, String(i + 1), { x, y, w: 0.45, h: 0.5, fontSize: 24, bold: true, color: c.c });
      T(s, t, { x: x + 0.55, y: y + 0.02, w: cw - 0.6, h: 0.36, fontSize: 14, bold: true, color: K.dark });
      T(s, d, { x: x + 0.55, y: y + 0.42, w: cw - 0.6, h: 0.6, fontSize: 11, color: K.mute });
      if (i < 2) L(s, x + 0.55, y + 1.08, x + cw, y + 1.08, K.hair);
    });
  }
}

// ═════════ 附录 A 统计口径
{
  const s = body("附录 A  ·  统计口径", "9 个会议 / 期刊 2024–2026 年全量统计，归类做第二遍复核",
    "篇数来源：OpenAlex、Crossref、ISCA 官方目录；ICASSP 2024 官方录用 2826 篇，本统计收到 2712 篇（96%）");
  table(s, [
    ["会议 / 期刊", "2024", "2025", "2026"],
    ["ICASSP", "31 / 2712", "25 / 3312", "32 / 4589"],
    ["Interspeech", "18 / 1065", "19 / 1179", "23 / 1364"],
    ["WASPAA（单数年）", "—", "8 / 101", "—"],
    ["IWAENC（双数年）", "23 / 103", "—", "30 / 126"],
    ["EUSIPCO", "10 / 559", "11 / 559", "未收录"],
    ["IEEE/ACM TASLP", "33 / 430", "26 / 399", "19 / 358"],
    ["IEEE SPL", "5 / 763", "13 / 890", "11 / 847"],
    ["JASA", "3 / 678", "3 / 793", "8 / 784"],
    ["JASA Express Letters", "2 / 137", "0 / 161", "0 / 174"],
  ], X0, 1.95, [2.3, 1.35, 1.35, 1.35], 0.4, 10, true);
  T(s, "相关篇数 / 总篇数", { x: X0, y: 6.05, w: 4, h: 0.25, fontSize: 9.5, color: K.mute });
  const xr = 7.75, wr = W - X0 - xr;
  [
    ["筛选", "标题 + 摘要宽关键词初筛 1046 篇 → 逐篇看摘要保留 336 篇 → 放宽“必须出现声学词”补查找回 17 篇 → 共 353 篇"],
    ["排除", "只测向、识别与说话人日志后端、Ambisonics 编码、主动降噪、回声消除、扬声器阵列、水声与超声"],
    ["归类", "每篇按主方法归一类；43 篇有争议的同时记“可能的另一类”，改归后各类范围：85（73–97）、56（43–64）、73（65–75）、49（49–55）、45（37–55）、45（43–49）"],
    ["复核", "固定关键词规则再归一遍：六类一致 71%（κ = 0.64），“经典 / 含神经网络”两分一致 86%；不一致的 89 篇逐条复查"],
    ["精读", "核心 73 篇：全文精读 34、浏览 11、仅读摘要 28（摘要均为差分 / 超指向设计推导）"],
  ].forEach(([h, d], i) => {
    const y = 1.95 + i * 0.88;
    T(s, h, { x: xr, y, w: 0.6, h: 0.3, fontSize: 11, bold: true, color: K.classic });
    T(s, d, { x: xr + 0.65, y, w: wr - 0.65, h: 0.84, fontSize: 10 });
  });
}

// ═════════ 附录 B 关键数字
{
  const s = body("附录 B  ·  关键数字", "每条结论对应的论文、条件与数字", "均为论文中的仿真或实测结果；完整出处见附录 C");
  table(s, [
    ["问题", "论文", "条件", "关键数字"],
    ["麦数", "Interspeech 2026 Spatial-Magnifier", "6 麦孔径 20 cm，输入 SNR −10–5 dB，仿真", "2 / 3 / 6 麦 SI-SDR 3.1 / 5.4 / 9.5 dB"],
    ["麦数", "SPL 2025 UniArray", "8 麦圆阵半径 5 cm 取子集，两人分离，SNR 10–20 dB", "8 / 6 / 4 / 2 麦 13.76 / 13.76 / 13.75 / 13.50 dB"],
    ["麦数", "ICASSP 2025 CDUNet", "双麦 3 cm，SNR 0 dB，一个干扰人", "PESQ 不处理 2.08、延迟求和 2.09、网络 2.50"],
    ["形态", "arXiv 2602.23119", "均匀圆阵差分波束", "连续转向 N 阶需 ≥ 2N+1 麦"],
    ["形态", "TASLP 2025 会议稳健波束（Technion）", "23 麦，说话人偏 40°", "区域波束 PESQ 1.93 vs 超指向 1.66"],
    ["摆放", "EUSIPCO 2018 反射面前的波束", "8 麦，墙前 12 / 20 cm，混响 0.7 s，实测", "建模墙面反射后指向性 +0.5–1.5 dB"],
    ["方向", "IWAENC 2026 环形差分波束融合 + 测向", "8 麦圆阵半径 2 cm，混响 0.3 s，两个干扰人，仿真", "SIR 5.4 → 18.4 dB，PESQ 1.75 → 2.24"],
    ["方向", "ICASSP 2024 扇区干扰抵消 + 唤醒词", "4 麦圆阵半径 2.05 cm，3 个扇区，仿真（声源功率用真值）", "唤醒检出率 +24%（传统 MPDR −56%）"],
    ["方向", "SPL 2026 圆阵 LCMV 转向限制", "8 麦圆阵半径 3 cm，两个置零方向", "1 kHz 主瓣偏离目标，需主瓣约束"],
    ["方向", "WASPAA 2025 自转向空间选择滤波", "3 麦圆阵直径 10 cm，移动说话人", "测向误差 3° / 14°：增益 3.5 / 2.7 dB"],
  ], X0, 1.95, [0.75, 3.55, 4.15, 3.48], 0.42, 10);
}

// ═════════ 附录 C 参考文献
{
  const s = body("附录 C  ·  参考文献", "正文引用的主要论文", "");
  const refs = [
    ["主流方法", 0, 1.95, [
      "Abramovski 等，NOTSOFAR-1 / CHiME-8 挑战总结，Computer Speech & Language 2025（arXiv 2501.17304）",
      "Huang 等，神经方向滤波 NDF，JASA 2026（arXiv 2511.07185）",
      "SoundTRC: DNN-based Acoustic Target Region Control，ICASSP 2025",
    ]],
    ["摆放方式", 0, 3.5, [
      "Acoustic Beamforming in Front of a Reflective Plane，EUSIPCO 2018",
      "Robust Beamforming for Multispeaker Audio Conferencing Under DOA Uncertainty，IEEE/ACM TASLP 2025",
      "Optimal Region-of-Interest Beamforming for Audio Conferencing with Dual Perpendicular Sparse Circular Sectors，WASPAA 2025",
    ]],
    ["麦克风数量", 0, 5.05, [
      "Spatial-Magnifier，Interspeech 2026（arXiv 2605.04749）",
      "UniArray，IEEE SPL 2025",
      "CDUNet 双麦定向增强，ICASSP 2025（arXiv 2412.18141）",
      "Huang、Cohen、Chen、Benesty，均匀圆阵差分波束的零点约束设计，arXiv 2602.23119",
    ]],
    ["波束方向", 1, 1.95, [
      "Kellermann，A Self-Steering Digital Microphone Array，ICASSP 1991",
      "Xiong 等，Circular Differential Beamformer Fusion with Target DOA Estimation for Robust Speech Enhancement，IWAENC 2026",
      "Robust Fusion of Differential Beamformers for Speech Enhancement in Dynamic Interference Conditions，IEEE SPL 2025",
      "Revisiting Steering Limitations of LCMV Beamforming for Circular Microphone Arrays and a Mainlobe-Controlled Solution，IEEE SPL 2026",
      "Milano、Thiergart、Habets，Sector-Based Interference Cancellation for Robust Keyword Spotting Applications Using an Informed MPDR Beamformer，ICASSP 2024",
      "自转向空间选择滤波（Hamburg），WASPAA 2025",
    ]],
  ];
  const cw = (CW - 0.5) / 2;
  refs.forEach(([h, col, y, list]) => {
    const x = X0 + col * (cw + 0.5);
    T(s, h, { x, y, w: cw, h: 0.3, fontSize: 11.5, bold: true, color: K.classic });
    s.addText(list.map((t, k) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: k < list.length - 1 } })),
      { x, y: y + 0.34, w: cw, h: col === 1 ? 4.5 : 1.2, fontFace: F, lang: "zh-CN", fontSize: 9.5, color: K.ink, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
  });
}

  // 保存，并把所有语言标签统一为 zh-CN
  const buf = await p.write({ outputType: "nodebuffer" });
  const JSZip = require("jszip");
  const z = await JSZip.loadAsync(buf);
  for (const n of Object.keys(z.files)) {
    if (/\.xml$/.test(n)) z.file(n, (await z.file(n).async("string")).replace(/lang="en-US"/g, 'lang="zh-CN"'));
  }
  require("fs").writeFileSync(OUT, await z.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("saved " + OUT);
})();
