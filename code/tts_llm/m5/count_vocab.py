"""M5 文本词表：只含中文 / 英文（ASCII）/ 标点的 token 有多少，按字符集裁剪能省多少。

用法：python -I count_vocab.py <M5 tokenizer.json>
（HF ASLP-lab/M5-TTS 的 tokenizer/tokenizer.json，Llama 3 字节级 BPE 128,000 + 新增 1,992）

按字符集裁剪对中英文输入不改变分词结果（中英文文本只会合并出这些 token），所以不用重训；
按“常用词”再裁会改变分词，模型输入就变了，不算无损。

结果（2026-12-22）：
  中文 4,425 / ASCII 97,846 / 单字节或半个字符 1,352 / 其他语言 24,377；新增 1,992
  保留 105,615 / 129,992 → 嵌入表 66.6M → 54.1M（只省 12.5M，约 19%）
"""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
vocab = d["model"]["vocab"]
added = d.get("added_tokens", [])

# GPT-2 / Llama 3 字节级 BPE 的字节 ↔ 字符映射
bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
cs = bs[:]
n = 0
for b in range(256):
    if b not in bs:
        bs.append(b)
        cs.append(256 + n)
        n += 1
u2b = {chr(c): b for b, c in zip(bs, cs)}


def decode(tok):
    try:
        return bytes(u2b[ch] for ch in tok).decode("utf-8")
    except (KeyError, UnicodeDecodeError):
        return None  # 单字节或半个多字节字符


def is_cjk(c):
    return ("\u4e00" <= c <= "\u9fff" or "\u3400" <= c <= "\u4dbf" or "\uf900" <= c <= "\ufaff"
            or "\U00020000" <= c <= "\U0002ffff")


ZH_PUNCT = set("，。！？、；：“”‘’（）《》【】—…·～「」『』﹏")
cnt = {"zh": 0, "ascii": 0, "byte": 0, "other": 0}
for tok in vocab:
    s = decode(tok)
    if s is None:
        cnt["byte"] += 1
    elif any(is_cjk(c) or c in ZH_PUNCT for c in s) and all(is_cjk(c) or c in ZH_PUNCT or ord(c) < 128 for c in s):
        cnt["zh"] += 1
    elif all(ord(c) < 128 for c in s):
        cnt["ascii"] += 1
    else:
        cnt["other"] += 1

keep = cnt["zh"] + cnt["ascii"] + cnt["byte"] + len(added)
total = len(vocab) + len(added)
print(cnt, "added", len(added))
print(f"keep {keep} / {total}; table {total * 512 / 1e6:.1f}M -> {keep * 512 / 1e6:.1f}M params")
