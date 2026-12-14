# usage: python tablecrop.py spec.json
# spec: list of {pdf, page, box:[x0,y0,x1,y1] (pt), marks:[{"row": phrase, "nth":0} | {"cells":[phrase,...]}], out, dpi?}
# crops the table and draws red rectangles around the marked rows / cell groups.
import sys, json, subprocess, re, html
from PIL import Image, ImageDraw

def words_on(pdf, page, box):
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True).stdout
    ws = []
    for line in out.splitlines():
        m = re.search(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*)</word>', line)
        if m:
            b = tuple(float(v) for v in m.groups()[:4])
            if box[0] <= b[0] and b[2] <= box[2] and box[1] <= b[1] and b[3] <= box[3]:
                ws.append((html.unescape(m.group(5)), b))
    return ws

def find_all(ws, phrase):
    p = phrase.split(); r = []
    for i in range(len(ws) - len(p) + 1):
        if all(ws[i + k][0] == p[k] for k in range(len(p))):
            bs = [ws[i + k][1] for k in range(len(p))]
            r.append((min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)))
    if not r:
        raise SystemExit(f"not found: {phrase!r}")
    return r

for s in json.load(open(sys.argv[1])):
    dpi = s.get("dpi", 220); k = dpi / 72
    x0, y0, x1, y1 = s["box"]
    ws = words_on(s["pdf"], s["page"], s["box"])
    tmp = s["out"][:-4] + "_raw"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(s["page"]), "-l", str(s["page"]),
                    "-x", str(int(x0 * k)), "-y", str(int(y0 * k)), "-W", str(int((x1 - x0) * k)),
                    "-H", str(int((y1 - y0) * k)), "-png", "-singlefile", s["pdf"], tmp], check=True)
    im = Image.open(tmp + ".png").convert("RGB"); d = ImageDraw.Draw(im)
    for m in s.get("marks", []):
        if "row" in m:
            b = find_all(ws, m["row"])[m.get("nth", 0)]
            r = [x0 + m.get("pad_l", 3), b[1] - 1.1, x1 - 3, b[3] + 1.1]
        else:
            bs = [find_all(ws, c)[n] for c, n in m["cells"]]
            r = [min(b[0] for b in bs) - 2.5, min(b[1] for b in bs) - 1.8, max(b[2] for b in bs) + 2.5, max(b[3] for b in bs) + 1.8]
        d.rounded_rectangle([(r[0] - x0) * k, (r[1] - y0) * k, (r[2] - x0) * k, (r[3] - y0) * k],
                            radius=6, outline=(214, 40, 40), width=max(3, int(k)))
    im.save(s["out"])
    import os; os.remove(tmp + ".png")
    print(s["out"], im.size)
