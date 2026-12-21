import sys, time, json, torch, soundfile as sf
sys.path.insert(0, ".")
from texts import TEXTS, REF_WAV
from cutetts import CuteTTS
torch.set_num_threads(4)
m = CuteTTS.from_pretrained("/path/to/work/weights/CuteTTS-distill", device="cpu")
log = []
import os
for i, t in list(enumerate(TEXTS))[int(os.environ.get('START','0')):]:
    torch.manual_seed(i); t0 = time.time()
    r = m.generate(t, mode="voice_clone", reference_audio=REF_WAV)
    dt = time.time() - t0
    w = r.waveform.squeeze(0).float().numpy(); sf.write(f"raw/cute_{i+1}.wav", w, r.sample_rate)
    log.append((i+1, round(dt,2), round(len(w)/r.sample_rate,2))); print(log[-1], flush=True)
json.dump(log, open(f"raw/cute_time_s{os.environ.get('START','0')}.json","w"))
