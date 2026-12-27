"""M5-TTS 单句推理：输入一句话，输出一段语音（只用 CPU，不联网）。

在 m5_onnx_compare 文件夹里运行（先跑过一次 bash run.sh，模型和 Python 才准备好）：

  ./python/bin/python3 -I infer.py "大家好，这是一句测试语音。"
  ./python/bin/python3 -I infer.py "今日天气好好。" --accent 粤语
  ./python/bin/python3 -I infer.py "换成我的声音。" --prompt-wav my.wav --prompt-text "my.wav 里说的那句话"

推理用官方 infer_onnx.py 的 M5Onnx 类，加载方式与 run_compare.py 相同。
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code"))
ACCENTS = {"普通话": "", "粤语": "yue", "四川话": "chuan"}
MODELS = {"quant_full": "全部量化 460 MB", "quant": "第三方量化 628 MB", "float": "官方浮点 1400 MB"}


def main():
    ap = argparse.ArgumentParser(description="M5-TTS 单句推理")
    ap.add_argument("text", help="要合成的一句话；数字请写成汉字")
    ap.add_argument("--model", choices=MODELS, default="quant_full", help="；".join(f"{k}：{v}" for k, v in MODELS.items()))
    ap.add_argument("--accent", choices=ACCENTS, default="普通话")
    ap.add_argument("--lang", default="Chinese", help="Chinese 或 English")
    ap.add_argument("--prompt-wav", default=str(ROOT / "M5-TTS/assets/aslp_default_voice.wav"), help="参考录音，决定用谁的声音")
    ap.add_argument("--prompt-text", default="猪携带该疾病，然后通过蚊子传染给人类。", help="参考录音里说的话，要一字不差")
    ap.add_argument("--out", default=str(ROOT / "out/infer.wav"))
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1234)
    a = ap.parse_args()
    if a.lang == "Chinese" and re.search(r"\d", a.text):
        print("提醒：这里没有数字转汉字的组件，数字可能读错，请改写成汉字。")

    if not (ROOT / "models" / a.model / "backbone.onnx").is_file() or not (ROOT / "M5-TTS/infer_onnx.py").is_file():
        sys.exit("模型还没有准备好：先在这个文件夹里运行一次 bash run.sh")
    if not Path(a.prompt_wav).is_file():
        sys.exit(f"找不到参考录音：{a.prompt_wav}")
    import soundfile as sf
    from run_compare import load_runtime
    infer_onnx, state = load_runtime(ROOT / "M5-TTS")
    state["accent"] = ACCENTS[a.accent]
    model = infer_onnx.M5Onnx(str(ROOT / "models" / a.model), threads=a.threads)
    pcm = model.infer(a.text, a.prompt_wav, a.prompt_text, lang=a.lang, seed=a.seed)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out, pcm, model.sample_rate, subtype="PCM_16")
    s = model.stats
    print(f"模型：{MODELS[a.model]}　语音 {s['audio_s']:.1f} 秒　每生成 1 秒语音用时 {s['rtf']:.2f} 秒" + ("" if s["eos"] else "　（没有正常结束，可能被截断）"))
    print(f"已保存：{a.out}")


if __name__ == "__main__":
    main()
