# -*- coding: utf-8 -*-
"""会议中屏 3D 选型网页：由 _build/meeting3d_src.html（联网版，three.js 走 CDN，与在线页面相同）生成离线单文件版。
把 three.js r128 与 OrbitControls（MIT 许可，_build/vendor/）内嵌进页面，断网 / 公司网络屏蔽外网 CDN 时也能直接双击打开。
运行：python _build/build_meeting3d_offline.py → 01_场景一_摄像头声源定位/方案选型/会议中屏3D选型.html
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "01_场景一_摄像头声源定位", "方案选型", "会议中屏3D选型.html")
CDN = {'<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>': "three-r128.min.js",
       '<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>': "three-r128-OrbitControls.js"}


def main():
    src = open(os.path.join(HERE, "meeting3d_src.html"), encoding="utf-8").read()
    for tag, fn in CDN.items():
        js = open(os.path.join(HERE, "vendor", fn), encoding="utf-8").read()
        assert src.count(tag) == 1 and "</script" not in js.lower(), fn
        src = src.replace(tag, "<script>\n" + js + "\n</script>")
    head = ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n</head>\n<body>\n')
    open(OUT, "w", encoding="utf-8").write(head + src + "\n</body>\n</html>\n")
    print(OUT, round(os.path.getsize(OUT) / 1024), "KB")


if __name__ == "__main__":
    main()
