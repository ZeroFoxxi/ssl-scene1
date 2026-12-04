// 会议中屏麦克风阵列：学术界主流方法与我们的做法（mentor 12-03：主流方法是哪些、怎么摆放、我们该怎么做；PPT 少字多图）。
// 数字来源：01_场景一_摄像头声源定位/竞品调研/学术界_麦克风阵列与波束主流方法.md（第 6 节统计、第 7 节全文精读）
//   与 01_场景一_摄像头声源定位/方案选型/会议中屏麦克风阵列与波束.pptx（我们的房间仿真）。
// 颜色含义：经典方法 深蓝 134074；含神经网络 青绿 2A9D8F；我们的仿真 橙 E07B39；文献 灰 8C96A3；风险 红 C0392B。
// 运行：node _build/build_academic_deck.js
const path = require("path");
const fs = require("fs");
const S = require("./deck_style")("会议中屏麦克风阵列：学术界主流方法");
const { p, C, T, cell, bold, ctr, table, newSlide, key, para, hbars, save } = S;
const REPO = path.join(__dirname, "..");
const OUT = path.join(process.env.OUT_DIR || path.join(REPO, "01_场景一_摄像头声源定位", "竞品调研"), "会议中屏麦克风阵列_学术界主流方法.pptx");
const AB = (n) => path.join(REPO, "figures", "array_bf", n);
const pngRatio = (f) => { const b = fs.readFileSync(f); return b.readUInt32BE(20) / b.readUInt32BE(16); };
const img = (s, f, x, y, w) => s.addImage({ path: f, x, y, w, h: w * pngRatio(f) });
const icon = (s, name, x, y, w) => s.addImage({ path: AB(`icon_${name}.png`), x, y, w, h: w });
const K = { classic: "134074", neural: "2A9D8F", neuralLt: "7CC6BC", ours: "E07B39", lit: "8C96A3", red: "C0392B", pale: "EAF2F8", white: "FFFFFF" };
const NOTE_SRC = "来源与推导见笔记《学术界_麦克风阵列与波束主流方法.md》（同目录）";

// 圆角卡片
function card(s, x, y, w, h, o) {
  o = o || {};
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || K.white }, line: { color: o.line || "D9D9D9", width: o.lw || 0.75 } });
}
// 小标签（文献 / 我们仿真 / 判断）
function chip(s, text, x, y, color, w) {
  w = w || 0.95;
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.26, rectRadius: 0.06, fill: { color }, line: { type: "none" } });
  T(s, text, { x, y, w, h: 0.26, fontSize: 9.5, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
}
// 圆形编号
function num(s, n, x, y, color, d) {
  d = d || 0.42;
  s.addShape(p.shapes.OVAL, { x, y, w: d, h: d, fill: { color: color || C.navy }, line: { type: "none" } });
  T(s, String(n), { x, y, w: d, h: d, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
}
// 带强调数字的一行：[{text, b?, c?}]
const runs = (arr, o) => arr.map((r, i) => ({ text: r.text, options: Object.assign({ bold: !!r.b, color: r.c || C.ink, breakLine: !!r.br && i < arr.length - 1 }, o || {}) }));
function rich(s, arr, x, y, w, h, o) {
  s.addText(runs(arr), Object.assign({ x, y, w, h, fontFace: S.F, lang: "zh-CN", fontSize: 12, color: C.ink, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 4 }, o || {}));
}

// ───────── 1 封面
{
  const s = p.addSlide({ masterName: "COVER" });
  T(s, "会议中屏麦克风阵列：学术界主流方法", { x: 0.9, y: 2.1, w: 11.5, h: 0.8, fontSize: 32, bold: true, color: C.navy, valign: "middle" });
  T(s, "主流方法是哪些 · 学术界怎么摆放 · 我们该怎么做（2 / 4 / 6 麦，结合波束方向）", { x: 0.9, y: 2.95, w: 11.5, h: 0.5, fontSize: 17, color: C.gray, valign: "middle" });
  s.addShape(p.shapes.LINE, { x: 0.9, y: 3.65, w: 11.5, h: 0, line: { color: C.navy, width: 1 } });
  T(s, "2026 年 12 月", { x: 0.9, y: 3.8, w: 4, h: 0.4, fontSize: 13, color: C.light, valign: "middle" });
  ["tv_134074", "videocam_134074", "mic_2A9D8F", "record_voice_over_134074"].forEach((n, i) => icon(s, n, 0.9 + i * 0.75, 4.7, 0.5));
}

// ───────── 2 一页结论
{
  const s = newSlide("结论：主流方法、怎么摆、我们怎么做",
    "文献：2024–2026 年 9 个会议 / 期刊全量统计 + 34 篇核心论文全文；我们：房间仿真（120 个会议室，含麦克风误差），见《会议中屏麦克风阵列与波束》");
  key(s, "我们的方案与学术主流一致；“中屏上怎么摆”学术界没有现成答案，靠我们的仿真；还差两项验证");
  const cols = [
    { n: 1, q: "主流方法是哪些", ic: "record_voice_over_134074", lines: [
      [{ text: "论文数量：", b: true }, { text: "含神经网络约 " }, { text: "六成", b: true, c: K.neural }, { text: "，经典约 " }, { text: "四成", b: true, c: K.classic }],
      [{ text: "落地与会议：", b: true }, { text: "会议阵列构型研究、会议评测（CHiME-8 前三名）的前端仍是" }, { text: "经典波束", b: true, c: K.classic }],
      [{ text: "波束方向：", b: true }, { text: "“一组固定波束 + 测向选择”是 2025–2026 年仍在发的主线" }],
    ] },
    { n: 2, q: "学术界怎么摆放", ic: "tv_134074", lines: [
      [{ text: "会议数据集：", b: true }, { text: "都是" }, { text: "桌面中央 6–8 麦小圆阵", b: true }, { text: "，人围坐" }],
      [{ text: "前墙 / 屏幕：", b: true }, { text: "353 篇相关论文中" }, { text: "没有一篇", b: true, c: K.red }, { text: "专门研究" }],
      [{ text: "唯一靠墙实测：", b: true }, { text: "把墙面反射建进模型，指向性 " }, { text: "+0.5–1.5 dB", b: true }],
    ] },
    { n: 3, q: "我们该怎么做", ic: "videocam_134074", lines: [
      [{ text: "方案：", b: true }, { text: "摄像头模组 " }, { text: "6 麦环形 + 5 个预设波束", b: true, c: K.ours }, { text: "按测向切换（与主流一致）" }],
      [{ text: "麦数：", b: true }, { text: "6 麦为主、4 麦做低成本版；2 麦经典波束几乎没有增益" }],
      [{ text: "待补：", b: true }, { text: "两人相隔 <90°", b: true, c: K.red }, { text: "、" }, { text: "前墙反射", b: true, c: K.red }, { text: " 两项仿真" }],
    ] },
  ];
  cols.forEach((c, i) => {
    const x = 0.6 + i * 4.11, y = 1.75, w = 3.91, h = 4.15;
    card(s, x, y, w, h);
    num(s, c.n, x + 0.2, y + 0.22, C.navy);
    T(s, c.q, { x: x + 0.75, y: y + 0.2, w: w - 1.5, h: 0.46, fontSize: 16, bold: true, color: C.navy, valign: "middle" });
    icon(s, c.ic, x + w - 0.68, y + 0.2, 0.46);
    s.addShape(p.shapes.LINE, { x: x + 0.2, y: y + 0.85, w: w - 0.4, h: 0, line: { color: "E3E3E3", width: 0.75 } });
    c.lines.forEach((ln, j) => rich(s, ln, x + 0.25, y + 1.0 + j * 1.02, w - 0.5, 0.95, { fontSize: 12.5 }));
  });
  // 底部：研究范围一句
  s.addShape(p.shapes.RECTANGLE, { x: 0.6, y: 6.08, w: 12.13, h: 0.58, fill: { color: K.pale }, line: { type: "none" } });
  rich(s, [{ text: "怎么查的：", b: true, c: C.navy }, { text: "9 个会议 / 期刊 2024–2026 年全部 " }, { text: "22083", b: true }, { text: " 篇 → 阵列 / 波束相关 " }, { text: "353", b: true },
    { text: " 篇 → 核心 " }, { text: "73", b: true }, { text: " 篇 → 全文精读 " }, { text: "34", b: true }, { text: " 篇；结论逐条对照我们的房间仿真（第 3 页）" }],
    0.8, 6.08, 11.8, 0.58, { valign: "middle", fontSize: 12.5 });
}

// ───────── 3 研究范围（漏斗）
{
  const s = newSlide("研究范围：怎么查的",
    "9 个会议 / 期刊：ICASSP、Interspeech、WASPAA、IWAENC、EUSIPCO、TASLP、SPL、JASA、JASA Express Letters；EUSIPCO 2026 论文集尚未收录；篇数核对与筛选规则见附录 A");
  key(s, "全量筛查而不是抽样：近三年 22083 篇 → 精读 34 篇核心论文，每个数字都有出处");
  const F = [
    ["22083", "9 个会议 / 期刊 2024–2026 年全部论文", 1.0, "B7C7D8"],
    ["353", "与麦克风阵列 / 波束相关（逐篇看摘要）", 0.82, "8DA9C4"],
    ["160", "与形态、麦数、摆放、波束方向相关", 0.64, "5B8DB8"],
    ["73", "人工挑出的核心论文", 0.47, "2E5C8A"],
    ["34", "全文精读（另浏览 11 篇）", 0.32, K.classic],
  ];
  const cx = 2.75, W0 = 4.4, y0 = 1.8, rh = 0.78;
  F.forEach(([n, t, f, col], i) => {
    const w = W0 * f, y = y0 + i * (rh + 0.1);
    s.addShape(p.shapes.RECTANGLE, { x: cx - w / 2, y, w, h: rh, fill: { color: col }, line: { type: "none" } });
    T(s, n, { x: cx - w / 2, y, w, h: rh, fontSize: 22, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    T(s, t, { x: cx + W0 / 2 + 0.15, y, w: 3.6, h: rh, fontSize: 12, color: C.ink, valign: "middle" });
  });
  // 右：怎么保证可靠
  const R = [
    ["全量，不只看 arXiv", "官方目录 + 两个文献库逐会核对；只看 arXiv 时经典方法只占 21%，全量是 40%，会明显高估神经网络"],
    ["归类做了独立复核", "按固定规则自动再归一遍，“经典 / 含神经网络”两分一致 86%；不一致的 89 篇逐条复查"],
    ["全文尽量拿全", "arXiv、作者主页、大学仓库取得全文；5 篇闭源论文用学校账号下载；未读的 28 篇核心论文按摘要都是差分 / 超指向设计推导"],
  ];
  const xr = 9.0;
  card(s, xr - 0.15, 1.75, 3.88, 4.55, { fill: "FFFFFF" });
  T(s, "怎么保证可靠", { x: xr, y: 1.85, w: 3.6, h: 0.4, fontSize: 14, bold: true, color: C.navy, valign: "middle" });
  R.forEach(([h, d], i) => {
    const y = 2.35 + i * 1.3;
    num(s, i + 1, xr, y + 0.02, K.classic, 0.34);
    T(s, h, { x: xr + 0.45, y, w: 3.1, h: 0.36, fontSize: 12.5, bold: true, valign: "middle" });
    T(s, d, { x: xr + 0.45, y: y + 0.38, w: 3.15, h: 0.9, fontSize: 10.5, color: C.gray });
  });
}

// ───────── 4 主流方法
{
  const s = newSlide("主流方法是哪些",
    "353 篇按主方法各归一类；括号内为有争议论文改归另一类后的范围；会议评测：NOTSOFAR-1 / CHiME-8 总结（Computer Speech & Language 2025）；归类复核见附录 A");
  key(s, "论文数量上神经网络约六成；但面向会议的阵列构型研究和会议评测的前端，仍以经典波束为主");
  const items = [
    { name: "经典自适应 / 盲分离（MVDR、GSS 等）", value: 85, label: "85 篇（73–97）", color: K.classic },
    { name: "固定 / 差分 / 区域波束设计", value: 56, label: "56 篇（43–64）", color: K.classic },
    { name: "全神经多通道（网络直接出语音）", value: 73, label: "73 篇（65–75）", color: K.neural },
    { name: "方向可控的神经空间滤波", value: 49, label: "49 篇（49–55）", color: K.neural },
    { name: "神经网络 + 线性波束", value: 45, label: "45 篇（37–55）", color: K.neural },
    { name: "与阵列几何无关 / 分布式", value: 45, label: "45 篇（43–49）", color: K.neuralLt },
  ];
  T(s, "2024–2026 年 353 篇相关论文，按方法分类", { x: 0.6, y: 1.72, w: 7.2, h: 0.32, fontSize: 12, bold: true, color: C.gray });
  hbars(s, items, 0.6, 2.1, 7.3, 0.52, { nameW: 3.4, labW: 1.4, vmax: 95, fs: 11 });
  // 图例
  [["经典 141 篇（40%）", K.classic], ["含神经网络 212 篇（60%）", K.neural]].forEach(([t, c], i) => {
    s.addShape(p.shapes.RECTANGLE, { x: 4.0 + i * 2.15, y: 5.38, w: 0.18, h: 0.18, fill: { color: c }, line: { type: "none" } });
    T(s, t, { x: 4.24 + i * 2.15, y: 5.3, w: 1.95, h: 0.34, fontSize: 10.5, valign: "middle" });
  });
  T(s, "三年里含神经网络的占比：61% → 60% → 65%，增长缓慢", { x: 0.6, y: 5.75, w: 7.2, h: 0.3, fontSize: 10.5, color: C.gray });
  // 右：但是
  const xr = 8.25;
  card(s, xr, 1.72, 4.48, 4.75);
  T(s, "但和我们相关的部分仍是经典方法", { x: xr + 0.2, y: 1.82, w: 4.1, h: 0.4, fontSize: 13.5, bold: true, color: C.navy, valign: "middle" });
  const pts = [
    [{ text: "会议阵列构型", b: true }, { text: "（同心圆阵、稀疏圆阵、区域波束）基本都是" }, { text: "经典固定波束设计", b: true, c: K.classic }],
    [{ text: "会议评测", b: true }, { text: "（NOTSOFAR-1 / CHiME-8）前三名的前端都是 " }, { text: "GSS", b: true, c: K.classic }, { text: "：先分段谁在说话，再按人做 MVDR" }],
    [{ text: "神经网络增长最快的", b: true }, { text: "是“输入目标方向就能转向”的空间滤波，但计算量是我们阶段一的约 " }, { text: "500 倍", b: true, c: K.red }],
  ];
  pts.forEach((ln, i) => {
    s.addShape(p.shapes.OVAL, { x: xr + 0.25, y: 2.42 + i * 1.08 + 0.08, w: 0.14, h: 0.14, fill: { color: i < 2 ? K.classic : K.neural }, line: { type: "none" } });
    rich(s, ln, xr + 0.5, 2.38 + i * 1.08, 3.85, 1.0, { fontSize: 11.5 });
  });
  s.addShape(p.shapes.RECTANGLE, { x: xr + 0.2, y: 5.62, w: 4.08, h: 0.72, fill: { color: K.pale }, line: { type: "none" } });
  rich(s, [{ text: "修正上次的说法：", b: true, c: C.navy }, { text: "“学术主流基本是神经网络”只对论文数量成立；落到会议设备，主流仍是经典波束 + 神经网络辅助" }],
    xr + 0.3, 5.62, 3.9, 0.72, { fontSize: 10.5, valign: "middle" });
}

// ───────── 5 学术界怎么摆放
{
  const s = newSlide("学术界怎么摆放",
    "数据集：AMI、LibriCSS、DiPCo、NOTSOFAR-1、DICIT（LOCATA 文档）；靠墙实测：EUSIPCO 2018《Acoustic Beamforming in Front of a Reflective Plane》（8 麦，墙前 12 / 20 cm，混响 0.7 s）；我们：房间仿真 120 个会议室");
  key(s, "学术界几乎只研究桌面中央的圆阵；中屏贴着前墙怎么摆，没有现成答案，要靠我们的仿真");
  img(s, AB("fig_academic_arrays.png"), 0.6, 1.7, 12.1);
  // 下方三块：学术事实 / 我们仿真
  const y = 5.25, h = 1.5;
  const blocks = [
    { tag: "文献", col: K.lit, x: 0.6, w: 3.95, lines: [[{ text: "353 篇中 41 篇提到会议，" }, { text: "0 篇", b: true, c: K.red }, { text: "研究前墙 / 屏幕上的阵列摆放" }]] },
    { tag: "文献", col: K.lit, x: 4.69, w: 3.95, lines: [[{ text: "阵列贴墙时，墙面反射与直达声一样强；把反射写进模型、现场标定后，指向性 " }, { text: "+0.5–1.5 dB", b: true }, { text: "（实测）" }]] },
    { tag: "我们仿真", col: K.ours, x: 8.78, w: 3.95, lines: [[{ text: "摄像头模组 6 麦环形双讲拾音 " }, { text: "+7.0 dB", b: true, c: K.ours }, { text: "，下边框线阵 +1.0 dB；贴墙的 4 麦小环把前墙反射当成另一个声源" }]] },
  ];
  blocks.forEach((b) => {
    card(s, b.x, y, b.w, h);
    chip(s, b.tag, b.x + 0.15, y + 0.13, b.col, b.tag.length > 2 ? 1.05 : 0.7);
    rich(s, b.lines[0], b.x + 0.2, y + 0.5, b.w - 0.4, h - 0.55, { fontSize: 11.5 });
  });
}

// ───────── 6 2 / 4 / 6 麦（形态与聚焦）
{
  const s = newSlide("2 / 4 / 6 麦：形态与聚焦",
    "文献：2N+1 规则 arXiv 2602.23119；双麦 3 cm ICASSP 2025 CDUNet（输入 SNR 0 dB、一个干扰人）；Spatial-Magnifier Interspeech 2026（6 麦孔径 20 cm，输入 SNR −10–5 dB）；我们：房间仿真 120 个会议室，双讲、麦克风误差 1 dB / 5°");
  key(s, "麦数决定能做几阶、能不能连续转向；波束宽窄主要看孔径。2 麦经典波束几乎没有增益");
  const cols = [
    { m: 2, head: "2 麦", form: "线 / 端射", order: "只能 0–1 阶，经典波束不聚焦",
      lit: [{ text: "双麦 3 cm：PESQ 不处理 2.08，延迟求和 2.09；要靠神经网络才到 " }, { text: "2.50", b: true }],
      ours: [{ text: "波束提升 " }, { text: "≤0.9 dB", b: true, c: K.ours }, { text: "，只能判断大致方向" }], col: K.lit },
    { m: 4, head: "4 麦", form: "小环 / 线阵（波束较宽）", order: "环形可连续转向的最高 1 阶（心形）",
      lit: [{ text: "4 麦小圆阵（半径 2 cm）分 3 个扇区各跑唤醒词，检出率 " }, { text: "+24%", b: true }],
      ours: [{ text: "小环双讲 " }, { text: "+6.6 dB", b: true, c: K.ours }, { text: "；测向 67%，偏弱" }], col: "5B8DB8" },
    { m: 6, head: "6 麦", form: "环形（聚焦中等）", order: "环形可连续转向的最高 2 阶",
      lit: [{ text: "噪声大时 2 → 6 麦：SI-SDR " }, { text: "3.1 → 9.5 dB", b: true }, { text: "；噪声小时 2–8 麦几乎一样" }],
      ours: [{ text: "环形双讲 " }, { text: "+7.0 dB", b: true, c: K.ours }, { text: "；测向 80%" }], col: K.classic },
  ];
  cols.forEach((c, i) => {
    const x = 0.6 + i * 4.11, y = 1.72, w = 3.91, h = 4.95;
    card(s, x, y, w, h);
    s.addShape(p.shapes.RECTANGLE, { x, y, w, h: 0.62, fill: { color: c.col }, line: { type: "none" } });
    T(s, c.head, { x: x + 0.2, y, w: 1.2, h: 0.62, fontSize: 20, bold: true, color: "FFFFFF", valign: "middle" });
    // 麦克风点阵示意
    const r = 0.22, cx = x + w - 0.75, cy = y + 0.31;
    for (let k = 0; k < c.m; k++) {
      const a = (2 * Math.PI * k) / c.m + Math.PI / 2;
      const px = c.m === 2 ? cx + (k ? 0.16 : -0.16) : cx + r * Math.cos(a), py = c.m === 2 ? cy : cy - r * Math.sin(a);
      s.addShape(p.shapes.OVAL, { x: px - 0.05, y: py - 0.05, w: 0.1, h: 0.1, fill: { color: "FFFFFF" }, line: { type: "none" } });
    }
    const rows = [["形态", c.form], ["能做到", c.order]];
    rows.forEach(([k2, v], j) => {
      T(s, k2, { x: x + 0.2, y: y + 0.78 + j * 0.62, w: 0.8, h: 0.5, fontSize: 11, bold: true, color: C.gray, valign: "middle" });
      T(s, v, { x: x + 1.0, y: y + 0.78 + j * 0.62, w: w - 1.2, h: 0.5, fontSize: 12, valign: "middle" });
    });
    s.addShape(p.shapes.LINE, { x: x + 0.2, y: y + 2.1, w: w - 0.4, h: 0, line: { color: "E3E3E3", width: 0.75 } });
    chip(s, "文献", x + 0.2, y + 2.25, K.lit, 0.7);
    rich(s, c.lit, x + 0.2, y + 2.6, w - 0.4, 1.0, { fontSize: 11.5 });
    chip(s, "我们仿真", x + 0.2, y + 3.62, K.ours, 1.05);
    rich(s, c.ours, x + 0.2, y + 3.97, w - 0.4, 0.9, { fontSize: 11.5 });
  });
  s.addNotes("圆阵连续转向的 N 阶差分波束至少要 2N+1 个麦（arXiv 2602.23119）：4 麦 N≤1，6 麦 N≤2。双麦 CDUNet：间距 3 cm、74.4 k 参数，广义旁瓣对消 2.12。Spatial-Magnifier：同一网络只改麦数，2 / 3 / 6 麦 3.1 / 5.4 / 9.5 dB。UniArray（SPL 2025）：同一 8 麦圆阵取子集、输入 SNR 10–20 dB 两人分离，8 / 6 / 4 / 2 麦 13.76 / 13.76 / 13.75 / 13.50 dB。唤醒词扇区：ICASSP 2024 Fraunhofer，4 麦圆阵半径 2.05 cm。");
}

// ───────── 7 波束方向
{
  const s = newSlide("波束方向：固定还是可转向",
    "IWAENC 2026《Circular Differential Beamformer Fusion with Target DOA Estimation》：8 麦圆阵半径 2 cm，8×6×3 m，混响 0.3 s，两个干扰人（相对目标 90°–180° 移动 + 210° 固定），仿真；计算量：NDF（JASA 2026）14.1 G 次乘加/s vs 我们阶段一 26 M 次/s（估算）");
  key(s, "学术界三种转法里，“一组固定波束 + 测向选择”最省算力、效果够；我们用的就是这种");
  // 左：三种做法
  const W3 = [
    ["一组固定波束里选", "事先算好几个朝向，按测向或输出功率选一个", "计算量小；1991 年会议系统起一直在用，2025–2026 年仍在发", K.classic, true],
    ["连续转向的差分波束", "环形阵改权重，波束可指向任意角度", "阶数受麦数限制：6 麦最多 2 阶", K.classic, false],
    ["神经网络可转向滤波", "输入目标方向，网络直接输出该方向的语音", "效果最好，但约为我们阶段一的 500 倍算力", K.neural, false],
  ];
  W3.forEach(([h, d, e, col, ours], i) => {
    const y = 1.75 + i * 1.18;
    card(s, 0.6, y, 5.6, 1.06, { line: ours ? K.ours : "D9D9D9", lw: ours ? 1.75 : 0.75 });
    s.addShape(p.shapes.RECTANGLE, { x: 0.6, y, w: 0.12, h: 1.06, fill: { color: col }, line: { type: "none" } });
    T(s, h, { x: 0.9, y: y + 0.08, w: 3.6, h: 0.34, fontSize: 13, bold: true, valign: "middle" });
    if (ours) chip(s, "我们用的", 4.95, y + 0.1, K.ours, 1.05);
    T(s, d, { x: 0.9, y: y + 0.42, w: 5.1, h: 0.3, fontSize: 10.5, color: C.gray });
    T(s, e, { x: 0.9, y: y + 0.7, w: 5.1, h: 0.3, fontSize: 10.5 });
  });
  // 右：图——固定波束组的效果
  T(s, "固定波束组的效果（8 麦圆阵，信干比 SIR，dB）", { x: 6.6, y: 1.72, w: 6.1, h: 0.32, fontSize: 12, bold: true, color: C.gray });
  hbars(s, [
    { name: "不处理", value: 5.36, label: "5.4", color: "BFBFBF" },
    { name: "单个固定波束（三选一）", value: 12.4, label: "9.8–14.9", color: "8DA9C4" },
    { name: "按测向 + 输出功率选", value: 18.39, label: "18.4（PESQ 1.75 → 2.24）", color: K.classic },
  ], 6.6, 2.1, 6.1, 0.55, { nameW: 2.3, labW: 2.0, vmax: 20, fs: 11 });
  T(s, "测向误差 3.6° 时与用真实方向几乎一样（PESQ 2.24 vs 2.25）", { x: 6.6, y: 3.82, w: 6.1, h: 0.3, fontSize: 10.5, color: C.gray });
  // 风险
  card(s, 0.6, 5.42, 12.13, 1.3, { fill: "FFF6F2", line: "F2C5B3" });
  T(s, "文献没覆盖、要注意的", { x: 0.8, y: 5.5, w: 4, h: 0.32, fontSize: 12.5, bold: true, color: K.red, valign: "middle" });
  const risks = [
    [{ text: "干扰都离目标 ≥90°；", b: true }, { text: "会议室发言人都在屏前，常相隔不到 90°，没人测过" }],
    [{ text: "小圆阵对扬声器方向置零，", b: true }, { text: "1 kHz 附近主瓣会偏离目标，要加主瓣约束" }],
    [{ text: "测向误差 3° → 14°，", b: true }, { text: "神经空间滤波的增益 3.5 → 2.7 dB：定位与波束要一起调" }],
  ];
  risks.forEach((ln, i) => rich(s, ln, 0.8 + i * 4.0, 5.88, 3.8, 0.8, { fontSize: 10.5 }));
}

// ───────── 8 我们怎么做 + 待讨论
{
  const s = newSlide("我们该怎么做、要讨论的问题", NOTE_SRC + "；我们的数字见《会议中屏麦克风阵列与波束》第 8–11 页");
  key(s, "方案保持不变（与主流一致）；下一步补两项仿真，有三个问题请 mentor 定");
  const rows = [
    [bold("问题"), bold("学术界主流"), bold("我们的做法"), bold("结论")],
    [bold("形态"), cell("小阵列：超指向 + 白噪声增益约束、环形差分"), cell("6 麦水平环形 + 稳健超指向"), cell("一致", { color: K.neural, bold: true })],
    [bold("麦数"), cell("麦数定阶数和稳健性，孔径定宽窄"), cell("6 麦为主，4 麦低成本版"), cell("一致；2 / 4 / 6 的直接对比主要靠我们仿真")],
    [bold("摆放"), cell("桌面中央圆阵；前墙 / 屏幕没有专门研究"), cell("摄像头模组（仿真选出）"), cell("学术界无答案，补前墙反射仿真", { color: K.red })],
    [bold("方向"), cell("一组固定波束 + 测向选择；神经网络可转向是前沿"), cell("5 个预设波束按测向切换；阶段二稳健 MVDR"), cell("一致；神经网络列为后续")],
  ];
  table(s, rows, 0.6, 1.72, [1.0, 4.1, 3.6, 3.43], [0.4, 0.5, 0.5, 0.5, 0.5]);
  // 下一步 & 待讨论
  card(s, 0.6, 4.4, 5.95, 2.3);
  T(s, "下一步（仿真）", { x: 0.8, y: 4.5, w: 4, h: 0.34, fontSize: 13.5, bold: true, color: K.ours, valign: "middle" });
  para(s, ["两人相隔 <90°：固定波束组还能不能压住另一个人", "前墙反射：把墙面镜像写进波束 / 测向，看模组贴墙时能补回多少",
    "对照：6 麦环形差分（1–2 阶）+ 按输出功率选波束"], 0.8, 4.92, 5.6, 1.7, { fontSize: 11.5 });
  card(s, 6.78, 4.4, 5.95, 2.3);
  T(s, "请 mentor 定", { x: 6.98, y: 4.5, w: 4, h: 0.34, fontSize: 13.5, bold: true, color: C.navy, valign: "middle" });
  para(s, ["“深入研究”是否也包括测向算法？（按 12-01 的顺序，本次只做阵列与波束）",
    "唤醒阶段用多个扇区波束各跑唤醒词（检出率 +24% vs 单波束 +9%），要不要和唤醒模块对接口？",
    "扬声器装在屏下还是两侧？（决定环形半径 4 / 5 cm）"], 6.98, 4.92, 5.6, 1.7, { fontSize: 11.5 });
}

// ───────── 附录 A 统计口径
{
  const s = newSlide("附录 A　论文统计怎么做的", "OpenAlex、Crossref、ISCA 官方目录；ICASSP 2024 官方录用 2826 篇，本统计收到 2712 篇（96%）；完整清单见同目录 CSV");
  key(s, "9 个会议 / 期刊 2024–2026 全量，关键词初筛 + 逐篇看摘要，归类做独立复核");
  const rows = [
    [bold("会议 / 期刊"), ctr("2024", { bold: true }), ctr("2025", { bold: true }), ctr("2026", { bold: true })],
    [cell("ICASSP"), ctr("31 / 2712"), ctr("25 / 3312"), ctr("32 / 4589")],
    [cell("Interspeech"), ctr("18 / 1065"), ctr("19 / 1179"), ctr("23 / 1364")],
    [cell("WASPAA（单数年）"), ctr("—"), ctr("8 / 101"), ctr("—")],
    [cell("IWAENC（双数年）"), ctr("23 / 103"), ctr("—"), ctr("30 / 126")],
    [cell("EUSIPCO"), ctr("10 / 559"), ctr("11 / 559"), ctr("未收录")],
    [cell("IEEE/ACM TASLP"), ctr("33 / 430"), ctr("26 / 399"), ctr("19 / 358")],
    [cell("IEEE SPL"), ctr("5 / 763"), ctr("13 / 890"), ctr("11 / 847")],
    [cell("JASA"), ctr("3 / 678"), ctr("3 / 793"), ctr("8 / 784")],
    [cell("JASA Express Letters"), ctr("2 / 137"), ctr("0 / 161"), ctr("0 / 174")],
  ];
  table(s, rows, 0.6, 1.72, [2.4, 1.45, 1.45, 1.45], 0.4);
  T(s, "相关篇数 / 总篇数", { x: 0.6, y: 5.8, w: 4, h: 0.3, fontSize: 10, color: C.gray });
  para(s, [
    "筛选：标题 + 摘要宽关键词初筛 1046 篇 → 逐篇看摘要保留 336 篇 → 去掉“必须出现声学词”条件补查，找回 17 篇 → 共 353 篇",
    "排除：只测向、识别与说话人日志后端、Ambisonics 编码、主动降噪、回声消除、扬声器阵列、水声与超声",
    "归类：每篇按主方法归一类；43 篇有争议的同时记“可能的另一类”，第 4 页括号即改归后的范围",
    "复核：固定关键词规则自动再归一遍，六类一致 71%（κ = 0.64），“经典 / 含神经网络”两分一致 86%；不一致的 89 篇逐条复查",
    "只看 arXiv 的偏差：353 篇中 151 篇在 arXiv；固定波束 56 篇中只有 5 篇在 arXiv，只看 arXiv 时经典约 21%（全量 40%）",
  ], 7.6, 1.72, 5.13, 4.9, { fontSize: 11 });
}

// ───────── 附录 B 精读论文的关键数字
{
  const s = newSlide("附录 B　精读论文的关键数字", "均为论文中的仿真或实测结果，条件见第 3 列；全部出处见笔记第 7 节");
  key(s, "每条结论对应的论文与数字");
  const rows = [
    [bold("问题"), bold("论文"), bold("条件"), bold("关键数字")],
    [cell("麦数"), cell("Interspeech 2026 Spatial-Magnifier"), cell("6 麦孔径 20 cm，输入 SNR −10–5 dB，仿真"), cell("2 / 3 / 6 麦 SI-SDR 3.1 / 5.4 / 9.5 dB")],
    [cell("麦数"), cell("SPL 2025 UniArray"), cell("8 麦圆阵取子集，两人分离，SNR 10–20 dB"), cell("8 / 6 / 4 / 2 麦 13.76 / 13.76 / 13.75 / 13.50 dB")],
    [cell("麦数"), cell("ICASSP 2025 CDUNet"), cell("双麦 3 cm，SNR 0 dB，一个干扰人"), cell("PESQ 不处理 2.08、延迟求和 2.09、网络 2.50")],
    [cell("形态"), cell("arXiv 2602.23119（西北工业大学）"), cell("均匀圆阵差分波束"), cell("连续转向 N 阶需 ≥ 2N+1 麦")],
    [cell("形态"), cell("TASLP 2025 会议稳健区域波束（Technion）"), cell("23–24 麦，说话人偏 40°"), cell("区域波束 PESQ 1.93 vs 超指向 1.66")],
    [cell("摆放"), cell("EUSIPCO 2018 反射面前的波束"), cell("8 麦，墙前 12 / 20 cm，混响 0.7 s，实测"), cell("建模墙面反射后指向性 +0.5–1.5 dB")],
    [cell("方向"), cell("IWAENC 2026 环形差分波束融合 + 测向"), cell("8 麦圆阵半径 2 cm，混响 0.3 s，两个干扰人，仿真"), cell("SIR 5.4 → 18.4 dB，PESQ 1.75 → 2.24")],
    [cell("方向"), cell("ICASSP 2024 扇区干扰抵消 + 唤醒词"), cell("4 麦圆阵半径 2.05 cm，3 个扇区，仿真（声源功率用真值）"), cell("唤醒检出率 +24%（传统 MPDR −56%）")],
    [cell("方向"), cell("SPL 2026 圆阵 LCMV 转向限制"), cell("8 麦圆阵半径 3 cm，两个置零方向"), cell("1 kHz 主瓣偏离目标，需主瓣约束")],
    [cell("方向"), cell("WASPAA 2025 自转向空间选择滤波"), cell("3 麦圆阵直径 10 cm，移动说话人"), cell("测向误差 3° / 14°：增益 3.5 / 2.7 dB")],
  ];
  table(s, rows, 0.6, 1.72, [0.8, 3.7, 3.85, 3.78], 0.43, { fontSize: 10 });
}

// ───────── 附录 C 阅读覆盖
{
  const s = newSlide("附录 C　读到什么程度", "逐篇状态见同目录《学术界_论文阅读状态_四个问题.csv》");
  key(s, "核心 73 篇：精读 34、浏览 11、未读 28（闭源，按摘要都是差分 / 超指向设计推导，不影响结论）");
  const bars = [
    { name: "核心 73 篇", parts: [[34, K.classic, "精读 34"], [11, "8DA9C4", "浏览 11"], [28, "D9D9D9", "未读 28"]] },
    { name: "相关 160 篇", parts: [[35, K.classic, "精读 35"], [23, "8DA9C4", "浏览 23"], [102, "D9D9D9", "未读 102"]] },
  ];
  const x0 = 2.4, bw = 9.8, y0 = 1.9;
  bars.forEach((b, i) => {
    const tot = b.parts.reduce((a, q) => a + q[0], 0);
    const y = y0 + i * 0.9;
    T(s, b.name, { x: 0.6, y, w: 1.7, h: 0.6, fontSize: 12, bold: true, align: "right", valign: "middle" });
    let xx = x0;
    b.parts.forEach(([v, col, lab]) => {
      const w = bw * v / tot;
      s.addShape(p.shapes.RECTANGLE, { x: xx, y, w, h: 0.6, fill: { color: col }, line: { color: "FFFFFF", width: 1 } });
      T(s, lab, { x: xx, y, w, h: 0.6, fontSize: 11, bold: true, color: col === "D9D9D9" ? C.ink : "FFFFFF", align: "center", valign: "middle" });
      xx += w;
    });
  });
  para(s, [
    "160 篇里未读的 102 篇：闭源 72、开放 30；开放的多是分布式阵列、去混响、盲分离，与本课题关系较远",
    "已查过的公开渠道：作者主页、大学仓库（Oldenburg、KCL、UGent、Hamburg、西北工业大学、INRS）、Fraunhofer Publica、arXiv（按标题与作者查改名版本）、开放获取索引（Semantic Scholar、OpenAlex、OpenAIRE、CORE）、EURASIP 论文集",
    "闭源中最相关的 5 篇已用学校账号下载并读完（附录 B 中的 ICASSP 2024 唤醒词、IWAENC 2026 融合、SPL 2025 融合、SPL 2026 LCMV、ICASSP 2025 SoundTRC）",
    "未读的 28 篇核心论文按摘要判断为差分 / 超指向的设计推导（平面阵、超阵列、指向麦、多项式波束等）；需要具体设计细节时再下载",
  ], 0.6, 3.85, 12.1, 2.9, { fontSize: 11.5 });
}

save(OUT);
