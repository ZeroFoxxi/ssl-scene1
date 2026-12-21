import time, json, sys, soundfile as sf
sys.path.insert(0, ".")
from texts import TEXTS
from libra_tts import LibraTTS
tts = LibraTTS(model="../weights/Libra-TTS", backend="onnx", threads=4)
voice = sys.argv[1] if len(sys.argv) > 1 else "aliya"
log = []
import os
for i, t in list(enumerate(TEXTS))[int(os.environ.get('START','0')):]:
    t0 = time.time(); a = tts.synthesize(t, voice=voice, lang="zh"); dt = time.time() - t0
    sf.write(f"raw/libra_{voice}_{i+1}.wav", a, tts.sample_rate)
    log.append((i+1, round(dt,2), round(len(a)/tts.sample_rate,2))); print(log[-1], flush=True)
json.dump(log, open(f"raw/libra_{voice}_time_s{os.environ.get('START','0')}.json","w"))
