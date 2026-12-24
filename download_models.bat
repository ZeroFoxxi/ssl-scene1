@echo off
setlocal
cd /d "%~dp0"
mkdir M5-TTS\assets 2>nul
mkdir models\float 2>nul
mkdir models\quant_raw 2>nul
set FAIL=0
set N=0
call :get "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/infer_onnx.py" "M5-TTS\infer_onnx.py"
call :get "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/text_normalization.py" "M5-TTS\text_normalization.py"
call :get "https://raw.githubusercontent.com/ASLP-lab/M5-TTS/7b82cece14214243c444ae857260b60f41c169b7/assets/aslp_default_voice.wav" "M5-TTS\assets\aslp_default_voice.wav"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/manifest.json" "models\float\manifest.json"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/checksums.json" "models\float\checksums.json"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_cached.json" "models\float\codec_cached.json"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_identity.json" "models\float\codec_identity.json"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/tokenizer.json" "models\float\tokenizer.json"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/audio_embeddings.npy" "models\float\audio_embeddings.npy"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/backbone.onnx" "models\float\backbone.onnx"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_encoder.onnx" "models\float\codec_encoder.onnx"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/text_embeddings.npy" "models\float\text_embeddings.npy"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/depth_frame.onnx" "models\float\depth_frame.onnx"
call :get "https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX/resolve/6a009494173b36257c1dc8611625956de08b27f3/codec_decoder_cached.onnx" "models\float\codec_decoder_cached.onnx"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/LICENSE" "models\quant_raw\LICENSE"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/NOTICE" "models\quant_raw\NOTICE"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/manifest.json" "models\quant_raw\manifest.json"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/checksums.json" "models\quant_raw\checksums.json"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_cached.json" "models\quant_raw\codec_cached.json"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_identity.json" "models\quant_raw\codec_identity.json"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/tokenizer.bin" "models\quant_raw\tokenizer.bin"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/backbone.onnx" "models\quant_raw\backbone.onnx"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/text_embeddings.qint8.bin" "models\quant_raw\text_embeddings.qint8.bin"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/depth_frame.onnx" "models\quant_raw\depth_frame.onnx"
call :get "https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite/resolve/0718f4d85d0ea81d87400e8c31d091ecaaa67b2e/codec_decoder_cached.onnx" "models\quant_raw\codec_decoder_cached.onnx"
echo.
if %FAIL%==0 (
  echo ALL DONE. Next: copy the whole folder to the server, then run: bash run.sh
) else (
  echo SOME FILES FAILED. Run this file again to continue.
)
pause
exit /b

:get
set /a N+=1
echo [%N%/25] %~2
if exist "%~2" exit /b 0
curl.exe -L --fail --retry 2 --connect-timeout 20 -C - -o "%~2.part" "%~1"
if not errorlevel 1 goto ok
echo curl failed, trying the system proxy, please wait...
powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; $w=New-Object Net.WebClient; $w.Proxy=[Net.WebRequest]::GetSystemWebProxy(); $w.Proxy.Credentials=[Net.CredentialCache]::DefaultCredentials; $w.DownloadFile('%~1', (Join-Path (Get-Location).Path '%~2.part'))"
if not errorlevel 1 goto ok
set FAIL=1
exit /b 1
:ok
move /y "%~2.part" "%~2" >nul
exit /b 0
