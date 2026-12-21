. /path/to/work/tts_env/bin/activate
cd /path/to/work/repos/Hojo-TTS-Light-V2/onnx
L=/path/to/work/listen
python - <<'P' > $L/hojo_texts.txt
import sys; sys.path.insert(0,"/path/to/work/listen")
from texts import TEXTS
print("\n".join(TEXTS))
P
i=0
while IFS= read -r t; do i=$((i+1)); [ $i -eq 1 ] && continue
  python infer.py --hf_model /path/to/work/weights/Hojo-V2 --diffusion_steps 1 --text "$t" --reference_audio $L/ref_zh.wav --output_path $L/raw/hojov2_$i.wav > $L/hojov2_$i.log 2>&1
  echo done $i
done < $L/hojo_texts.txt
