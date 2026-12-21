import json, re, glob
from funasr import AutoModel
from texts import TEXTS, REF_TEXT
m = AutoModel(model="funasr/paraformer-zh", hub="hf", disable_update=True)
def clean(s): return re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]", "", s)
def cer(r,h):
    r,h=clean(r),clean(h); d=list(range(len(h)+1))
    for i,a in enumerate(r,1):
        p,d[0]=d[0],i
        for j,b in enumerate(h,1): p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(a!=b))
    return d[-1], len(r)
res={}
for f in sorted(glob.glob("norm/*.wav")):
    n=f.split("/")[-1][:-4]
    hyp=m.generate(input=f)[0]["text"].replace(" ","")
    ref=REF_TEXT if n=="ref" else TEXTS[int(n.rsplit("_",1)[1])-1]
    e,L=cer(ref,hyp); res[n]=dict(hyp=hyp,err=e,len=L)
json.dump(res, open("asr.json","w"), ensure_ascii=False, indent=1)
groups={}
for n,v in res.items():
    g=n.rsplit("_",1)[0] if n!="ref" else "ref"; groups.setdefault(g,[0,0]); groups[g][0]+=v["err"]; groups[g][1]+=v["len"]
for g,(e,L) in groups.items(): print(g, e, L, f"{100*e/L:.2f}%")
for n,v in res.items():
    if v["err"]: print(n, v["err"], v["hyp"])
