Chotu-TTS 试听样例（v0.3 官方 INT8 模型，0.99 MB）

格式：24 kHz、单声道、16 bit WAV。模型只支持英文，所以没有中文样例。

一、我们生成（同样两句话，女声 af_heart、男声 am_michael）
  1_female_greeting.wav   3.9 秒   Hello, I'm your voice assistant. What can I do for you today?
  2_female_long.wav       8.9 秒   Please dim the living room lights, set the air conditioner to twenty-six degrees, play some relaxing music, and remind me to leave in ten minutes.
  3_male_greeting.wav     4.2 秒   同 1
  4_male_long.wav        10.1 秒   同 2

  生成条件：官方推理代码的默认流式设置（首块 2 个音素，之后每块多 8 个），服务器 CPU 单线程，首包约 9 ms（实测）。
  未做任何后处理。
  检查：用英文语音识别（Whisper small.en）转写，4 条每个词都对（识别结果把数字写成阿拉伯数字，不算错）。

二、作者官方样例（从模型主页下载，句子由作者选定，作者称未经编辑）
  5_official_female.wav   6.0 秒   af_heart：Good morning everyone, welcome back to the show, today we have a really interesting story to share.
  6_official_male.wav     6.6 秒   am_michael：Wait a second, did you really think a tiny neural network could sound this clear on a normal laptop?
  （文本为语音识别结果，主页未给原文）

模型主页：https://huggingface.co/KingNish/Chotu-TTS-v0.3（许可证 Apache-2.0）
