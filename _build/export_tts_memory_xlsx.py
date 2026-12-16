"""从《TTS大模型推理算子分析.xlsx》导出只含“内存(最大feature map)”页的单独文件。

先运行 build_tts_operator_xlsx.py 和 plot_tts_operator_figs.py，再运行本脚本。
"""
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "03_TTS大模型" / "算子分析" / "TTS大模型推理算子分析.xlsx"
DST = ROOT / "03_TTS大模型" / "算子分析" / "TTS三模型推理内存估算.xlsx"
SHEET = "内存(最大feature map)"

wb = load_workbook(SRC, rich_text=True)
for name in wb.sheetnames:
    if name != SHEET:
        del wb[name]
ws = wb[SHEET]
ws.title = "最大feature map"
ws.sheet_properties.tabColor = "134074"
ws.sheet_view.tabSelected = True
wb.active = 0
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(DST)
print("saved", DST)
