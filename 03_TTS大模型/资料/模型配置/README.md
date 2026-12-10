# TTS 模型配置与模型代码（从 Hugging Face 下载，2026-12-10）

本目录只放各仓库里的**小文本文件**（config / yaml / 模型代码 / README / merges），不含任何权重（.safetensors / .bin / .onnx / .pt）。
文件按 `<owner>__<repo>/<原路径>` 存放，来源为 `https://huggingface.co/<repo>/resolve/main/<path>`。

下面的数字全部摘自本目录已下载的文件（config.json / yaml / 模型代码 / model card）或 Hugging Face 仓库 API 返回的权重 metadata，未做推断；只在明确标注时才是换算结果。

---

## 1. Qwen/Qwen3-TTS-12Hz-0.6B-Base

**下载**：`README.md`、`config.json`、`generation_config.json`、`preprocessor_config.json`、`tokenizer_config.json`、`merges.txt`（1.6 MB）、`speech_tokenizer/config.json`、`speech_tokenizer/configuration.json`、`speech_tokenizer/preprocessor_config.json`
**跳过**：`vocab.json`（2 776 833 B > 2 MB）；权重 `model.safetensors`、`speech_tokenizer/model.safetensors`；`.gitattributes`

**参数量（仓库 API 的 safetensors metadata）**：合计 914 643 008（BF16），即约 0.91 B。按 config 逐层累加（talker 28 层 440.5M + 文本嵌入 311.2M + 文本投影 6.3M + 码本嵌入 / 输出头 6.3M + MTP 141.6M = 905.8M，余约 9M 为说话人编码器）正好对上，说明**不含** speech_tokenizer；该 tokenizer 单独仓库报 170 557 441 个 F32 参数（换算）。

架构：`Qwen3TTSForConditionalGeneration`，`model_type: qwen3_tts`，`tts_model_size: 0b6`，`tts_model_type: base`，transformers 4.57.3。

### talker（`talker_config`，model_type `qwen3_tts_talker`）
| 项 | 值 |
|---|---|
| 层数 num_hidden_layers | 28 |
| hidden_size | 1024（`text_hidden_size` 2048） |
| 注意力头 / KV 头 | 16 / 8（head_dim 128） |
| intermediate_size | 3072（hidden_act silu，RMSNorm eps 1e-6） |
| 码本数 num_code_groups | 16 |
| vocab_size（codec） | 3072；`text_vocab_size` 151936 |
| 位置编码 | mRoPE（`rope_scaling.interleaved: true`，`mrope_section [24,20,20]`，rope_theta 1e6），max_position_embeddings 32768 |
| 帧率相关 | `position_id_per_seconds: 13` |

特殊 token：`codec_pad_id 2148`、`codec_bos_id 2149`、`codec_eos_token_id 2150`、`codec_think_id 2154`、`codec_nothink_id 2155`、`codec_think_bos/eos 2156/2157`；`tts_pad/bos/eos = 151671/151672/151673`。`codec_language_id` 列出 10 种语言（中、英、德、意、葡、西、日、韩、法、俄）。

### code predictor（talker 内 `code_predictor_config`，即多码本预测头 MTP）
层数 5（`layer_types` 全为 full_attention）、hidden_size 1024、头 16 / KV 头 8（head_dim 128）、intermediate_size 3072、`num_code_groups 16`、`vocab_size 2048`、max_position_embeddings 65536、rope_theta 1e6、RMSNorm eps 1e-6。

### speaker encoder
`enc_dim 1024`，`sample_rate 24000`。

### 生成配置（`generation_config.json`）
talker：do_sample、temperature 0.9、top_p 1.0、top_k 50、repetition_penalty 1.05、max_new_tokens 8192；subtalker：do_sample、temperature 0.9、top_p 1.0、top_k 50。

---

## 2. Qwen/Qwen3-TTS-Tokenizer-12Hz

**下载**：`README.md`、`config.json`、`configuration.json`、`preprocessor_config.json`
**跳过**：权重 `model.safetensors`、`.gitattributes`

**参数量（仓库 API metadata）**：170 557 441（F32），约 0.17 B。
该 `config.json` 与上面 `Qwen3-TTS-12Hz-0.6B-Base/speech_tokenizer/config.json` **逐字节相同**。

架构 `Qwen3TTSTokenizerV2Model`，`model_type: qwen3_tts_tokenizer_12hz`。顶层：输入/输出采样率均 24000 Hz；`encode_downsample_rate = 1920`、`decode_upsample_rate = 1920`（24000/1920 = 12.5 Hz，与 model card "12.5 Hz、16 层多码本" 一致）；`encoder_valid_num_quantizers: 16`。

### encoder（`encoder_config`）
`_frame_rate 12.5`、sampling_rate 24000、单声道（audio_channels 1）；transformer 8 层、hidden_size 512、头 8 / KV 头 8（head_dim 64）、intermediate_size 2048、hidden_act gelu、sliding_window 250、rope_theta 1e4、norm_eps 1e-5；卷积部分 `num_filters 64`、kernel_size 7、last_kernel_size 3、residual_kernel_size 3、`num_residual_layers 1`、dilation_growth_rate 2、compress 2、因果卷积（`use_causal_conv: true`）、`upsampling_ratios [8,6,5,4]`（连乘 960，设计值）；量化：`num_quantizers 32`、`num_semantic_quantizers 1`、`codebook_size 2048`、`codebook_dim 256`、`vector_quantization_hidden_dimension 256`。

### decoder（`decoder_config`）
transformer 8 层、hidden_size 512、头 16 / KV 头 16（head_dim 64）、intermediate_size 1024、hidden_act silu、sliding_window 72、rope_theta 1e4、RMSNorm eps 1e-5、layer_scale 初值 0.01；`decoder_dim 1536`、`latent_dim 1024`；量化：`num_quantizers 16`、`num_semantic_quantizers 1`、`codebook_size 2048`、`semantic_codebook_size 4096`、`codebook_dim 512`；上采样：`upsample_rates [8,5,4,3]`（连乘 480）与 `upsampling_ratios [2,2]`（连乘 4）——两者相乘 1920，与顶层 `decode_upsample_rate 1920` 一致（换算）。

特征提取（`preprocessor_config.json`）：`EncodecFeatureExtractor`，feature_size 1，sampling_rate 24000，右侧 padding。

---

## 3. OpenMOSS-Team/MOSS-TTS-Nano

注意：该仓库名在 HF 上 **307 重定向到 `OpenMOSS-Team/MOSS-TTS-Nano-100M`**，文件取自重定向后的仓库。

**下载**：`README.md`、`config.json`、`__init__.py`、`configuration_moss_tts_nano.py`、`modeling_moss_tts_nano.py`、`gpt2_decoder.py`、`prompting.py`、`tokenization_moss_tts_nano.py`、`special_tokens_map.json`、`tokenizer_config.json`
**跳过**：权重 `pytorch_model.bin`（234 MB）、`tokenizer.model`（SentencePiece 二进制，非文本后缀）、`assets/images/*.png|jpg`、`.gitattributes`、`.gitignore`

**参数量**：model card 写 **0.1 B**（"only 0.1B parameters"，仓库名 `-100M`）；`pytorch_model.bin` 不是 safetensors，HF API 未给 metadata 参数量。

架构 `MossTTSNanoForCausalLM`，`model_type: moss_tts_nano`，`model_architecture: global_local_transformer`，dtype float32，transformers 4.57.1，默认 attn 为 flash_attention_2。

### 全局 transformer（`gpt2_config`，供 `MossTTSNanoGPT2Model` 用）
层数 `n_layer 12`、`n_embd 768`、头 `n_head 12`、`n_inner 3072`、`vocab_size 16384`、`n_positions / n_ctx 32768`、激活 `gelu_new`、LayerNorm eps 1e-5、`position_embedding_type: rope`（`rope_base 10000.0`）、dropout 全 0、`tie_word_embeddings: true`。

### 局部 transformer（码本内预测）
`local_transformer_layers: 1`（配置类默认值是 4，本模型 config 写 1），结构复用同一份 `gpt2_config`（只把 `n_layer` 改成 1），且 `local_transformer.wte` 被换成 `nn.Identity()`（见 `modeling_moss_tts_nano.py`）。

### 音频 token
`n_vq: 16`，`audio_codebook_sizes`：16 个 1024；`audio_vocab_size 1024`、`audio_pad_token_id 1024`；文本 `vocab_size 16384`、pad 3、`im_start/im_end = 4/5`、`audio_start/end = 6/7`、`audio_user_slot/audio_assistant_slot = 8/9`。
音频 tokenizer：`audio_tokenizer_type: moss-audio-tokenizer-nano`，`audio_tokenizer_pretrained_name_or_path: OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano`，`audio_tokenizer_sample_rate: 48000`。model card：输出 48 kHz、2 声道，支持 20 种语言。

本仓库 config/代码里**没有**写帧率、上采样倍数（这些在 tokenizer 仓库里）。

### 代码里用到的层 / 算子（按文件）
**`gpt2_decoder.py`**
- 层：`nn.Linear`（`fc_in`/`fc_out`、`c_attn` → 3×hidden、`c_proj`）、`nn.Embedding`（`wte`；`wpe` 仅在 absolute 位置编码时，rope 下为 `nn.Identity`）、`nn.LayerNorm`（`ln_1`/`ln_2`/`ln_f`，eps = `layer_norm_epsilon`）、`nn.Dropout`、`nn.ModuleList`、`nn.Identity`
- 归一化/激活：LayerNorm；激活取 `transformers.activations.ACT2FN[config.activation_function]`（本模型 = `gelu_new`）
- 注意力：`torch.nn.functional.scaled_dot_product_attention`（SDPA，支持 `is_causal`）与手写路径 `torch.matmul` + `torch.softmax` + `torch.matmul`；KV cache；packed sequence 的 position_ids 构造
- 位置编码：RoPE（`MossTTSNanoGPT2RotaryEmbedding`，`torch.einsum` 算 freqs，`apply_rotary_pos_emb`）；可选 absolute（`wpe`）
- 其他：`torch.dropout`、`torch.finfo`

**`modeling_moss_tts_nano.py`**
- 层：`nn.ModuleList`（`audio_embeddings`：每个码本一个 `nn.Embedding(codebook_size, hidden)`；`audio_lm_heads`：每个码本一个 `nn.Linear(hidden, codebook_size, bias=False)`）、`nn.Linear`（`text_lm_head`，bias=False）、`nn.Identity`（替换 local transformer 的 `wte`）
- 权重共享：`text_lm_head.weight` 与 `transformer.wte.weight` 绑定；每个 `audio_lm_heads[i].weight` 与 `audio_embeddings[i].weight` 绑定
- 采样/生成算子：`torch.softmax`、`torch.cumsum`、`torch.sort`、`torch.multinomial`（top-k / top-p）、repetition penalty；无额外卷积或归一化层
- 两级结构：`MossTTSNanoGPT2Model`（global）+ 同类 1 层（local）

**`configuration_moss_tts_nano.py` / `tokenization_moss_tts_nano.py` / `prompting.py` / `__init__.py`**：无神经网络层，仅配置校验、SentencePiece 文本分词器（`MossTTSNanoSentencePieceTokenizer`，model_max_length 16384）、prompt 模板与 auto class 注册。

---

## 4. OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano

**下载**：`README.md`、`config.json`、`__init__.py`、`configuration_moss_audio_tokenizer.py`、`modeling_moss_audio_tokenizer.py`、`model.safetensors.index.json`
**跳过**：权重 `model-00001-of-00001.safetensors`（87.9 MB）、`.gitattributes`

**参数量**：仓库 API 的 safetensors metadata = **21 969 664（F32）**；model card 写"约 22 M，其中 encoder 约 10.45 M、decoder 约 10.45 M、quantizer 约 1.07 M"（正文另一处写"约 20 million"）。

架构 `MossAudioTokenizerModel`，`model_type: moss-audio-tokenizer`，Cat（Causal Audio Tokenizer with Transformer）结构，model card 称"CNN-free、全因果 Transformer"。

### 采样率 / 帧率 / 上下采样
- `sample_rate` = `sampling_rate` = **48000 Hz**，`number_channels: 2`（立体声，`enable_channel_interleave: true`）
- `downsample_rate: 3840`；配置类 `frame_rate = sampling_rate / downsample_rate` = 12.5 Hz（model card 写"12.5 Hz、下采样 7 680 samples"，两者一致：3840 按每声道计；模型代码先把双声道交织成一路 96 000 点/秒，再按 7 680 折叠，96 000 / 7 680 = 12.5 Hz）
- `code_dim: 768`
- encoder 的 patch 倍数依次 240 → 2 → 2 → 2 → 4（连乘 = 7680，作用在双声道交织后的序列上，换算）；decoder 为 4 → 2 → 2 → 2 → 240（反向，连乘 7680）

### encoder（`encoder_kwargs`，5 个 PatchedPretransform + 4 个 Transformer 交替）
各 Transformer 段：`d_model 256`、`num_heads 4`、`dim_feedforward 1024`、`layer_scale 0.01`、`norm layer_norm`、`positional_embedding rope`（`max_period 10000`）、`causal: true`、`gating: none`、`conv_layout: true`；层数与输入/输出维度依次为
1) layers 4，in 240 → out 384，context 4.0 s
2) layers 2，in 768 → out 384，context 6.0 s
3) layers 2，in 768 → out 384，context 8.0 s
4) layers 4，in 768 → out 192，context 10.0 s
（`causal_transformer_context_duration: 10.0`）

### decoder（`decoder_kwargs`，与 encoder 镜像）
1) layers 4，in 192 → out 768，context 10.0 s
2) layers 2，in 384 → out 768，context 8.0 s
3) layers 2，in 384 → out 768，context 6.0 s
4) layers 4，in 384 → out 240，context 4.0 s
其余超参同 encoder（d_model 256、heads 4、ffn 1024、layer_scale 0.01、layer_norm、rope、causal）。config 另有 `reversed_decoder_kwargs`（与 encoder 的配置列表相同）。

### 量化器
`quantizer_type: rlfq`；`quantizer_kwargs`：`num_quantizers 16`、`codebook_size 1024`、`codebook_dim 8`、`rvq_dim 512`、`input_dim 768`、`output_dim 768`、quantizer_dropout 1.0、commitment_loss_weight 0.25、codebook_loss_weight 1.0。（配置类默认值是 num_quantizers 32、codebook_size 4096，本模型 config 覆盖为 16 / 1024。）
model card 评测表：22 M 参数、48 kHz、2 声道，Nvq 6/8/12/16 对应 750/1000/1500/2000 bps；并称可变比特率 0.125–4 kbps、RVQ 16 码本。

### 代码里用到的层 / 算子（`modeling_moss_audio_tokenizer.py`，唯一含网络层的文件）
- 归一化：`nn.LayerNorm`（eps 1e-5）与自写 `MossAudioTokenizerRMSNorm`（`torch.rsqrt`/`torch.mean`，eps 1e-5 或 1e-8）；`create_norm_fn` 按 `norm` 字段选择（本模型用 layer_norm）
- 残差缩放：`MossAudioTokenizerLayerScale`（`nn.Parameter`，init 0.01）
- 注意力：`MossAudioTokenizerMultiheadAttention`，`in_proj = nn.Linear(d, 3d, bias=False)`、`out_proj = nn.Linear(d, d, bias=False)`，`F.scaled_dot_product_attention`（sdpa，可切 flash_attention_2），因果 + `RingKVCache` 流式 KV cache
- FFN：`gating: none` 时为 `nn.Sequential(nn.Linear, nn.GELU(), nn.Linear)`；另有 `MossAudioTokenizerActivationGating`（两路 `nn.Linear` 门控，激活可选 sigmoid/tanh/relu/leaky_relu/elu/gelu/silu/mish/softsign/identity）
- 位置编码：RoPE（`MossAudioTokenizerRotaryEmbedding`，`torch.sin`/`torch.cos`）；另有 `create_sin_embedding` 正弦位置编码工具函数
- 卷积：`nn.Conv1d` 仅出现在 `WNConv1d`（`nn.utils.parametrizations.weight_norm(nn.Conv1d(...))`，kernel_size=1），用于量化器的 `in_proj`/`out_proj` 投影；下/上采样由 `MossAudioTokenizerPatchedPretransform` 用 reshape + permute（patch 折叠/展开）完成，**没有** `nn.ConvTranspose1d`
- 量化：`MossAudioTokenizerVectorQuantize`、`MossAudioTokenizerLFQ`（`F.normalize` 做余弦查表）、`MossAudioTokenizerResidualVQ`、`MossAudioTokenizerResidualLFQ`；码本为 `nn.Embedding`（并用 `F.embedding`）
- 其他：`nn.Identity`、`nn.ModuleList`、`F.pad`（补齐到 downsample_rate 整数倍）、`torch.autocast`、流式基类 `StreamingModule`/`StreamingContainer`

---

## 5. FunAudioLLM/Fun-CosyVoice3-0.5B-2512

**下载**：`README.md`、`config.json`（内容为 `{}`）、`configuration.json`、`cosyvoice3.yaml`、`CosyVoice-BlankEN/config.json`、`CosyVoice-BlankEN/generation_config.json`、`CosyVoice-BlankEN/tokenizer_config.json`、`CosyVoice-BlankEN/merges.txt`（1.4 MB）
**跳过**：`CosyVoice-BlankEN/vocab.json`（2 776 833 B > 2 MB）；权重 `llm.pt`、`llm.rl.pt`、`flow.pt`、`hift.pt`、`CosyVoice-BlankEN/model.safetensors`、`campplus.onnx`、`speech_tokenizer_v3.onnx`、`speech_tokenizer_v3.batch.onnx`、`flow.decoder.estimator.fp32.onnx`；`asset/dingding.png`、`.gitattributes`

**参数量**：权重是 .pt/.onnx，HF API 无 safetensors metadata；model card 的对比表把本模型列为 **0.5B**（Fun-CosyVoice3-0.5B-2512 与其 RL 版）。

全局（`cosyvoice3.yaml`）：`sample_rate 24000`、`token_frame_rate 25`（即语音 token 25 Hz）、`token_mel_ratio 2`（token→mel 帧 2 倍上采样）、`spk_embed_dim 192`、流式 `chunk_size 25` token。

### LLM（`cosyvoice.llm.llm.CosyVoice3LM`，backbone = `Qwen2Encoder`）
- yaml：`llm_input_size = llm_output_size = 896`、`speech_token_size 6561`、`mix_ratio [5,15]`、采样用 ras_sampling（top_p 0.8、top_k 25、win_size 10、tau_r 0.1）
- backbone 实际结构见 `CosyVoice-BlankEN/config.json`（`Qwen2ForCausalLM`）：层数 **24**、hidden_size **896**、头 **14** / KV 头 **2**、intermediate_size **4864**、vocab_size **151936**、max_position_embeddings 32768、hidden_act silu、RMSNorm eps 1e-6、rope_theta 1e6、tie_word_embeddings true、bfloat16
- 文本分词器：Qwen2 BPE（`merges.txt` + `vocab.json`，后者因 >2 MB 未下载）

### flow / DiT（`CausalMaskedDiffWithDiT`）
- 输入/输出 80 维 mel，`vocab_size 6561`（语音 token 数）、`input_frame_rate 25`、`token_mel_ratio 2`、`spk_embed_dim 192`、`pre_lookahead_len 3`（PreLookaheadLayer：in_channels 80、channels 1024）
- CFM 解码器 `CausalConditionalCFM`：in_channels 240、spk_emb_dim 80、solver euler、sigma_min 1e-6、t_scheduler cosine、inference_cfg_rate 0.7（训练 0.2）
- estimator `cosyvoice.flow.DiT.dit.DiT`：**dim 1024、depth 22、heads 16、dim_head 64、ff_mult 2**、mel_dim 80、mu_dim 80、spk_dim 80、out_channels 80、`static_chunk_size = chunk_size × token_mel_ratio = 50`（换算）

### HiFT 声码器（`CausalHiFTGenerator`）
in_channels 80、base_channels 512、`upsample_rates [8,5,3]`（连乘 120）、`upsample_kernel_sizes [16,11,7]`、iSTFT（n_fft 16、hop_len 4）、`resblock_kernel_sizes [3,7,11]`、dilation [[1,3,5]×3]、`source_resblock_kernel_sizes [7,7,11]`、nb_harmonics 8、nsf_alpha 0.1 / sigma 0.003 / voiced_threshold 10、lrelu_slope 0.1、audio_limit 0.99、`conv_pre_look_right 4`、f0 预测器 `CausalConvRNNF0Predictor`（in 80、cond 512）。
mel 特征：n_fft 1920、num_mels 80、hop_size 480、win_size 1920、fmin 0、fmax null、center False、采样率 24000（hop 480 对应 50 帧/秒 = 25 Hz token × 2，换算）。

### 其他
`configuration.json`：`{"framework":"Pytorch","task":"text-to-speech"}`；顶层 `config.json` 为空对象。
model card 评测表（SEED test-zh / test-en / test-hard 的 CER/WER 与 SIM）：Fun-CosyVoice3-0.5B-2512 为 1.21 / 78.0、2.24 / 71.8、6.71 / 75.8；RL 版 0.81 / 77.4、1.68 / 69.5、5.44 / 75.0。

---

## 跳过文件汇总（>2 MB 的文本文件）
| 仓库 | 文件 | 大小 |
|---|---|---|
| Qwen/Qwen3-TTS-12Hz-0.6B-Base | `vocab.json` | 2 776 833 B |
| FunAudioLLM/Fun-CosyVoice3-0.5B-2512 | `CosyVoice-BlankEN/vocab.json` | 2 776 833 B |

其余未下载的文件均为权重（.safetensors / .bin / .onnx / .pt）、图片或 `.gitattributes` / `.gitignore` / `tokenizer.model`（二进制），按任务要求不入库。

## 许可（HF 仓库 metadata）
五个仓库均为 **apache-2.0**。
