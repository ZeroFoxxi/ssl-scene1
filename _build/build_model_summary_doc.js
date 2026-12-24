// 三个任务的“数据、模型、方法、来源”（Word，1 页）。声源定位取自 scene1-nn-v0 分支训练进展记录，TTS 取自 code/tts_llm/m5/quant/README.md。
// 用法：node _build/build_model_summary_doc.js <输出.docx>
const { para, title, h2, table, save } = require("./docx_common.js");
const T = rows => table([1300, 8566], [["项目", "内容"], ...rows]);
save("模型总结：数据、模型、方法、来源", [
  title("模型总结：数据、模型、方法、来源", "耳机声源定位 | 会议中屏声源定位 | TTS | 2026-12-24"),
  h2("1. 耳机声源定位（自己训练）：判断刚开口的人在哪个方向"),
  T([["数据", "6 万条仿真声音，人声用 LibriSpeech 英文朗读。训练 40 人，验证、测试各另外 20 人"],
    ["模型", "CRNN，0.22M 参数。输入两耳共 4 个麦克风，输出 360° 方向，每 5° 一个"],
    ["方法", "听开口前、后各 0.5 秒，减去原来的背景声，用麦克风之间的相位差判断新声音的方向"],
    ["来源", "模型和仿真代码都是自己写的；人声来自 [LibriSpeech](https://www.openslr.org/12)（CC BY 4.0）"]]),
  h2("2. 会议中屏声源定位（自己训练）：判断新开口的人在哪，上一位是否还在说"),
  T([["数据", "6 万条仿真会议室声音，人声也用 LibriSpeech，训练、验证各 40 人。测试 800 条，用中英文合成语音。真实录音 RealMAN 只用在单人版模型的微调和测试"],
    ["模型", "两个模型：两人版 CRNN，0.29M 参数；IPDnet2，0.39M 参数。输入都是 6 个麦克风排成一排，总长 17.5 cm【待确认】"],
    ["方法", "听开口前 1 秒、后 0.5 秒，用麦克风之间的相位差，区分新开口的人和还在说的上一位"],
    ["来源", "CRNN 自己写；IPDnet2 参照 [FN-SSL](https://github.com/Audio-WestlakeU/FN-SSL)（MIT）重写，从零训练；仿真用 [pyroomacoustics](https://github.com/LCAV/pyroomacoustics)（MIT）；数据来自 [LibriSpeech](https://www.openslr.org/12)、[RealMAN](https://github.com/Audio-WestlakeU/RealMAN)（都是 CC BY 4.0）"]]),
  h2("3. TTS（没有训练，用开源模型）：把文字念成指定的声音"),
  T([["数据", "没有训练数据，只有测试数据：自己写的 13 句；Seed-TTS-Eval 中文 100 句；WSC-Eval 四川话 100 句"],
    ["模型", "M5-TTS，0.31B 参数。对比三个版本：官方浮点 1400 MB、第三方量化 628 MB、全部 8 位权重 460 MB"],
    ["方法", "输入文字和一段参考录音，用录音里的声音念出来。量化时把主要权重压到 8 位、卷积用 fp16；第三方没量化的编码器和音频表由我们补上。三个版本用同样的输入对比"],
    ["来源", "官方[浮点模型](https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX)和[第三方量化模型](https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite)（都是 Apache-2.0）；[官方推理代码](https://github.com/ASLP-lab/M5-TTS)（许可【待确认】）；测试数据 [Seed-TTS-Eval](https://github.com/BytedanceSpeech/seed-tts-eval)、[WSC-Eval](https://huggingface.co/datasets/ASLP-lab/WSC-Eval)；对比和补量化的脚本自己写"]]),
], process.argv[2]);
