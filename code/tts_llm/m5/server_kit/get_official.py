"""从 M5-TTS 官方仓库的压缩包（或已解压的文件夹）里取出推理要用的 3 个文件，放到 M5-TTS/。用法：python get_official.py"""
import hashlib
import sys
import zipfile
from pathlib import Path

FILES = {"infer_onnx.py": "aa29043b8ecc34ddcb1501966a9394f08d8180583e8ed620f6b20777e73fe523", "text_normalization.py": "a4f1415e4524fecb117fbd757e9a5414cd5c35e5470c9ffaaa3085226408a7d0", "assets/aslp_default_voice.wav": "9498ad160d3e57bb74926413a30d746b50272e83ed01083b7190e6a590d8c3f2"}
URL = "https://github.com/ASLP-lab/M5-TTS/archive/7b82cece14214243c444ae857260b60f41c169b7.zip"

found = {}
for d in (Path("."), Path("..")):
    for z in d.glob("M5-TTS*.zip"):
        try:
            with zipfile.ZipFile(z) as f:
                for n in f.namelist():
                    short = n.split("/", 1)[-1]
                    if short in FILES:
                        found.setdefault(short, f.read(n))
        except zipfile.BadZipFile:
            print(f"{z} 没有传完或者损坏，请重新上传")
    for p in d.glob("M5-TTS-*/**/infer_onnx.py"):
        for n in FILES:
            if (p.parent / n).is_file():
                found.setdefault(n, (p.parent / n).read_bytes())
bad = [n for n, h in FILES.items() if n not in found or hashlib.sha256(found[n]).hexdigest() != h]
if bad:
    sys.exit(f"缺少 M5-TTS 官方脚本（{', '.join(bad)}）。下载这个压缩包，放到运行包旁边，不用解压：\n  {URL}")
for n, b in found.items():
    p = Path("M5-TTS") / n
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)
print("官方脚本已就位")
