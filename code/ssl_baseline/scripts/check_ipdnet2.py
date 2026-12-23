# -*- coding: utf-8 -*-
"""核对我们重写的 IPDnet2（ssl_baseline/ipdnet2.py）与官方代码：装入官方 Small 预训练模型，同一输入比较输出。
运行：python scripts/check_ipdnet2.py --dir <官方仓库>/IPDnet2 """
import argparse, os, sys
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ssl_baseline import ipdnet2 as I
from ssl_baseline.ipdnet2_adapter import IPDnet2Localizer

ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); a = ap.parse_args()
torch.manual_seed(0)
off = IPDnet2Localizer(a.dir, n_threads=1)
mine = I.IPDnet2(n_mic=5, size="small").eval()
mine.load_state_dict(off.net.state_dict(), strict=True)
x = torch.randn(1, 5, 24000)
with torch.no_grad():
    st = torch.stack([torch.stft(x[0, c], 512, 320, 512, window=torch.hann_window(512), center=True, return_complex=True) for c in range(5)])[None]
    mu = off._norm(st.abs(), sample_length=249)
    f0 = torch.cat([st.real / (mu + 1e-6), st.imag / (mu + 1e-6)], 1)[:, :, 1:257].float()
    f1 = I.net_input(x)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        y0 = off.net(f0)                                     # 1 x T x 512 x 4 x 2
    raw = mine(f1).permute(0, 1, 4, 3, 5, 2).reshape(1, y0.shape[1], 256, 16)      # 每个频点的 16 个输出
    # 官方把这 16 个数先按轨迹分成 2 组，再顺次铺成 512 行（频点 0–127 的输出对应实部、128–255 对应虚部）；我们改为每个频点输出自己的实、虚部
    y1 = raw.reshape(1, -1, 256, 2, 8).permute(0, 1, 3, 2, 4).reshape(1, -1, 2, 512, 4).permute(0, 1, 3, 4, 2)
print("输入最大差", float((f0 - f1).abs().max()), "| 输出最大差", float((y0 - y1).abs().max()), "| 输出幅度", float(y0.abs().mean()))
for n, m, z in (("small 5 麦", 5, "small"), ("tiny 5 麦", 5, "tiny"), ("tiny 6 麦", 6, "tiny")):
    print(n, sum(p.numel() for p in I.IPDnet2(m, z).parameters()))
