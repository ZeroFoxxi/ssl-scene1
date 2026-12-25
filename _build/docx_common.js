// 两份总结 Word 共用的排版（微软雅黑；表头 #134074 白字加粗，正文 #EAF2F8 / 白交替，不合并单元格）
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType,
  HeadingLevel, LevelFormat, ExternalHyperlink, VerticalAlign, Footer, PageNumber } = require("docx");
const F = { ascii: "Microsoft YaHei", hAnsi: "Microsoft YaHei", eastAsia: "Microsoft YaHei", cs: "Microsoft YaHei" };
const LANG = { value: "en-US", eastAsia: "zh-CN" };   // 中文 zh-CN；数字和英文按 en-US，避免一个数字被拆成两行
const NAVY = "134074", LIGHT = "EAF2F8", MUTED = "5B6B7B", W = 9866;
const run = (t, o = {}) => new TextRun({ text: t, font: F, language: LANG, size: 21, ...o });
function runs(s, o = {}) {      // 支持 **粗体** 和 [文字](链接)
  return s.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/).filter(Boolean).map(p => {
    let m;
    if ((m = p.match(/^\*\*(.+)\*\*$/))) return run(m[1], { ...o, bold: true });
    if ((m = p.match(/^\[(.+)\]\((.+)\)$/))) return new ExternalHyperlink({ link: m[2], children: [run(m[1], { ...o, color: "1F5FA8", underline: {} })] });
    return run(p, o);
  });
}
const para = (s, o = {}, r = {}) => new Paragraph({ spacing: { before: 0, after: 100, line: 300 }, ...o, children: runs(s, r) });
const note = s => para(s, { spacing: { before: 80, after: 60, line: 280 } }, { size: 19, color: MUTED });
const title = (t, sub) => [new Paragraph({ heading: HeadingLevel.TITLE, children: [run(t, { bold: true, size: 36, color: NAVY })] }),
  para(sub, { spacing: { before: 0, after: 140 } }, { color: MUTED, size: 19 })];
const h1 = (s, pageBreakBefore = false) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore, children: [run(s, { bold: true, size: 28, color: NAVY })] });
const h2 = (s, pageBreakBefore = false) => new Paragraph({ heading: HeadingLevel.HEADING_2, pageBreakBefore, children: [run(s, { bold: true, size: 23, color: NAVY })] });
const h3 = s => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [run(s, { bold: true, size: 21, color: NAVY })] });
const bullet = s => para(s, { numbering: { reference: "b", level: 0 }, spacing: { before: 0, after: 50, line: 290 } });
const gap = (n = 80) => new Paragraph({ spacing: { before: 0, after: n, line: 120 }, children: [] });
const line = { style: BorderStyle.SINGLE, size: 4, color: "C5D3E0" }, none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const borders = { top: line, bottom: line, left: line, right: line }, nb = { top: none, bottom: none, left: none, right: none };
function table(widths, rows, center = []) {
  const sum = widths.reduce((a, b) => a + b, 0); if (sum !== W) throw new Error("列宽合计 " + sum);
  rows.forEach(r => { if (r.length !== widths.length) throw new Error("列数不对：" + r[0]); });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: rows.map((r, i) => new TableRow({
    tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => new TableCell({
      width: { size: widths[j], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
      shading: { type: ShadingType.CLEAR, color: "auto", fill: i === 0 ? NAVY : i % 2 ? LIGHT : "FFFFFF" },
      margins: { top: 50, bottom: 50, left: 100, right: 100 },
      children: [new Paragraph({ spacing: { before: 0, after: 0, line: 270 }, alignment: center.includes(j) ? AlignmentType.CENTER : AlignmentType.LEFT,
        children: runs(c, i === 0 ? { bold: true, color: "FFFFFF", size: 20 } : { size: 20, bold: j === 0 }) })] })) })) });
}
function flow(items) {          // 色块 + 箭头
  const aw = 340, bw = Math.floor((W - aw * (items.length - 1)) / items.length), ws = [], cells = [];
  const cell = (w, fill, ch, m) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: nb, verticalAlign: VerticalAlign.CENTER,
    shading: fill ? { type: ShadingType.CLEAR, color: "auto", fill } : undefined, margins: m, children: ch });
  const ctr = (t, o, after = 0) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after }, children: [run(t, o)] });
  items.forEach(([a, b], i) => {
    if (i) { ws.push(aw); cells.push(cell(aw, null, [ctr("→", { color: NAVY, bold: true, size: 24 })], { left: 0, right: 0 })); }
    ws.push(bw); cells.push(cell(bw, NAVY, [ctr(a, { bold: true, color: "FFFFFF", size: 21 }, 30), ctr(b, { color: "FFFFFF", size: 17 })], { top: 90, bottom: 90, left: 50, right: 50 }));
  });
  return new Table({ width: { size: ws.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: ws, rows: [new TableRow({ cantSplit: true, children: cells })] });
}
function side(lines, png, pw, alt) {   // 左文右图
  const b = fs.readFileSync(png), iw = b.readUInt32BE(16), ih = b.readUInt32BE(20), rw = Math.round(pw * 15) + 160, lw = W - rw;
  const c = (w, ch, m) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: nb, verticalAlign: VerticalAlign.CENTER, margins: m, children: ch });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [lw, rw], rows: [new TableRow({ cantSplit: true, children: [
    c(lw, lines, { left: 0, right: 160 }),
    c(rw, [new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: "png", data: b, transformation: { width: pw, height: Math.round(pw * ih / iw) }, altText: { title: alt, description: alt, name: alt } })] })], { left: 80, right: 80 })] })] });
}
function image(png, pw, alt) {         // 居中整幅图，pw 为像素宽（版心约 657）
  const b = fs.readFileSync(png), iw = b.readUInt32BE(16), ih = b.readUInt32BE(20);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 80 }, children: [new ImageRun({ type: "png", data: b, transformation: { width: pw, height: Math.round(pw * ih / iw) }, altText: { title: alt, description: alt, name: alt } })] });
}
function code(lines) {                 // 等宽代码块，注释用灰色
  const CF = { ascii: "Consolas", hAnsi: "Consolas", eastAsia: "Microsoft YaHei", cs: "Consolas" };
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ cantSplit: true, children: [new TableCell({
    width: { size: W, type: WidthType.DXA }, borders, shading: { type: ShadingType.CLEAR, color: "auto", fill: "F5F7F9" }, margins: { top: 90, bottom: 90, left: 160, right: 120 },
    children: lines.map(l => { const k = l.indexOf("#"), a = k < 0 ? l : l.slice(0, k), c = k < 0 ? "" : l.slice(k);
      return new Paragraph({ spacing: { before: 0, after: 0, line: 270 }, children: [[a, "24303C"], [c, "5B6B7B"]].filter(x => x[0]).map(([t, color]) => new TextRun({ text: t, font: CF, language: LANG, size: 18, color })) }); }) })] })] });
}
const hs = (size, before, after) => ({ run: { font: F, size, bold: true, color: NAVY }, paragraph: { spacing: { before, after }, keepNext: true } });
function save(name, body, out) {
  const doc = new Document({ title: name, creator: "", lastModifiedBy: "", description: "",
    styles: { default: { document: { run: { font: F, size: 21, language: LANG } }, title: hs(36, 0, 60), heading1: hs(28, 240, 100), heading2: hs(23, 170, 80), heading3: hs(21, 150, 60) } },
    numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 260 } } } }] }] },
    sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1020, bottom: 960, left: 1020, right: 1020 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ font: F, size: 17, color: MUTED, children: [PageNumber.CURRENT, " / ", PageNumber.TOTAL_PAGES] })] })] }) },
      children: body.flat() }] });
  return Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log("写好", out, b.length); });
}
module.exports = { para, note, title, h1, h2, h3, bullet, gap, table, flow, side, image, code, save };
