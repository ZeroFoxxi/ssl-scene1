# usage: python quotecrop.py spec.json
# spec: list of {pdf, page, x0, x1, start, end, hl:[[from, to], ...], out, dpi?}
# crops whole lines from the line containing `start` to the line containing `end` (within column x0..x1),
# and highlights word runs [from..to] in translucent yellow.
import sys, json, subprocess, re, html
from PIL import Image, ImageDraw

def words_on(pdf, page):
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True).stdout
    ws = []
    for line in out.splitlines():
        m = re.search(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*)</word>', line)
        if m:
            ws.append((html.unescape(m.group(5)), tuple(float(v) for v in m.groups()[:4])))
    return ws

def find(ws, phrase, after=0):
    p = phrase.split()
    for i in range(after, len(ws) - len(p) + 1):
        if all(ws[i + k][0] == p[k] for k in range(len(p))):
            return i, i + len(p) - 1
    raise SystemExit(f"not found: {phrase!r}")

for s in json.load(open(sys.argv[1])):
    dpi = s.get("dpi", 220); k = dpi / 72
    ws = [w for w in words_on(s["pdf"], s["page"]) if s["x0"] - 1 <= w[1][0] and w[1][2] <= s["x1"] + 1]
    a, _ = find(ws, s["start"]); _, b = find(ws, s["end"], a)
    y0 = ws[a][1][1] - 1.6; y1 = ws[b][1][3] + 1.2
    x0, x1 = s["x0"] - 3, s["x1"] + 3
    tmp = s["out"][:-4] + "_raw"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(s["page"]), "-l", str(s["page"]),
                    "-x", str(int(x0 * k)), "-y", str(int(y0 * k)), "-W", str(int((x1 - x0) * k)),
                    "-H", str(int((y1 - y0) * k)), "-png", "-singlefile", s["pdf"], tmp], check=True)
    im = Image.open(tmp + ".png").convert("RGB")
    ov = Image.new("RGB", im.size, (255, 255, 255)); d = ImageDraw.Draw(ov)
    for fr, to in s.get("hl", []):
        i, _ = find(ws, fr, a); _, j = find(ws, to, i)
        lines = {}
        for w in ws[i:j + 1]:
            X0, Y0, X1, Y1 = w[1]; key = round(Y0)
            L = lines.setdefault(key, [X0, Y0, X1, Y1])
            L[0] = min(L[0], X0); L[2] = max(L[2], X1); L[1] = min(L[1], Y0); L[3] = max(L[3], Y1)
        for X0, Y0, X1, Y1 in lines.values():
            d.rectangle([(X0 - x0 - 1.0) * k, (Y0 - y0 - 0.3) * k, (X1 - x0 + 1.0) * k, (Y1 - y0 + 0.3) * k], fill=(255, 228, 92))
    from PIL import ImageChops
    ImageChops.multiply(im, ov).save(s["out"])
    import os; os.remove(tmp + ".png")
    print(s["out"], im.size)
