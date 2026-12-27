"""服务器代码包的小更新：README、三份说明文档、后来新增或改过的脚本（不含模型）。

用法：python _build/build_server_update.py 输出.zip
在服务器的 ssl_code/ 里解压：python3 -m zipfile -e 输出.zip .
说明文档里的“路径【待补】”换成相对说法，服务器上的副本不用再填。
"""
import sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "_build"))
from build_mic_topic_docx import convert  # noqa: E402

HERE = ("代码包 ssl_code/，路径【待补】", "代码包 ssl_code/（本说明在里面的 docs/）")
DOCS = [("meeting_model", "01_场景一_摄像头声源定位/会议中屏声源定位_模型说明（训练数据与代码来源）.md", *HERE),
        ("earbud_model", "02_耳机声源定位/HiFocus Bud耳机声源定位_模型说明（训练数据与代码来源）.md", *HERE),
        ("m5_tts_model", "03_语音合成TTS/M5-TTS_模型说明（测试数据与代码来源）.md", "服务器路径【待补】", "推理文件夹 m5_onnx_compare/，单独存放，不在代码包 ssl_code/ 里")]
CODE = ["code/tts_llm/m5/server_kit/infer.py", "code/ssl_baseline/scripts/plot_realman_replay_demo.py", "code/earbud_ssl/scripts/make_scene60_demo_video.py"]

if __name__ == "__main__":
    with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED) as z, tempfile.TemporaryDirectory() as d:
        z.write(ROOT / "code/server_package/README.md", "README.md")
        for name, src, old, new in DOCS:
            t = (ROOT / src).read_text(encoding="utf-8").replace("`ssl_code/`", "ssl_code/")
            assert t.count(old) == 1, (src, t.count(old))
            f = Path(d) / (name + ".md"); f.write_text(t.replace(old, new), encoding="utf-8")
            convert(f, f.with_suffix(".docx"), t.split("\n", 1)[0].lstrip("# "))
            z.write(f.with_suffix(".docx"), f"docs/{name}.docx")
        for c in CODE:
            z.write(ROOT / c, c)
