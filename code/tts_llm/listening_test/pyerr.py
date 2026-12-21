import json, re
from pypinyin import pinyin, Style
from texts import TEXTS
res = json.load(open("asr.json"))
def syl(s):
    cs = re.sub(r"[^\u4e00-\u9fff]", "", s)
    return [frozenset(p for p in pinyin(c, style=Style.NORMAL, heteronym=True)[0]) for c in cs]
def ed(r, h):
    d = list(range(len(h)+1))
    for i, a in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, b in enumerate(h, 1): p, d[j] = d[j], min(d[j]+1, d[j-1]+1, p+(not (a & b)))
    return d[-1]
out = {}
for n, v in res.items():
    if n == "ref": continue
    g, i = n.rsplit("_", 1); r = syl(TEXTS[int(i)-1]); e = ed(r, syl(v["hyp"]))
    o = out.setdefault(g, {"err": 0, "len": 0, "bad": {}}); o["err"] += e; o["len"] += len(r)
    if e: o["bad"][i] = {"err": e, "hyp": v["hyp"]}
for g, o in out.items(): print(g, o["err"], o["len"], {k: b["err"] for k, b in o["bad"].items()})
json.dump(out, open("pyerr.json", "w"), ensure_ascii=False, indent=1)
