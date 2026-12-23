"""python swap_reference.py <工作目录> m5|cute：同一句话、同一种子，只换参考录音，输出到当前目录 raw/（只生成换后的）。"""
# 同一个模型、同一句话、同一随机种子，只换参考录音：old = 之前试听用的说书录音；new = M5 官方自带的参考录音
import sys,os,time,torch,soundfile as sf
S,which=sys.argv[1:3]; sys.path.insert(0,S+"/listen"); from texts import TEXTS,REF_TEXT
REF={"old":(S+"/listen/ref_zh.wav",REF_TEXT),"new":(S+"/repos/M5-TTS/assets/aslp_default_voice.wav","猪携带该疾病，然后通过蚊子传染给人类。")}
I=[0,1,2,4]; torch.set_num_threads(int(os.environ.get("THREADS","2")))
if which=="m5":
    sys.path.insert(0,S+"/repos/M5-TTS"); import text_normalization; text_normalization.normalize_text=lambda t,**k:t
    from inference import M5TTS
    m=M5TTS.from_pretrained(S+"/weights/M5-VoiceClone",codec=S+"/weights/M5-Tokenizer",device="cpu",attention="sdpa",local_files_only=True)
    f=lambda t,r,p: m.save(p,m.infer(t,prompt_wav=r[0],prompt_text=r[1]))
else:
    from cutetts import CuteTTS
    m=CuteTTS.from_pretrained(S+"/weights/CuteTTS-distill",device="cpu")
    def f(t,r,p):
        a=m.generate(t,mode="voice_clone",reference_audio=r[0]); sf.write(p,a.waveform.squeeze(0).float().numpy(),a.sample_rate)
for k in ("new",):
    for i in I:
        if os.path.exists(f"raw/{which}_{k}_{i+1}.wav"): continue
        torch.manual_seed(i); t0=time.time(); p=f"raw/{which}_{k}_{i+1}.wav"; f(TEXTS[i],REF[k],p); print(p,round(sf.info(p).duration,1),round(time.time()-t0),"s",flush=True)
