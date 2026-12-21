import sys, time, json, torch, soundfile as sf
sys.path.insert(0, ".")
from texts import TEXTS, REF_WAV, REF_TEXT
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
m = Qwen3TTSModel.from_pretrained("/path/to/work/weights/Qwen3-TTS-0.6B-Base", device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
prompt = m.create_voice_clone_prompt(ref_audio=REF_WAV, ref_text=REF_TEXT)
log = []
import os
for i, t in list(enumerate(TEXTS))[int(os.environ.get('START','0')):]:
    torch.manual_seed(i); t0 = time.time()
    wavs, sr = m.generate_voice_clone(text=t, language="Chinese", voice_clone_prompt=prompt)
    dt = time.time() - t0; w = wavs[0]
    sf.write(f"raw/qwen_clone_{i+1}.wav", w, sr)
    log.append((i+1, round(dt,2), round(len(w)/sr,2))); print(log[-1], flush=True)
json.dump(log, open(f"raw/qwen_clone_time_s{os.environ.get('START','0')}.json","w"))
