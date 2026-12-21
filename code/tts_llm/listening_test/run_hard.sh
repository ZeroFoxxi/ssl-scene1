. /path/to/work/tts_env/bin/activate
export HF_HUB_DISABLE_XET=1 START=5
L=/path/to/work/listen; S=/path/to/work
cd $L
python gen_libra.py aliya > hard_libra.log 2>&1; echo libra
python gen_m5.py clone > hard_m5c.log 2>&1; echo m5clone
python gen_m5.py custom 1 > hard_m5p.log 2>&1; echo m5custom
python gen_qwen.py > hard_qwen.log 2>&1; echo qwen
python gen_cute.py > hard_cute.log 2>&1; echo cute
for i in 6 7 8; do t=$(python -c "from texts import TEXTS;print(TEXTS[$i-1])")
  python $S/repos/Hojo-TTS-Light/Hojo-TTS-Light-40M/infer.py --onnx_dir $S/weights/Hojo-40M-V2 --voices_npz $S/weights/Hojo-40M-V2/Hojo-TTS-Light-40M-voice.npz --no_tn --text "$t" --voice hojo_zh_f_01 --output_path raw/hojo40m_$i.wav > hard_h40_$i.log 2>&1
  (cd $S/repos/Hojo-TTS-Light-V2/onnx && python infer.py --hf_model $S/weights/Hojo-V2 --diffusion_steps 1 --text "$t" --reference_audio $L/ref_zh.wav --output_path $L/raw/hojov2_$i.wav > $L/hard_hv2_$i.log 2>&1)
done; echo hojo
python - <<'P'
from texts import TEXTS, REF_WAV, REF_TEXT
with open("zip_hard.tsv","w") as f:
    for i in range(5,8): f.write(f"zipvoice_{i+1}\t{REF_TEXT}\t{REF_WAV}\t{TEXTS[i]}\n")
P
(cd $S/repos/ZipVoice && PYTHONPATH=.:$S/stubs python -m zipvoice.bin.infer_zipvoice --model-name zipvoice_distill --model-dir $S/weights/ZipVoice/zipvoice_distill --vocoder-path $S/weights/Vocos --tokenizer emilia --test-list $L/zip_hard.tsv --res-dir $L/raw --num-step 4 --num-thread 4 > $L/hard_zip.log 2>&1); echo zip
echo ALLDONE
