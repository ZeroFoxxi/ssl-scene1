Chotu-TTS 试听样例（v0.3）

格式：24 kHz、单声道、16 bit WAV，均未做后处理。模型只支持英文，所以没有中文样例。
“我们”的音频都用 0.99 MB 的 INT8 模型、官方推理代码的默认流式设置生成（服务器 CPU 单线程，首包约 9 ms，实测）。

一、同一句话：作者官网样例 vs 我们生成（音色相同）
  1_official_female.wav   6.0 秒   官网样例，女声 af_heart
  2_ours_female.wav       6.1 秒   我们生成，同一句
      Good morning everyone, welcome back to the show. Today we have a really interesting story to share.
  3_official_male.wav     6.6 秒   官网样例，男声 am_michael
  4_ours_male.wav         6.6 秒   我们生成，同一句
      Wait a second, did you really think a tiny neural network could sound this clear on a normal laptop?

  官网样例的句子由作者选定，主页称未经编辑，没写用的是哪个精度的模型。
  客观对比（实测）：两句时长差不超过 0.05 秒；梅尔倒谱失真（MCD，DTW 对齐）官网 vs 我们 9.4–12.6 dB，
  与我们自己换设置（整句 / 流式、FP32 / INT8）之间的 7.1–12.7 dB 相当，远小于同一句换音色的 58.8–60.4 dB（此 MCD 用 80 维梅尔谱算，只作相对比较）。
  说明官网样例就是同一模型、同一音色的正常输出（判断）；听感差别以试听为准。

二、我们自己选的句子（对话助手场景）
  5_female_long.wav       8.9 秒   Please dim the living room lights, set the air conditioner to twenty-six degrees, play some relaxing music, and remind me to leave in ten minutes.
  6_male_greeting.wav     4.2 秒   Hello, I'm your voice assistant. What can I do for you today?

检查：用英文语音识别（Whisper small.en）转写，我们生成的 4 条每个词都对（数字被写成阿拉伯数字，不算错）。

模型主页：https://huggingface.co/KingNish/Chotu-TTS-v0.3（许可证 Apache-2.0）
