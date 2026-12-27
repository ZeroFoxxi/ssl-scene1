# 声源定位实习工作仓库

华为新加坡音视频芯片算法组实习的个人工作仓库，三个项目：会议中屏声源定位、HiFocus Bud 耳机摄像头声源定位、TTS（少部分精力）。

> **可以直接发出去的总结：[`记录/周报/工作总结（截至12-27）.docx`](<./记录/周报/工作总结（截至12-27）.docx>)。**
> **自己查全部成果先看 [`00_工作总览.md`](./00_工作总览.md)**：做了什么、结论、成果文件、对应代码、还没做完的。
> 新会话再读 [`记录/00_交接说明（网页继续用）.md`](<./记录/00_交接说明（网页继续用）.md>)；按周的进展见 [`记录/实习工作记录.md`](./记录/实习工作记录.md)。

## 目录

```
├── 00_工作总览.md / .docx            全部工作、成果与代码对照
├── 01_场景一_摄像头声源定位/          会议中屏。先看其中的 README。最外层放现在用的：技术方案、模型说明、讨论 PPT、训练记录、WeLink 草稿
│   ├── 调研报告（从大往小）/          价值 → 竞品 → 阵列 → 算法，01–07
│   ├── 竞品调研/                      竞品详表、学术方法统计、公开参照方案、调研清单；旧版/
│   ├── 专题与完整版/                  技术方案完整版、麦克风专题结论卡、2 麦总结
│   ├── 方案选型/                      11 月初到 12-04 的 PPT（多数已被技术方案取代）
│   ├── 技术总结/                      11-25 声源定位 + 波束成形技术总结
│   ├── 汇报存档/                      12-22 周进展 PPT
│   ├── 训练数据/                      训练数据方案、会议室实录采集方案
│   └── 资料/                          mentor 的 PPT 文字版等
├── 02_耳机声源定位/                   HiFocus Bud。先看其中的 README。最外层放现在用的：技术方案、模型说明、训练记录、WeLink 草稿
│   ├── 调研报告（从大往小）/          竞品、阵列、算法、苹果专利核查
│   ├── 仿真与设计记录/                11 月的仿真说明与设计文档
│   ├── 早期PPT/                       11 月的 PPT
│   ├── 汇报存档/                      已发给 mentor 的版本
│   ├── 专题与完整版/                  技术方案完整版、结论卡
│   ├── 服务器结果/                    服务器贴回的数据
│   └── 资料/
├── 03_语音合成TTS/                    M5-TTS 模型说明与早期资料；TTS 主要内容在 tts-llm 分支的 03_TTS大模型/
├── code/ssl_baseline/                会议中屏代码；server_kit/ 为 GPU 服务器脚本
├── code/earbud_ssl/                  耳机代码；server_kit/ 为 GPU 服务器脚本
├── code/server_package/              给同事取的服务器代码包：说明、自检、安装脚本
├── figures/                          仿真图、框图、竞品图
├── 记录/                              工作记录、mentor 沟通、周报、阶段小结、自用学习、计划与节点
└── _build/                           生成 PPT / Word / PDF / 图的脚本
```

## 运行代码

```bash
cd code/ssl_baseline && pip install -r requirements.txt
python tests/test_basic.py                   # 会议中屏单元测试
cd ../earbud_ssl && python tests/test_basic.py   # 耳机单元测试
```

训练、评测各用哪个脚本见总览第 6 节；服务器上的用法见 [`code/ssl_baseline/server_kit/README.md`](./code/ssl_baseline/server_kit/README.md)。

依赖说明：numpy 与 pyroomacoustics 版本要匹配。numpy 2.x 用最新版 pyroomacoustics；numpy 1.x 用 `pyroomacoustics==0.7.4`，否则可能段错误。

## 重新生成材料

脚本默认输出到对应的文件夹（部分脚本可用环境变量 `OUT_DIR` 改位置）。需要 Node（pptxgenjs）、Python（openpyxl、python-docx）和 pandoc；部分脚本用到 pptx skill 的 `apply_theme.js`，路径由环境变量 `PPTX_SKILL` 指定。

```bash
python _build/build_work_overview.py         # 工作总览 Word
python _build/build_server_package.py <输出 zip>   # 服务器代码包（取已提交的版本）
python _build/build_model_docs.py            # 三份模型说明、工作总结
python _build/build_mic_topic_docx.py        # 两份技术方案
python _build/build_ssl_decision_deck.py     # 声源定位方案讨论 PPT
python _build/build_meeting_weekly_ppt.py    # 会议中屏周进展 PPT
```
