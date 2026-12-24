@echo off
cd /d "%~dp0"
mkdir M5-TTS\assets 2>nul
mkdir models\float 2>nul
mkdir models\quant_raw 2>nul
set FAIL=0
echo [1/25] M5-TTS\infer_onnx.py
if not exist "M5-TTS\infer_onnx.py" ( curl.exe -L --fail --retry 3 -C - -o "M5-TTS\infer_onnx.py.part" "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/infer_onnx.py" && move /y "M5-TTS\infer_onnx.py.part" "M5-TTS\infer_onnx.py" >nul || set FAIL=1 )
echo [2/25] M5-TTS\text_normalization.py
if not exist "M5-TTS\text_normalization.py" ( curl.exe -L --fail --retry 3 -C - -o "M5-TTS\text_normalization.py.part" "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/text_normalization.py" && move /y "M5-TTS\text_normalization.py.part" "M5-TTS\text_normalization.py" >nul || set FAIL=1 )
echo [3/25] M5-TTS\assets\aslp_default_voice.wav
if not exist "M5-TTS\assets\aslp_default_voice.wav" ( curl.exe -L --fail --retry 3 -C - -o "M5-TTS\assets\aslp_default_voice.wav.part" "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/assets/aslp_default_voice.wav" && move /y "M5-TTS\assets\aslp_default_voice.wav.part" "M5-TTS\assets\aslp_default_voice.wav" >nul || set FAIL=1 )
echo [4/25] models\float\manifest.json
if not exist "models\float\manifest.json" ( curl.exe -L --fail --retry 3 -C - -o "models\float\manifest.json.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/manifest.json" && move /y "models\float\manifest.json.part" "models\float\manifest.json" >nul || set FAIL=1 )
echo [5/25] models\float\checksums.json
if not exist "models\float\checksums.json" ( curl.exe -L --fail --retry 3 -C - -o "models\float\checksums.json.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/checksums.json" && move /y "models\float\checksums.json.part" "models\float\checksums.json" >nul || set FAIL=1 )
echo [6/25] models\float\codec_cached.json
if not exist "models\float\codec_cached.json" ( curl.exe -L --fail --retry 3 -C - -o "models\float\codec_cached.json.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_cached.json" && move /y "models\float\codec_cached.json.part" "models\float\codec_cached.json" >nul || set FAIL=1 )
echo [7/25] models\float\codec_identity.json
if not exist "models\float\codec_identity.json" ( curl.exe -L --fail --retry 3 -C - -o "models\float\codec_identity.json.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_identity.json" && move /y "models\float\codec_identity.json.part" "models\float\codec_identity.json" >nul || set FAIL=1 )
echo [8/25] models\float\tokenizer.json
if not exist "models\float\tokenizer.json" ( curl.exe -L --fail --retry 3 -C - -o "models\float\tokenizer.json.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/tokenizer.json" && move /y "models\float\tokenizer.json.part" "models\float\tokenizer.json" >nul || set FAIL=1 )
echo [9/25] models\float\audio_embeddings.npy
if not exist "models\float\audio_embeddings.npy" ( curl.exe -L --fail --retry 3 -C - -o "models\float\audio_embeddings.npy.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/audio_embeddings.npy" && move /y "models\float\audio_embeddings.npy.part" "models\float\audio_embeddings.npy" >nul || set FAIL=1 )
echo [10/25] models\float\backbone.onnx
if not exist "models\float\backbone.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\float\backbone.onnx.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/backbone.onnx" && move /y "models\float\backbone.onnx.part" "models\float\backbone.onnx" >nul || set FAIL=1 )
echo [11/25] models\float\codec_encoder.onnx
if not exist "models\float\codec_encoder.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\float\codec_encoder.onnx.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_encoder.onnx" && move /y "models\float\codec_encoder.onnx.part" "models\float\codec_encoder.onnx" >nul || set FAIL=1 )
echo [12/25] models\float\text_embeddings.npy
if not exist "models\float\text_embeddings.npy" ( curl.exe -L --fail --retry 3 -C - -o "models\float\text_embeddings.npy.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/text_embeddings.npy" && move /y "models\float\text_embeddings.npy.part" "models\float\text_embeddings.npy" >nul || set FAIL=1 )
echo [13/25] models\float\depth_frame.onnx
if not exist "models\float\depth_frame.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\float\depth_frame.onnx.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/depth_frame.onnx" && move /y "models\float\depth_frame.onnx.part" "models\float\depth_frame.onnx" >nul || set FAIL=1 )
echo [14/25] models\float\codec_decoder_cached.onnx
if not exist "models\float\codec_decoder_cached.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\float\codec_decoder_cached.onnx.part" "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_decoder_cached.onnx" && move /y "models\float\codec_decoder_cached.onnx.part" "models\float\codec_decoder_cached.onnx" >nul || set FAIL=1 )
echo [15/25] models\quant_raw\LICENSE
if not exist "models\quant_raw\LICENSE" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\LICENSE.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/LICENSE" && move /y "models\quant_raw\LICENSE.part" "models\quant_raw\LICENSE" >nul || set FAIL=1 )
echo [16/25] models\quant_raw\NOTICE
if not exist "models\quant_raw\NOTICE" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\NOTICE.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/NOTICE" && move /y "models\quant_raw\NOTICE.part" "models\quant_raw\NOTICE" >nul || set FAIL=1 )
echo [17/25] models\quant_raw\manifest.json
if not exist "models\quant_raw\manifest.json" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\manifest.json.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/manifest.json" && move /y "models\quant_raw\manifest.json.part" "models\quant_raw\manifest.json" >nul || set FAIL=1 )
echo [18/25] models\quant_raw\checksums.json
if not exist "models\quant_raw\checksums.json" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\checksums.json.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/checksums.json" && move /y "models\quant_raw\checksums.json.part" "models\quant_raw\checksums.json" >nul || set FAIL=1 )
echo [19/25] models\quant_raw\codec_cached.json
if not exist "models\quant_raw\codec_cached.json" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\codec_cached.json.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_cached.json" && move /y "models\quant_raw\codec_cached.json.part" "models\quant_raw\codec_cached.json" >nul || set FAIL=1 )
echo [20/25] models\quant_raw\codec_identity.json
if not exist "models\quant_raw\codec_identity.json" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\codec_identity.json.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_identity.json" && move /y "models\quant_raw\codec_identity.json.part" "models\quant_raw\codec_identity.json" >nul || set FAIL=1 )
echo [21/25] models\quant_raw\tokenizer.bin
if not exist "models\quant_raw\tokenizer.bin" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\tokenizer.bin.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/tokenizer.bin" && move /y "models\quant_raw\tokenizer.bin.part" "models\quant_raw\tokenizer.bin" >nul || set FAIL=1 )
echo [22/25] models\quant_raw\backbone.onnx
if not exist "models\quant_raw\backbone.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\backbone.onnx.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/backbone.onnx" && move /y "models\quant_raw\backbone.onnx.part" "models\quant_raw\backbone.onnx" >nul || set FAIL=1 )
echo [23/25] models\quant_raw\text_embeddings.qint8.bin
if not exist "models\quant_raw\text_embeddings.qint8.bin" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\text_embeddings.qint8.bin.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/text_embeddings.qint8.bin" && move /y "models\quant_raw\text_embeddings.qint8.bin.part" "models\quant_raw\text_embeddings.qint8.bin" >nul || set FAIL=1 )
echo [24/25] models\quant_raw\depth_frame.onnx
if not exist "models\quant_raw\depth_frame.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\depth_frame.onnx.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/depth_frame.onnx" && move /y "models\quant_raw\depth_frame.onnx.part" "models\quant_raw\depth_frame.onnx" >nul || set FAIL=1 )
echo [25/25] models\quant_raw\codec_decoder_cached.onnx
if not exist "models\quant_raw\codec_decoder_cached.onnx" ( curl.exe -L --fail --retry 3 -C - -o "models\quant_raw\codec_decoder_cached.onnx.part" "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_decoder_cached.onnx" && move /y "models\quant_raw\codec_decoder_cached.onnx.part" "models\quant_raw\codec_decoder_cached.onnx" >nul || set FAIL=1 )
if %FAIL%==0 ( echo. & echo ALL DONE. Next: copy the whole folder to the server, then run: bash run.sh ) else ( echo. & echo SOME FILES FAILED. Run this file again to continue. )
pause
