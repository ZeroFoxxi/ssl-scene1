"""按两个模型自带的 checksums.json 核对大小和 SHA256。用法：python check_files.py models"""
import hashlib
import json
import sys
from pathlib import Path

bad = []
for d in ("float", "quant_raw"):
    root = Path(sys.argv[1]) / d
    done = root / ".checked"
    if done.exists():
        print(d, "已核对过")
        continue
    spec = json.loads((root / "checksums.json").read_text())
    spec = spec.get("files", spec)
    n = 0
    for name, s in spec.items():
        if not isinstance(s, dict) or "sha256" not in s or name == "codec_decoder.onnx":      # 这个文件默认模式不用，没有下载
            continue
        f = root / name
        if not f.exists() or f.stat().st_size != s["bytes"]:
            bad.append(f"{f}（没有或没下载完）")
            continue
        h = hashlib.sha256()
        with f.open("rb") as g:
            for b in iter(lambda: g.read(8 << 20), b""):
                h.update(b)
        if h.hexdigest() != s["sha256"]:
            bad.append(f"{f}（内容不对）")
        n += 1
    if not any(str(root) in b for b in bad):
        done.touch()
        print(f"{d}：{n} 个文件与官方校验值一致")
if bad:
    sys.exit("这些文件有问题，删掉后重新下载：\n  " + "\n  ".join(bad))
