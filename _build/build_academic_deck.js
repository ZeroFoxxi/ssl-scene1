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
  ["主流方法", "怎么摆放", "我们怎么做"].forEach((t) => {
    const w = 0.4 + [...t].reduce((a, ch) => a + (/[\x00-\x7F]/.test(ch) ? (ch === " " ? 0.05 : 0.1) : 0.17), 0);
    RR(s, tx, 4.4, w, 0.4, "17365D");
    T(s, t, { x: tx, y: 4.4, w, h: 0.4, fontSize: 12, color: "FFFFFF", align: "center", valign: "middle" });
    tx += w + 0.15;
  });
  T(s, "2026 年 12 月", { x: 0.8, y: 6.45, w: 3, h: 0.3, fontSize: 12, color: K.classicLt });
}

// ═════════ 2 主流方法
{
  const s = body("01  主流方法是哪些", "论文里神经网络占六成，会议设备里用的仍是经典波束",
    "统计：ICASSP、Interspeech、WASPAA、IWAENC、EUSIPCO、TASLP、SPL、JASA、JASA-EL 2024–2026 年全部论文；会议评测：NOTSOFAR-1 / CHiME-8 总结（Computer Speech & Language 2025）；算力：NDF（JASA 2026）14.1 G 次乘加 / s vs 我们阶段一约 26 M 次 / s（估算）");
  T(s, "论文里", { x: X0, y: 1.9, w: 3, h: 0.35, fontSize: 15, bold: true, color: K.mute });
  s.addChart(p.charts.DOUGHNUT, [{ name: "方法", labels: ["经典方法", "含神经网络"], values: [141, 212] }], {
    x: X0 - 0.1, y: 2.3, w: 3.7, h: 3.4, holeSize: 66, chartColors: [K.classic, K.neural], showLegend: false,
    showValue: false, showPercent: false, showLabel: false, dataBorder: { pt: 2, color: "FFFFFF" },
    titleFontFace: F, legendFontFace: F, dataLabelFontFace: F,
  });
  T(s, "353", { x: X0 + 0.55, y: 3.55, w: 2.4, h: 0.6, fontSize: 32, bold: true, color: K.dark, align: "center", valign: "middle" });
  T(s, "篇相关论文", { x: X0 + 0.55, y: 4.12, w: 2.4, h: 0.3, fontSize: 11, color: K.mute, align: "center" });
  [["60%", "含神经网络", "神经网络 + 线性波束\n全神经多通道、可转向神经滤波", K.neural], ["40%", "经典方法", "MVDR / GSS 自适应\n固定 / 差分 / 超指向波束", K.classic]].forEach(([n, t, m, c], i) => {
    const y = 2.4 + i * 1.75;
    R(s, 4.2, y + 0.08, 0.08, 1.45, c);
    T(s, n, { x: 4.45, y, w: 1.9, h: 0.6, fontSize: 32, bold: true, color: c, valign: "middle" });
    T(s, t, { x: 4.45, y: y + 0.6, w: 1.9, h: 0.3, fontSize: 12, bold: true, color: K.ink });
    T(s, m, { x: 4.45, y: y + 0.92, w: 2.2, h: 0.6, fontSize: 9.5, color: K.mute });
  });
  // 漏斗一行
  const fy = 5.95;
  [["22083", "全部论文"], ["353", "相关"], ["34", "全文精读"]].forEach(([n, t], i) => {
    const x = X0 + i * 2.05;
    RR(s, x, fy, 1.7, 0.55, K.pale);
    RT(s, [[n + " ", { b: true, c: K.classic }], [t, {}]], { x, y: fy, w: 1.7, h: 0.55, fontSize: 11, align: "center", valign: "middle" });
    if (i < 2) T(s, "→", { x: x + 1.7, y: fy, w: 0.35, h: 0.55, fontSize: 14, color: K.faint, align: "center", valign: "middle" });
  });
  // vs
  T(s, "vs", { x: 6.65, y: 3.6, w: 0.6, h: 0.5, fontSize: 18, bold: true, color: K.faint, align: "center", valign: "middle" });
  // 右：设备里
  const xr = 7.35, wr = W - X0 - xr;
  RR(s, xr, 1.9, wr, 4.65, K.soft);
  T(s, "会议设备里", { x: xr + 0.35, y: 2.08, w: 3, h: 0.35, fontSize: 15, bold: true, color: K.mute });
  const rows = [
    ["MdEmojiEvents", K.classic, "会议评测前三名都用经典波束", "CHiME-8 / NOTSOFAR-1：说话人引导的 MVDR（GSS）"],
    ["MdBlurCircular", K.classic, "会议阵列设计都是经典固定波束", "同心圆阵、稀疏圆弧阵、区域波束"],
    ["MdMemory", K.risk, "神经可转向滤波算力太大", "约为我们阶段一方案的 500 倍"],
  ];
  for (let i = 0; i < rows.length; i++) {
    const [nm, c, t, d] = rows[i], y = 2.75 + i * 1.2;
    await icCircle(s, nm, c, xr + 0.75, y + 0.38, 0.7);
    T(s, t, { x: xr + 1.35, y: y + 0.05, w: wr - 1.55, h: 0.38, fontSize: 15, bold: true, color: K.dark });
    T(s, d, { x: xr + 1.35, y: y + 0.45, w: wr - 1.55, h: 0.32, fontSize: 11.5, color: K.mute });
  }
}

// ═════════ 3 怎么摆
{
  const s = body("02  怎么摆放", "学术界的阵列都放在桌面中央；中屏贴着前墙，没有现成研究，我们用仿真选位置",
    "会议数据集：AMI、LibriCSS、DiPCo、NOTSOFAR-1；文献统计 2024–2026 年 353 篇相关论文中 41 篇涉及会议，0 篇研究前墙 / 屏幕上的阵列；唯一靠墙实测 EUSIPCO 2018：建模墙面反射后指向性 +0.5–1.5 dB。我们：120 个会议室房间仿真，麦克风误差 1 dB / 5°，双讲");
  const pw = (CW - 0.4) / 2;
  // 左：学术界
  const xl = X0;
  RR(s, xl, 1.9, pw, 4.75, K.soft);
  T(s, "学术界：桌面中央", { x: xl + 0.35, y: 2.05, w: pw - 0.7, h: 0.38, fontSize: 16, bold: true, color: K.classic });
  const cx = xl + pw / 2, cy = 3.75;
  RR(s, cx - 1.35, cy - 0.7, 2.7, 1.4, "FFFFFF", { line: { color: K.hair, width: 1 }, rectRadius: 0.3 });
  glyph(s, cx, cy, 0.32, 8, K.classic, { d: 0.09 });
  dot(s, cx, cy, 0.09, K.classic);
  [[-0.9, -1.05], [0, -1.05], [0.9, -1.05], [-0.9, 1.05], [0, 1.05], [0.9, 1.05], [-1.75, 0], [1.75, 0]].forEach(([dx, dy]) => dot(s, cx + dx, cy + dy, 0.26, K.faint));
  T(s, "6–8 麦小圆阵（常加圆心 1 麦），半径 3.5–10 cm\nAMI、LibriCSS、DiPCo、NOTSOFAR-1 等会议数据集", { x: xl + 0.3, y: 5.05, w: pw - 0.6, h: 0.6, fontSize: 11, color: K.mute, align: "center" });
  RT(s, [["0 / 353 ", { b: true, c: K.risk }], ["篇研究前墙 / 屏幕上的阵列", { b: true, c: K.dark }]], { x: xl + 0.3, y: 5.85, w: pw - 0.6, h: 0.5, fontSize: 16, align: "center", valign: "middle" });
  // 右：我们
  const xr = X0 + pw + 0.4;
  RR(s, xr, 1.9, pw, 4.75, K.oursLt);
  T(s, "我们：中屏贴前墙", { x: xr + 0.35, y: 2.05, w: pw - 0.7, h: 0.38, fontSize: 16, bold: true, color: K.ours });
  const sx = xr + 1.35, sw = pw - 2.7, sy = 2.95, sh = 1.75;
  R(s, sx - 0.12, sy - 0.12, sw + 0.24, sh + 0.24, "2B3A4A");
  R(s, sx, sy, sw, sh, "3E5C7E");
  T(s, "屏幕", { x: sx, y: sy, w: sw, h: sh, fontSize: 12, color: "8DA9C4", align: "center", valign: "middle" });
  // 顶部摄像头模组 + 环形
  const mx = sx + sw / 2;
  RR(s, mx - 0.42, sy - 0.5, 0.84, 0.4, "2B3A4A");
  glyph(s, mx, sy - 0.3, 0.13, 6, K.ours, { ringColor: K.ours, d: 0.07 });
  // 下边框线阵
  for (let k = 0; k < 6; k++) dot(s, sx + 0.35 + (k * (sw - 0.7)) / 5, sy + sh + 0.06, 0.07, "C9D6E3");
  L(s, mx + 0.45, sy - 0.3, mx + 0.85, sy - 0.3, K.ours, 1);
  T(s, "摄像头模组 · 6 麦环形", { x: mx + 0.9, y: sy - 0.45, w: 2.2, h: 0.3, fontSize: 10.5, bold: true, color: K.ours, valign: "middle" });
  T(s, "下边框 · 6 麦线阵", { x: sx, y: sy + sh + 0.16, w: sw, h: 0.26, fontSize: 10, color: K.mute, align: "center" });
  // 两根条
  T(s, "双讲拾音提升（仿真）", { x: xr + 0.35, y: 5.3, w: 3, h: 0.28, fontSize: 10.5, color: K.mute });
  [["模组环形", 7.0, K.ours], ["下边框线阵", 1.0, K.oursMid]].forEach(([n, v, c], k) => {
    const y = 5.62 + k * 0.45, x0 = xr + 1.65, mw = pw - 3.0;
    T(s, n, { x: xr + 0.35, y, w: 1.3, h: 0.36, fontSize: 11.5, bold: true, color: K.dark, valign: "middle" });
    R(s, x0, y + 0.05, (mw * v) / 7, 0.26, c);
    T(s, "+" + v.toFixed(1) + " dB", { x: x0 + (mw * v) / 7 + 0.1, y, w: 1.0, h: 0.36, fontSize: 13, bold: true, color: K.ours, valign: "middle" });
  });
}

// ═════════ 4 我们怎么做
{
  const s = body("03  我们该怎么做（数量 · 波束方向）", "摄像头模组放 6 麦环形，5 个固定波束按测向切换，与学术主线一致",
    "我们：120 个会议室房间仿真（麦克风误差 1 dB / 5°）；拾音 = 双讲时波束输出比单麦提高的信噪比；测向 = 误差 ≤ 10° 的比例（远端安静）；2 麦为下边框 6 cm 线阵，4 / 6 麦为模组环形（半径 5 cm）；计算量为估算。文献：IWAENC 2026 环形差分波束融合 + 测向（8 麦圆阵，仿真）；可连续转向阶数：arXiv 2602.23119（N 阶需 ≥ 2N+1 麦）");
  // 左：俯视图
  const lw = 6.9;
  RR(s, X0, 1.9, lw, 4.75, K.soft);
  T(s, "俯视图", { x: X0 + 0.3, y: 2.0, w: 2, h: 0.28, fontSize: 10, color: K.mute });
  const ox = X0 + lw / 2, oy = 2.55;
  L(s, X0 + 0.3, 2.35, X0 + lw - 0.3, 2.35, K.dark, 2.5);
  R(s, ox - 1.6, 2.36, 3.2, 0.1, "3E5C7E");
  T(s, "前墙 · 屏幕", { x: X0 + lw - 1.8, y: 2.05, w: 1.5, h: 0.26, fontSize: 9.5, color: K.mute, align: "right" });
  // 会议桌与人
  const tcx = ox, tcy = 4.95;
  RR(s, tcx - 0.85, 3.85, 1.7, 2.35, "FFFFFF", { line: { color: K.hair, width: 1 }, rectRadius: 0.2 });
  // 波束（朝房间 = 向下 270°）
  [210, 240, 270, 330].forEach((phi) => lobe(s, ox, oy, 2.4, phi, 12, K.classicLt, 55));
  lobe(s, ox, oy, 2.75, 300, 12, K.ours, 15);
  glyph(s, ox, oy, 0.13, 6, K.ours, { ringColor: K.ours, d: 0.07 });
  const ppl = [[-1.2, 4.25], [-1.2, 4.95], [-1.2, 5.65], [1.2, 4.25], [1.2, 5.65], [0, 6.42]];
  ppl.forEach(([dx, y]) => dot(s, tcx + dx, y, 0.28, K.faint));
  dot(s, tcx + 1.2, 4.95, 0.42, K.oursMid);
  dot(s, tcx + 1.2, 4.95, 0.28, K.ours);
  T(s, "发言人", { x: tcx + 1.5, y: 5.2, w: 0.9, h: 0.26, fontSize: 10.5, bold: true, color: K.ours });
  // 步骤标签
  RT(s, [["① ", { b: true, c: K.ours }], ["测向", { b: true }], ["  ② ", { b: true, c: K.ours }], ["从 5 个预设波束里选最近的", { b: true }]], { x: X0 + 0.3, y: 6.2, w: 3.6, h: 0.32, fontSize: 10.5 });
  // 右：麦数
  const xr = X0 + lw + 0.35, wr = W - X0 - xr;
  T(s, "麦克风数量", { x: xr, y: 1.9, w: wr, h: 0.35, fontSize: 15, bold: true, color: K.dark });
  T(s, "双讲拾音提升（dB，仿真）", { x: xr, y: 2.25, w: wr, h: 0.26, fontSize: 9.5, color: K.mute });
  const mrows = [
    [6, "6 麦", 7.0, "测向 80% · 可连续转向 2 阶 · 26 M 次/s", "推荐", K.ours],
    [4, "4 麦", 6.6, "测向 67% · 可连续转向 1 阶 · 16 M 次/s", "低成本", K.classic],
    [2, "2 麦", 0.1, "只能判断大致方向", "不够用", K.faint],
  ];
  mrows.forEach(([n, t, v, sub, tag, c], i) => {
    const y = 2.6 + i * 0.78;
    if (n === 2) { dot(s, xr + 0.2, y + 0.22, 0.09, c); dot(s, xr + 0.42, y + 0.22, 0.09, c); }
    else glyph(s, xr + 0.31, y + 0.22, 0.2, n, c, { d: 0.075 });
    T(s, t, { x: xr + 0.65, y, w: 0.7, h: 0.44, fontSize: 14, bold: true, color: n === 2 ? K.mute : K.dark, valign: "middle" });
    const bx = xr + 1.4, bmax = wr - 3.05;
    R(s, bx, y + 0.09, Math.max(0.04, (bmax * v) / 7), 0.26, c);
    T(s, (v >= 1 ? "+" : "+") + v.toFixed(1), { x: bx + Math.max(0.04, (bmax * v) / 7) + 0.08, y, w: 0.6, h: 0.44, fontSize: 13, bold: true, color: n === 2 ? K.mute : c, valign: "middle" });
    RR(s, xr + wr - 0.85, y + 0.08, 0.85, 0.28, n === 6 ? K.ours : (n === 4 ? K.pale : "EEF0F3"));
    T(s, tag, { x: xr + wr - 0.85, y: y + 0.08, w: 0.85, h: 0.28, fontSize: 10, bold: true, color: n === 6 ? "FFFFFF" : (n === 4 ? K.classic : K.mute), align: "center", valign: "middle" });
    T(s, sub, { x: xr + 0.65, y: y + 0.45, w: wr - 0.65, h: 0.28, fontSize: 9.5, color: K.mute });
  });
  L(s, xr, 4.98, xr + wr, 4.98, K.hair);
  T(s, "波束方向：固定还是可转向", { x: xr, y: 5.05, w: wr, h: 0.3, fontSize: 15, bold: true, color: K.dark });
  [["一组固定波束 + 测向选", "文献 SIR 5.4 → 18.4 dB", 1, K.ours, true],
   ["连续转向的差分波束", "6 麦最多 2 阶", 1, K.classic, false],
   ["神经网络可转向滤波", "算力约 500 倍", 3, K.risk, false]].forEach(([t, d, cost, c, ours], i) => {
    const y = 5.45 + i * 0.38;
    T(s, t, { x: xr, y, w: 2.05, h: 0.34, fontSize: 11, bold: ours, color: ours ? K.ours : K.dark, valign: "middle" });
    T(s, d, { x: xr + 2.05, y, w: 1.75, h: 0.34, fontSize: 9.5, color: K.mute, valign: "middle" });
    for (let k = 0; k < 3; k++) dot(s, xr + wr - 0.95 + k * 0.17, y + 0.17, 0.11, k < cost ? c : K.hair);
    if (ours) { RR(s, xr + wr - 0.42, y + 0.05, 0.42, 0.24, K.ours); T(s, "采用", { x: xr + wr - 0.42, y: y + 0.05, w: 0.42, h: 0.24, fontSize: 8.5, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); }
  });
  T(s, "算力", { x: xr + wr - 0.98, y: 5.22, w: 0.6, h: 0.22, fontSize: 8.5, color: K.mute });
}

// ═════════ 5 讨论与下一步
{
  const s = body("讨论", "三个问题想当面确定；接下来补两项文献没覆盖的仿真，再做一组对照",
    "唤醒扇区：ICASSP 2024 Sector-Based Interference Cancellation for Robust KWS（4 麦圆阵，仿真）；干扰 ≥ 90°：IWAENC 2026、SPL 2025 两篇固定波束组论文的测试条件");
  const cw = (CW - 0.5) / 2;
  const cols = [
    { h: "想确定的问题", icon: "MdForum", c: K.classic, bg: K.pale, items: [
      ["测向算法是否作为下一步调研重点？", "这次只看了阵列与波束"],
      ["唤醒时要不要多扇区波束各跑唤醒词？", "文献检出率 +24%，需与唤醒模块约定接口"],
      ["扬声器装在屏下还是两侧？", "决定环形半径取 4 cm 还是 5 cm"],
    ] },
    { h: "下一步仿真", icon: "MdScience", c: K.ours, bg: K.oursLt, items: [
      ["两人相隔 < 90°", "文献只测过干扰离目标 ≥ 90°；会议室常更近"],
      ["前墙反射", "学术界没有研究；把墙面反射写进波束与测向"],
      ["对照：6 麦环形差分（1–2 阶）", "加按输出功率选波束，与现方案比较"],
    ] },
  ];
  for (let j = 0; j < 2; j++) {
    const c = cols[j], x = X0 + j * (cw + 0.5), y0 = 1.95;
    RR(s, x, y0, cw, 4.7, c.bg);
    await icCircle(s, c.icon, c.c, x + 0.6, y0 + 0.55, 0.62);
    T(s, c.h, { x: x + 1.1, y: y0 + 0.33, w: cw - 1.3, h: 0.45, fontSize: 18, bold: true, color: K.dark, valign: "middle" });
    c.items.forEach(([t, d], i) => {
      const y = y0 + 1.3 + i * 1.1;
      T(s, String(i + 1), { x: x + 0.4, y, w: 0.45, h: 0.5, fontSize: 26, bold: true, color: c.c });
      T(s, t, { x: x + 0.95, y: y + 0.03, w: cw - 1.2, h: 0.38, fontSize: 15, bold: true, color: K.dark });
      T(s, d, { x: x + 0.95, y: y + 0.45, w: cw - 1.2, h: 0.32, fontSize: 11.5, color: K.mute });
    });
  }
}

// ═════════ 6 附录：论文与数字
{
  const s = body("附录", "主要论文、条件与关键数字",
    "统计口径：9 个会议 / 期刊 2024–2026 年全部 22083 篇 → 关键词初筛 + 逐篇看摘要得 353 篇相关论文 → 精读 34 篇；归类经第二遍规则复核，“经典 / 含神经网络”两分一致 86%。完整笔记与逐篇清单见同目录《学术界_麦克风阵列与波束主流方法》");
  table(s, [
    ["问题", "论文", "条件", "关键数字"],
    ["方法", "CHiME-8 / NOTSOFAR-1 总结（CSL 2025）", "会议转写评测，前三名系统", "前端都以 GSS（说话人引导的 MVDR）为核心"],
    ["摆放", "EUSIPCO 2018 反射面前的波束", "8 麦，墙前 12 / 20 cm，混响 0.7 s，实测", "建模墙面反射后指向性 +0.5–1.5 dB"],
    ["麦数", "arXiv 2602.23119 环形差分阵", "均匀圆阵差分波束", "连续转向 N 阶需 ≥ 2N+1 麦"],
    ["麦数", "Interspeech 2026 Spatial-Magnifier", "6 麦孔径 20 cm，输入 SNR −10–5 dB，仿真", "2 / 3 / 6 麦 SI-SDR 3.1 / 5.4 / 9.5 dB"],
    ["麦数", "ICASSP 2025 CDUNet", "双麦 3 cm，SNR 0 dB，一个干扰人", "PESQ 不处理 2.08、延迟求和 2.09"],
    ["方向", "IWAENC 2026 环形差分波束融合 + 测向", "8 麦圆阵半径 2 cm，混响 0.3 s，两个干扰人，仿真", "SIR 5.4 → 18.4 dB，PESQ 1.75 → 2.24"],
    ["方向", "ICASSP 2024 扇区干扰抵消 + 唤醒词", "4 麦圆阵半径 2.05 cm，3 个扇区，仿真", "唤醒检出率 +24%（单波束 +9%）"],
    ["方向", "SPL 2026 圆阵 LCMV 转向限制", "8 麦圆阵半径 3 cm，两个置零方向", "1 kHz 主瓣偏离目标，需主瓣约束"],
    ["算力", "JASA 2026 神经方向滤波 NDF", "4 麦，直径 3 cm", "14.1 G 次乘加 / s（约为我们 500 倍）"],
  ], X0, 1.95, [0.75, 3.75, 4.1, 3.33], 0.45, 10);
}

  // 保存，并把所有语言标签统一为 zh-CN
  const buf = await p.write({ outputType: "nodebuffer" });
  const JSZip = require("jszip");
  const z = await JSZip.loadAsync(buf);
  for (const n of Object.keys(z.files)) {
    if (!/\.xml$/.test(n)) continue;
    let x = (await z.file(n).async("string")).replace(/lang="en-US"/g, 'lang="zh-CN"');
    if (/^ppt\/charts\/chart\d+\.xml$/.test(n)) x = x.replace(/typeface="Arial"/g, 'typeface="Microsoft YaHei"');
    z.file(n, x);
  }
  require("fs").writeFileSync(OUT, await z.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("saved " + OUT);
})();
