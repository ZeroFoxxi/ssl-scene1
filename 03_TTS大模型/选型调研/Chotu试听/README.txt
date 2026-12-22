Chotu-TTS 试听

直接打开 Chotu_TTS_listen.html（单个文件约 0.7 MB，音频以 64 kbps MP3 内嵌，各条统一了响度）。

本文件夹的 wav 为原始输出（24 kHz、单声道、16 bit，未做后处理）：
  1_official_female.wav / 3_official_male.wav   Chotu 官网样例（作者生成）
  2_ours_female.wav / 4_ours_male.wav           同一句，Chotu INT8 0.99 MB（我们生成，官方默认流式设置）
  5_female_long.wav / 6_male_greeting.wav       我们选的句子，Chotu INT8（我们生成）
  kokoro_*.wav                                  同样 4 句，老师模型 Kokoro-82M（我们生成，同名音色）

生成脚本：code/tts_llm/chotu/gen_samples.py、compare_official.py、gen_kokoro.py；网页：_build/build_chotu_listen_page.py
