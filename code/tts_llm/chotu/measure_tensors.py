import onnx, onnxruntime as ort, numpy as np, glob, json
from onnx import shape_inference
D=glob.glob('/root/.cache/huggingface/hub/models--KingNish--Chotu-TTS-v0.3/snapshots/*/')[0]
m=onnx.load(D+'chotu_tts_v0_3_fp32.onnx')
names=set(i.name for i in m.graph.initializer)
outs=[o for n in m.graph.node if n.op_type!='Constant' for o in n.output if o and o not in names]
have=set(o.name for o in m.graph.output)
for o in outs:
  if o not in have: m.graph.output.append(onnx.helper.make_empty_tensor_value_info(o))
s=ort.InferenceSession(m.SerializeToString(),providers=['CPUExecutionProvider'])
onames=[o.name for o in s.get_outputs()]
vocab=json.load(open(D+'vocab.json'))
t="həlˈO! ðɪs ɪz ɐ tˈIni tˈɛkst tə spˈiʧ mˈɑdᵊl, ɹˈʌnɪŋ ɪn ɹˈil tˈIm ɑn ɐ sˈɪŋɡᵊl sˌipˌiˈu kˈɔɹ."
ids=[0]+[vocab[c] for c in t if c in vocab]+[0]
voice=np.fromfile(D+'voices/af_heart.bin',dtype=np.float32).reshape(1,224)
st={}
for i in s.get_inputs():
  if i.name in('phoneme_chunk','voice_vec','commit_len'):continue
  st[i.name]=np.zeros([d if isinstance(d,int) else 1 for d in i.shape],dtype=np.int64 if 'int64' in i.type else np.float32)
mx={}; pos=0; calls=0
COMMIT,LA=8,8
while pos<len(ids):
  c=min(COMMIT,len(ids)-pos); w=ids[pos:pos+c+LA]
  r=s.run(None,{'phoneme_chunk':np.array([w],np.int64),'voice_vec':voice,'commit_len':np.array([c],np.int64),**st})
  d=dict(zip(onames,r))
  for k,v in d.items():
    v=np.asarray(v)
    if v.size>mx.get(k,(0,))[0]: mx[k]=(v.size,list(v.shape),calls)
  st={k:d['new_'+k] for k in st}; pos+=c; calls+=1
print('calls',calls,'phonemes',len(ids))
top=sorted(mx.items(),key=lambda x:-x[1][0])[:30]
for k,(n,sh,ci) in top: print(n,sh,k)
print('STATE',{k:int(np.asarray(v).size) for k,v in st.items()}, sum(int(np.asarray(v).size) for v in st.values()))
