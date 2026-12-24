"""同一批句子分别用浮点版和量化版 M5 合成，输出 wav 和统计表。

用法（先运行 prepare_models.py，并把官方仓库 git clone 到本地）：
  python run_compare.py --repo M5-TTS --models models --out out

推理流程直接用官方 infer_onnx.py 的 M5Onnx 类，两个版本只有模型文件夹不同；
唯一的改动是把方言标记填进提示词（官方 ONNX 入口没有开放方言参数，格式与 PyTorch 版 conditioning.py 相同）。
"""
import argparse
import csv
import json
import sys
from pathlib import Path


def load_runtime(repo):
    sys.path.insert(0, str(Path(repo).resolve()))
    import infer_onnx
    import text_normalization
    original = text_normalization.normalize_text

    def normalize(text, *, lang="Chinese", accent=None, cache_dir=None):
        try:
            return original(text, lang=lang, accent=accent, cache_dir=cache_dir)
        except ImportError:      # Windows 上 pynini 不好装；测试句已写成汉字，不做数字转写也不影响
            return text
    text_normalization.normalize_text = normalize
    state = {"accent": ""}

    def conditioned_text(text, lang):
        return ("<|caption_begin|><|caption_end|>"
                f"<|accent_begin|>{state['accent']}<|accent_end|>"
                "<|speaker_start|>None<|speaker_end|>"
                f"<|lang_begin|>{lang}<|lang_end|>{text}")
    infer_onnx.conditioned_text = conditioned_text
    return infer_onnx, state


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="M5-TTS")
    ap.add_argument("--models", default="models")
    ap.add_argument("--versions", nargs="+", default=["float", "quant"])
    ap.add_argument("--out", default="out")
    ap.add_argument("--only", nargs="+", help="只跑这些编号的句子，如 yue1 en1")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--prompt-wav")
    ap.add_argument("--prompt-text", default="猪携带该疾病，然后通过蚊子传染给人类。")
    a = ap.parse_args()
    import soundfile as sf
    from sentences import SENTENCES
    infer_onnx, state = load_runtime(a.repo)
    wav = a.prompt_wav or str(Path(a.repo) / "assets/aslp_default_voice.wav")
    rows = []
    for version in a.versions:
        model = infer_onnx.M5Onnx(str(Path(a.models) / version), threads=a.threads)
        folder = Path(a.out) / version
        folder.mkdir(parents=True, exist_ok=True)
        for name, accent, lang, text in SENTENCES:
            if a.only and name not in a.only:
                continue
            state["accent"] = accent or ""
            pcm = model.infer(text, wav, a.prompt_text, lang=lang, seed=a.seed)
            sf.write(folder / f"{name}.wav", pcm, model.sample_rate, subtype="PCM_16")
            s = model.stats
            rows.append(dict(version=version, name=name, seconds=round(s["audio_s"], 2), stopped=s["eos"],
                             rtf=round(s["rtf"], 2), text=text))
            print(rows[-1], flush=True)
    with open(Path(a.out) / f"summary_{'_'.join(a.versions)}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    json.dump(rows, open(Path(a.out) / f"summary_{'_'.join(a.versions)}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
