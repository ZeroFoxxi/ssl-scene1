"""同一段输入（方言标记 + 文字 + 参考音 + 一段已生成的声音码），比较官方 ONNX 与官方 PyTorch 的主干输出和第 1 个码的概率。
用法：python check_onnx_vs_torch.py <官方仓库> <ONNX 浮点文件夹> <PyTorch 模型文件夹> <codec 文件夹> <任务 jsonl> <声音码目录> [条数]"""
import contextlib, io, json, sys, warnings
from pathlib import Path
import numpy as np, torch
warnings.filterwarnings("ignore")
repo, onnx_dir, pt, codec, tasks, codes_dir = sys.argv[1:7]
n = int(sys.argv[7]) if len(sys.argv) > 7 else 3
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "quant"), str(Path(repo).resolve())]
from run_compare import load_runtime
infer_onnx, state = load_runtime(repo)
from inference import M5TTS, prepare_prompt
from text_normalization import normalize_text
on = infer_onnx.M5Onnx(onnx_dir, threads=2)
g = M5TTS.from_pretrained(pt, codec=codec, device="cpu", attention="sdpa", local_files_only=True).generator
net = g._model
for t in [json.loads(l) for l in open(tasks, encoding="utf-8")][:n]:
    gen = np.load(Path(codes_dir) / f"{t['id']}.npz")["codes"].astype(np.int64)
    text = t["ref_text"].strip() + normalize_text(t["text"], lang=t["lang"], accent=t["accent"]).strip()
    ref = on.encode_reference(infer_onnx.read_reference(t["ref"]))
    with torch.inference_mode(), contextlib.redirect_stdout(io.StringIO()):
        x, m = g._tokenize_text_segment(text, 0, t["accent"], t["lang"], None)
        ax, am = g._tokenize_audio(prepare_prompt(t["ref"], 24000, device="cpu"))
    same_ref = np.mean(ax[:-1, :-1].numpy() - 1 == ref) if len(ax) - 1 == len(ref) else f"长度不同 {len(ax) - 1} / {len(ref)}"
    codes = torch.from_numpy(np.concatenate([ref, gen]) + 1)
    x = torch.cat([x, torch.cat([codes, torch.zeros(len(codes), 1, dtype=torch.long)], 1)])[None]
    m = torch.cat([m, torch.cat([torch.ones_like(codes).bool(), torch.zeros(len(codes), 1).bool()], 1)])[None]
    with torch.inference_mode():
        h = (net._embed_tokens(x) * m[..., None]).sum(2)
        ht = net.backbone(hidden_states=h, position_ids=torch.arange(h.shape[1])[None], attention_mask=None)
    emb = h[0].numpy().astype(np.float32)[None]
    past = np.empty((on.meta["layers"], 2, 1, on.meta["kv_heads"], 0, on.meta["head_dim"]), np.float32)
    worst = pw = 0
    for end in np.linspace(h.shape[1] - len(gen), h.shape[1], 12).astype(int):     # 在 12 个位置比较
        ho = on.sessions["backbone"].run(None, dict(hidden=emb[:, :end], positions=np.arange(end)[None], past=past))[0]
        a = ht[0, end - 1]
        worst = max(worst, float(np.linalg.norm(ho[0] - a.numpy()) / np.linalg.norm(a.numpy())))
        with torch.inference_mode():
            pa, pb = [torch.softmax(net.codebook0_head(v[None].float())[0] / 0.9, -1) for v in (a, torch.from_numpy(ho[0]))]
        pw = max(pw, float((pa - pb).abs().max()))
    print(f"{t['id']}: 参考音编码一致率 {same_ref}；主干输出最大相对误差 {worst:.2e}；第 1 个码概率最大差 {pw:.2e}")
