import sys, time, json, torch
sys.path.insert(0, "/path/to/work/repos/M5-TTS"); sys.path.insert(0, ".")
from texts import TEXTS, REF_WAV, REF_TEXT
import text_normalization; text_normalization.normalize_text = lambda t, **k: t  # 测试句已写成汉字，跳过 TN
from inference import M5TTS
mode = sys.argv[1]   # clone / custom
W = "/path/to/work/weights/"
torch.manual_seed(0); torch.set_num_threads(4)
tts = M5TTS.from_pretrained(W + ("M5-VoiceClone" if mode == "clone" else "M5-CustomVoice"),
                            codec=W + "M5-Tokenizer", device="cpu", attention="sdpa", local_files_only=True)
spk = int(sys.argv[2]) if len(sys.argv) > 2 else 1
log = []
import os
for i, t in list(enumerate(TEXTS))[int(os.environ.get('START','0')):]:
    torch.manual_seed(i)
    t0 = time.time()
    a = tts.infer(t, prompt_wav=REF_WAV, prompt_text=REF_TEXT) if mode == "clone" else tts.infer(t, speaker_id=spk)
    dt = time.time() - t0
    name = f"raw/m5_{mode}{'' if mode=='clone' else spk}_{i+1}.wav"
    tts.save(name, a); log.append((i+1, round(dt,2), round(len(a)/tts.sample_rate,2))); print(log[-1], flush=True)
json.dump(log, open(f"raw/m5_{mode}_time_s{os.environ.get('START','0')}.json","w"))
