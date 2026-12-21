import glob,json,time,numpy as np,onnxruntime as ort,librosa,soundfile as sf
D=glob.glob('/root/.cache/huggingface/hub/models--KingNish--Chotu-TTS-v0.3/snapshots/*/')[0]
o=ort.SessionOptions(); o.intra_op_num_threads=1; o.inter_op_num_threads=1
s=ort.InferenceSession(D+'chotu_tts_v0_3_int8_all.onnx',o,providers=['CPUExecutionProvider'])
vocab=json.load(open(D+'vocab.json')); voice=np.fromfile(D+'voices/af_heart.bin',dtype=np.float32).reshape(1,224)
t="həlˈO! ðɪs ɪz ɐ tˈIni tˈɛkst tə spˈiʧ mˈɑdᵊl, ɹˈʌnɪŋ ɪn ɹˈil tˈIm ɑn ɐ sˈɪŋɡᵊl sˌipˌiˈu kˈɔɹ."
ids=[0]+[vocab[c] for c in t if c in vocab]+[0]
for C,LA in [(8,8),(8,2)]:
  best=1e9
  for rep in range(5):
    st={i.name:np.zeros([d if isinstance(d,int) else 1 for d in i.shape],dtype=np.int64 if 'int64' in i.type else np.float32) for i in s.get_inputs() if i.name not in('phoneme_chunk','voice_vec','commit_len')}
    on=[x.name for x in s.get_outputs()]; pos=0;n=0;tot=0;calls=0;t0=time.perf_counter()
    while pos<len(ids):
      c=min(C,len(ids)-pos); r=s.run(None,{'phoneme_chunk':np.array([ids[pos:pos+c+LA]],np.int64),'voice_vec':voice,'commit_len':np.array([c],np.int64),**st})
      d=dict(zip(on,r)); st={k:d['new_'+k] for k in st}; n+=np.asarray(r[0]).size; pos+=c; calls+=1
    best=min(best,time.perf_counter()-t0)
  print(C,LA,'calls',calls,'audio s',n/24000,'total ms',round(best*1000,1),'per call ms',round(best*1000/calls,2),'audio per call s',round(n/24000/calls,3),'RTF x',round(n/24000/best))
# 首包：第 1 次调用（提交 8 + 前瞻 8 个音素）的耗时与产出音频（2026-12-21：8.6 ms，出 0.84 秒）
st={i.name:np.zeros([d if isinstance(d,int) else 1 for d in i.shape],dtype=np.int64 if 'int64' in i.type else np.float32) for i in s.get_inputs() if i.name not in('phoneme_chunk','voice_vec','commit_len')}
b=1e9
for rep in range(20):
  t0=time.perf_counter(); r=s.run(None,{'phoneme_chunk':np.array([ids[0:16]],np.int64),'voice_vec':voice,'commit_len':np.array([8],np.int64),**st}); b=min(b,time.perf_counter()-t0)
print('first call ms',round(b*1000,2),'audio ms',round(np.asarray(r[0]).size/24,1))
for k in['en1','en2']:
  y,sr=sf.read(f'./{k}.wav'); f0,vf,_=librosa.pyin(y,fmin=60,fmax=400,sr=sr)
  print(k,'rms',round(float(np.sqrt((y**2).mean())),3),'voiced frac',round(float(np.mean(vf)),2),'median f0',round(float(np.nanmedian(f0)),1),'flatness',round(float(np.median(librosa.feature.spectral_flatness(y=y))),4))
