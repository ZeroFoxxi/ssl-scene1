"""三份模型说明（会议中屏、HiFocus Bud 耳机、M5-TTS）和工作总结：Markdown → Word（沿用技术方案的排版规范）。

用法：python _build/build_model_docs.py
输入 / 输出：各项目文件夹下的“…_模型说明（…来源）.md”，以及 记录/周报/工作总结（截至12-27）.md；输出同名 .docx
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mic_topic_docx import convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOCS = [
    ("01_场景一_摄像头声源定位/会议中屏声源定位_模型说明（训练数据与代码来源）.md", "会议中屏声源定位：模型、训练数据与代码来源"),
    ("02_耳机声源定位/HiFocus Bud耳机声源定位_模型说明（训练数据与代码来源）.md", "HiFocus Bud 耳机声源定位：模型、训练数据与代码来源"),
    ("03_语音合成TTS/M5-TTS_模型说明（测试数据与代码来源）.md", "M5-TTS：模型、测试数据与代码来源"),
    ("记录/周报/工作总结（截至12-27）.md", "工作总结：声源定位与 TTS"),
]

if __name__ == "__main__":
    for rel, title in DOCS:
        src = ROOT / rel
        convert(src, src.with_suffix(".docx"), title)
