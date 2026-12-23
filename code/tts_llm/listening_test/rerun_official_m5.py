"""python rerun_official_m5.py <工作目录> <第几份，共 4 份>：用官网样例的参考录音和文字重跑 M5 克隆版。

当前目录先放 pick.json（官网 chinese-samples.js 里 block=normal 的前 6 条）、off/<编号>_reference.wav、our/。
"""
import sys,json,time,torch,soundfile as sf
S,part=sys.argv[1],int(sys.argv[2]); sys.path.insert(0,S+"/repos/M5-TTS"); import text_normalization; text_normalization.normalize_text=lambda t,**k:t
from inference import M5TTS
torch.set_num_threads(1); m=M5TTS.from_pretrained(S+"/weights/M5-VoiceClone",codec=S+"/weights/M5-Tokenizer",device="cpu",attention="sdpa",local_files_only=True)
P=[(a,s) for s in (0,1) for a in json.load(open("pick.json"))]
for a,s in P[part::4]:
    torch.manual_seed(s); t=time.time(); n=a["display_number"]; p=f"our/{n}_s{s}.wav"; m.save(p,m.infer(a["target"],prompt_wav=f"off/{n}_reference.wav",prompt_text=a["prompt_text"])); print("RES",p,round(sf.info(p).duration,1),"官网",a["m5"]["duration"],round(time.time()-t),"s",flush=True)
