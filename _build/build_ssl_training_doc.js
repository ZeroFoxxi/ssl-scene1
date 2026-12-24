// 声源定位模型训练说明（Word，2 页）。数字来自 scene1-nn-v0 分支的两份训练进展记录和训练脚本（2026-12-24）。
// 用法：node _build/build_ssl_training_doc.js <输出.docx>
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType,
  HeadingLevel, LevelFormat, ExternalHyperlink, VerticalAlign, Footer, PageNumber } = require("docx");
const F = { ascii: "Microsoft YaHei", hAnsi: "Microsoft YaHei", eastAsia: "Microsoft YaHei", cs: "Microsoft YaHei" };
const LANG = { value: "en-US", eastAsia: "zh-CN" };   // 中文 zh-CN；数字和英文按 en-US，避免一个数字被拆成两行
const NAVY = "134074", LIGHT = "EAF2F8", W = 9866;
const run = (t, o = {}) => new TextRun({ text: t, font: F, language: LANG, size: 21, ...o });
// **粗体** 和 [文字](链接)
function runs(s, o = {}) {
  return s.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/).filter(Boolean).map(p => {
    let m;
    if ((m = p.match(/^\*\*(.+)\*\*$/))) return run(m[1], { ...o, bold: true });
    if ((m = p.match(/^\[(.+)\]\((.+)\)$/))) return new ExternalHyperlink({ link: m[2], children: [run(m[1], { ...o, color: "1F5FA8", underline: {} })] });
    return run(p, o);
  });
}
const para = (s, o = {}, r = {}) => new Paragraph({ spacing: { before: 0, after: 100, line: 300 }, ...o, children: runs(s, r) });
const h1 = (s, pageBreakBefore = false) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore, children: [run(s, { bold: true, size: 26, color: NAVY })] });
const line = { style: BorderStyle.SINGLE, size: 4, color: "C5D3E0" };
const borders = { top: line, bottom: line, left: line, right: line };
function table(widths, rows, center = []) {
  const sum = widths.reduce((a, b) => a + b, 0); if (sum !== W) throw new Error("列宽合计 " + sum);
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: rows.map((r, i) => new TableRow({
    tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => new TableCell({
      width: { size: widths[j], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
      shading: { type: ShadingType.CLEAR, color: "auto", fill: i === 0 ? NAVY : i % 2 ? LIGHT : "FFFFFF" },
      margins: { top: 50, bottom: 50, left: 100, right: 100 },
      children: [new Paragraph({ spacing: { before: 0, after: 0, line: 270 }, alignment: center.includes(j) ? AlignmentType.CENTER : AlignmentType.LEFT,
        children: runs(c, i === 0 ? { bold: true, color: "FFFFFF", size: 20 } : { size: 20, bold: j === 0 }) })] })) })) });
}
// 流程：5 个色块 + 箭头
function flow(items) {
  const bw = 1690, aw = 354, none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" }, nb = { top: none, bottom: none, left: none, right: none };
  const ws = [], cells = [];
  items.forEach(([a, b], i) => {
    if (i) { ws.push(aw); cells.push(new TableCell({ width: { size: aw, type: WidthType.DXA }, borders: nb, verticalAlign: VerticalAlign.CENTER,
      margins: { left: 0, right: 0 }, children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [run("→", { color: NAVY, bold: true, size: 24 })] })] })); }
    ws.push(bw); cells.push(new TableCell({ width: { size: bw, type: WidthType.DXA }, borders: nb, verticalAlign: VerticalAlign.CENTER,
      shading: { type: ShadingType.CLEAR, color: "auto", fill: NAVY }, margins: { top: 90, bottom: 90, left: 60, right: 60 }, children: [
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 30 }, children: [run(a, { bold: true, color: "FFFFFF", size: 21 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: [run(b, { color: "FFFFFF", size: 17 })] })] }));
  });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: ws, rows: [new TableRow({ cantSplit: true, children: cells })] });
}
const gap = (n = 80) => new Paragraph({ spacing: { before: 0, after: n, line: 120 }, children: [] });
const bullet = s => para(s, { numbering: { reference: "b", level: 0 }, spacing: { before: 0, after: 50, line: 290 } });

const body = [
  new Paragraph({ heading: HeadingLevel.TITLE, children: [run("声源定位模型训练说明", { bold: true, size: 36, color: NAVY })] }),
  para("数据、模型、方法、来源 | 2026-12-24", { spacing: { before: 0, after: 140 } }, { color: "5B6B7B", size: 19 }),
  para("**目前在训两类模型：耳机和会议中屏。训练数据都是公开人声加房间仿真，各 6 万条。仿真测试中，只用声音时两类模型的准确率都高于传统方法 GEVD-MUSIC；真实录音验证还没做完。**"),
  h1("1. 总览"),
  table([1500, 4183, 4183], [
    ["", "耳机", "会议中屏"],
    ["任务", "判断目标说话人的方向，360°", "判断新开口的人在哪，以及上一位是否还在说、在哪"],
    ["麦克风", "两耳共 4 个，每耳 2 个，前后相距 1.5 cm", "6 个排成一排，总长 17.5 cm【待确认】"],
    ["数据", "6 万条仿真，人声用 LibriSpeech", "6 万条仿真，人声用 LibriSpeech"],
    ["模型", "CRNN，0.22M 参数", "两人版 CRNN，0.29M 参数；IPDnet2，0.39M 参数"],
    ["来源", "网络和仿真都是自己写的", "CRNN 自己写；IPDnet2 参照官方代码重写；仿真用 pyroomacoustics"]]),
  h1("2. 数据"),
  table([1500, 4183, 4183], [
    ["", "耳机", "会议中屏"],
    ["训练", "LibriSpeech 40 人", "LibriSpeech 40 人（同一批）"],
    ["验证", "LibriSpeech 另外 20 人", "LibriSpeech 另外 40 人"],
    ["测试", "LibriSpeech 再另外 20 人；4 种场景，各 500 条", "中英文合成语音，房间和声音都没见过；800 条"],
    ["模拟的情况", "目标 0.8–2.5 m；0–2 个人同时说话干扰；混响 0.2–0.9 s；信噪比 0–20 dB", "换人 35%、抢话 25%、远端扬声器 20%、空调噪声 20%；混响 0.2–0.8 s"]]),
  h1("3. 模型"),
  table([2100, 1250, 3458, 3058], [
    ["模型", "参数量", "结构", "输入"],
    ["耳机 CRNN", "0.22M", "3 层卷积 + 双向 GRU + 注意力池化，输出 72 个方向（每 5° 一个）", "开口前、后各 0.5 秒"],
    ["会议两人版 CRNN", "0.29M", "同样的骨架，两个输出：新发言人、上一位", "开口前 1 秒、后 0.5 秒"],
    ["会议 IPDnet2", "0.39M", "8 层，沿频率用卷积和线性层，沿时间用 Mamba；每 0.1 秒最多输出 2 个声源", "同上"]], [1]),
  para("会议模型另训了 1.1–2.2M 的放大版，先看效果上限，再压缩到端侧能用的大小。", { spacing: { before: 80, after: 60 } }, { size: 19, color: "5B6B7B" }),
  h1("4. 方法", true),
  flow([["造数据", "人声 + 房间仿真"], ["提特征", "麦克风间的相位差"], ["训练", "告诉网络正确方向"], ["选模型", "只看验证集"], ["测试", "与传统方法比"]]),
  gap(100),
  bullet("**为什么用相位差**：声音到各个麦克风有先后，这个时间差能反映方向。"),
  bullet("**为什么要开口前的声音**：用来知道背景里原来有谁在说话，再找出新开口的人。"),
  bullet("**训练设置**：AdamW，最高学习率 1e-3（OneCycle），每批 64 条；耳机训 20 轮，会议训 30 轮；每个模型训两次取平均。"),
  bullet("**怎么算对**：方向误差不超过 10°。测试集只在最后用，不参与挑模型。"),
  h1("5. 目前结果"),
  table([3466, 2000, 2200, 2200], [
    ["仿真测试（误差 ≤ 10° 的比例）", "GEVD-MUSIC", "CRNN", "IPDnet2"],
    ["耳机：只用声音", "90.8%", "**92.6%**", "—"],
    ["耳机：声音 + 摄像头唇动（模拟）", "95.0%", "95.2%", "—"],
    ["会议：找到新发言人", "84%", "98.1%", "**99.6%**"],
    ["会议：抢话时两个人都找对", "只给一个方向", "86.5%", "85.8%"]], [1, 2, 3]),
  para("耳机加唇动、会议抢话这两行，差距都在统计误差内，算持平。会议的报出门限只用验证集选。", { spacing: { before: 80, after: 60 } }, { size: 19, color: "5B6B7B" }),
  para("**真实录音**：只在会议单人版 CRNN（0.28M）上做过。用 RealMAN 的 3 个房间微调，在另外 5 个房间测试，准确率从 81% 升到 87%，GEVD-MUSIC 为 70%。RealMAN 用的是间距 3 cm 的 6 麦，和 17.5 cm 线阵不同，所以 87% 不能当作产品的准确率。"),
  h1("6. 来源"),
  table([2100, 4266, 1400, 2100], [
    ["名称", "用来做什么", "许可", "链接"],
    ["LibriSpeech", "英文朗读语音，训练用的人声", "CC BY 4.0", "[openslr.org/12](https://www.openslr.org/12)"],
    ["RealMAN", "真实房间录音，会议单人版微调和测试", "CC BY 4.0", "[GitHub](https://github.com/Audio-WestlakeU/RealMAN)"],
    ["FN-SSL", "IPDnet2 官方代码；我们重写并改成 6 麦，从零训练", "MIT", "[GitHub](https://github.com/Audio-WestlakeU/FN-SSL)"],
    ["IPDnet2 论文", "模型结构的依据", "—", "[arXiv 2509.21900](https://arxiv.org/abs/2509.21900)"],
    ["pyroomacoustics", "会议室声音仿真", "MIT", "[GitHub](https://github.com/LCAV/pyroomacoustics)"]]),
  para("耳机仿真没有用现成工具，按刚性球头部模型（Duda & Martens 1998）自己实现。", { spacing: { before: 80, after: 60 } }, { size: 19, color: "5B6B7B" }),
  h1("7. 还没完成"),
  bullet("**真实录音验证**：耳机和会议两人版都还没做，第 5 节表里的结果都是仿真。"),
  bullet("**摄像头唇动**：目前是按假设的准确度模拟的，要等真实的唇动检测结果再重新评估。"),
  bullet("**已排队的训练**：耳机数据加到 12 万条；耳机大模型教小模型；会议模型增加训练轮数和重复次数。"),
];
const hs = (size, before, after) => ({ run: { font: F, size, bold: true, color: NAVY }, paragraph: { spacing: { before, after }, keepNext: true } });
const doc = new Document({
  title: "声源定位模型训练说明", creator: "", description: "",
  styles: { default: { document: { run: { font: F, size: 21, language: LANG } }, title: hs(36, 0, 60), heading1: hs(26, 220, 90) } },
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 260 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1020, bottom: 960, left: 1020, right: 1020 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ font: F, size: 17, color: "5B6B7B", children: [PageNumber.CURRENT, " / ", PageNumber.TOTAL_PAGES] })] })] }) },
    children: body }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log("写好", b.length); });
