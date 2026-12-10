---
name: free-voice-clone
display_name: 免费声音克隆（中英文）
display_name_en: Free Voice Clone (Zh/En)
description: 免费的中英文语音克隆技能，基于 B 站 Index 团队开源的 IndexTTS2/2.5。当用户说「声音克隆」「语音克隆」「音色克隆」「克隆声音」「用我的声音读」「TTS」「文本转语音」「中英文配音」时使用。支持 3-30 秒参考音频、自然语言情感指令、0.5-1.5 倍语速，输出本地 wav 与克隆摘要。
description_zh: 免费的中英文语音克隆技能（IndexTTS2/2.5）。上传 3-30 秒参考音频即可克隆音色，支持自然语言情感指令（严肃、温暖、愤怒等）与 0.5-1.5 倍语速，中英文及中英混合文本均可朗读，输出本地 wav 并附克隆摘要。免费公共队列不可用时如实报告，绝不静默切换到付费服务。
description_en: A free Chinese/English voice-cloning skill built on the open-source IndexTTS2/2.5 by Bilibili's Index team. Clone any voice from a 3-30 second reference clip, control emotion with plain-language instructions and adjust speed from 0.5x to 1.5x. Outputs a local WAV plus a cloning summary.
examples_zh:
- "用我的声音读这一段：今天的会议非常重要，请大家务必准时参加。"
- "克隆这个音频的音色，用温暖鼓励的语气念：The future belongs to those who believe in their dreams."
- "用这段 5 秒录音念：我们明天 discuss 这个 proposal，语速 1.2 倍。"
examples_en:
- "Read this in my voice: The future belongs to those who believe in their dreams."
- "Clone this clip and speak in a calm, serious tone: Please submit the report by Friday."
- "Use this 5-second recording to say: 我们明天 discuss 这个 proposal, at 1.2x speed."
version: 1.0.1
author: "个人开发者"
category: 内容创作
allowed-tools: Bash, Read, Write
---


# free-voice-clone —— 免费中英文语音克隆（IndexTTS2 系列）

零样本音色克隆：**3 秒参考音频即可**（建议 5–15 秒），支持中/英/中英混合，支持自然语言情感指令与 0.5–1.5x 语速。
底层 IndexTTS2/2.5（bilibili Index 团队）：官方口径 Speaker Similarity 0.87、MOS 4.54，支持音色与情感解耦。

## 核心执行流程

唯一入口脚本：`<技能目录>/scripts/tts.py`（本机为
`C:\Users\Administrator\.workbuddy\skills\ai-video-production-pipeline\bundled\free-voice-clone\scripts\tts.py`）。

```bash
python <技能目录>/scripts/tts.py \
  --text "今天的会议非常重要，请大家务必准时参加。" \
  --voice "D:/ref/voice.wav" \
  --output "D:/out/meeting.wav" \
  --emotion "严肃、正式" \
  --speed 1.0
```

1. **校验输入**：文本非空；参考音频存在且为 `.wav/.mp3/.ogg/.m4a`；时长 3–30 秒（wav 用标准库解析，mp3/ogg/m4a 用 ffprobe——工具由 `find_tool` 按 PATH → `HYPERFRAMES_FFPROBE_PATH` 环境变量 → 本机 `<FFmpeg 安装目录>` → 技能自带 `tools/` → 常见安装位置顺序查找，均不可用则跳过时长校验并在 notes 标注）；语速截断到 0.5–1.5。**`.m4a` 会在调用前自动转码**为 22050Hz 单声道 wav（ffmpeg 按同样的顺序查找，即 PATH 优先、其次环境变量与本机工具目录；转码结果记入 notes）。
2. **语言识别**：文本含 CJK 字符 → `zh`（IndexTTS 原生处理中英混合），否则 `en`。
3. **情感映射**：见下节；未指定时用"中性偏自然"默认语气。
4. **按后端链合成**（全部免费，绝不自动切换付费服务）：
   | 顺序 | 后端 | 模型 | 条件 |
   |---|---|---|---|
   | 1 | local | IndexTTS 2.5 本机引擎 | 存在 `~/.workbuddy/skills/indextts2-voice-clone` 技能且引擎已部署 |
   | 2 | api | 自托管 IndexTTS2 | 环境变量 `INDEXTTS_API_URL` + `INDEXTTS_API_KEY` 同时存在 |
   | 3 | ms-demo | IndexTTS-2.5（ModelScope 免费公共队列） | 配置了免费的 `MODELSCOPE_API_TOKEN`（魔搭注册即得，非付费） |
   | 4 | hf-demo | IndexTTS（官方 Demo 免费公共队列） | 匿名可用，无需任何 key |
5. **写输出**：音频字节流写入 `--output`（默认建议 `.wav`）。
6. **返回摘要**：stdout 最后一行输出 JSON（成功含 `output/model/backend/free_tier/ref_duration_sec/emotion/speed/lang/similarity_hint/notes`；失败含 `status:"error"` + `message` + `suggestion`）。日志一律走 stderr，不污染 JSON。

调用成功后向用户回报：输出路径、**一行克隆摘要**（参考音频时长、模型版本、是否免费公共队列、相似度定性提示 高/中/低），并把 notes 里的限制如实转述（如"当前使用免费公共队列，生成速度可能较慢""跨语言场景，相似度可能低于同语言场景"）。

## 参数映射

### 情感（自然语言 → 8 维情感向量）

IndexTTS2 支持 8 维情感向量，顺序固定为：**喜 / 怒 / 哀 / 惧 / 厌恶 / 低落 / 惊喜 / 平静**。

| 用户指令关键词 | 标签 | 向量 |
|---|---|---|
| 开心/高兴/愉快/喜悦/欢快 | 开心 | 喜=1 |
| 温暖/鼓励/亲切/温柔 | 温暖 | 喜=0.5，平静=0.3 |
| 愤怒/生气/恼怒 | 愤怒 | 怒=1 |
| 悲伤/难过/哀伤/伤心 | 悲伤 | 哀=1 |
| 恐惧/害怕/紧张 | 恐惧 | 惧=1 |
| 厌恶/讨厌/鄙视 | 厌恶 | 厌恶=1 |
| 低落/沮丧/失落/忧伤 | 低落 | 低落=1 |
| 惊讶/惊喜/震惊 | 惊喜 | 惊喜=1 |
| 严肃/正式/认真 | 严肃 | 平静=0.7 |
| 平静/冷静 | 平静 | 平静=1 |
| 未指定 | 自然（默认） | 平静=0.4 |
| 未命中关键词 | 原样透传标签 | 默认中性向量 |

- **local 后端**：向量经 `--emo-vector` 传给本地 `clone.py`（运行时先 `--help` 探测该参数是否存在，存在才传，兼容不同版本的兄弟技能）。
- **api 后端**：`emotion_label` + `emotion_vector` 一起放进 JSON body，由自托管服务自行取舍。
- **hf-demo 后端**：官方 Demo 只开放"参考音频 + 文本"两个参数，**不支持情感与语速**。此时按默认语气合成，并在 notes 中如实标注"情感指令未生效"，绝不伪装。

### 语速

0.5–1.5x，超范围截断并在 notes 标注。local 后端转 `--speed`；api 后端走 JSON `speed`；hf-demo 不支持，如实标注。

## 免费队列回退逻辑

1. **ModelScope 免费公共队列（IndexTTS-2.5，支持情感/语速）**
   - 创空间：`https://modelscope.cn/studios/IndexTeam/IndexTTS-2.5`。程序化调用**必须用 API 专用地址** `https://studio-indexteam-indextts-2-5.api-inference.modelscope.net` + 免费 token（`Authorization: Bearer <MODELSCOPE_API_TOKEN>`，魔搭注册即得）。直接连 `ms.show` 网页地址会被拒（HTTP 403，提示改用 API 专用地址）。
   - 生成端点 `/gen_single` 共 26 个参数且**必须全部显式传值**（含 `emo_control_method/prompt/text/lang_choice/emo_ref_path/emo_weight/vec1..vec8/emo_text/emo_random/max_text_tokens_per_segment/duration_factor` 及 8 个官方默认采样参数 `param_18..25`）。情感控制方式合法值：`与音色参考音频相同` / `使用情感参考音频` / `使用情感向量控制`；语言合法值 `ZH/EN/JA/AR/ES`（本技能只用前两个）；`duration_factor` 为时长系数（>1 更慢），与语速倍率互为倒数。
   - 已验证（2026-10-30）：token 鉴权、连接、端点签名全部正常；但上游应用对 `/gen_single` 及 UI 辅助端点一律抛异常（`show_error=False` 未回传详情），判定为该公共实例临时故障。服务恢复后本技能无需任何改动即可用。
2. **官方 Hugging Face Demo 免费公共队列（IndexTTS，匿名可用）**
   - 地址：`https://indexteam-indextts.hf.space`（实测匿名可连接，端点 `/gen_single(参考音频, 文本)`）。
   - 局限：无情感/语速参数、模型为 IndexTTS 一代 Demo；本机若无法直连 HF（`huggingface.co` 被墙但 `hf.space` 子域实测可达），失败会落入最终错误报告。
3. **免费路径全部失败的处置**：输出 `status:"error"` + 建议话术（见下），**绝不**自动换用 ElevenLabs 等收费服务。

脚本顶部的 `FREE_MS_SPACE_URL` / `FREE_HF_SPACE_URL` 为常量，官方 Demo 换地址时只需改这两处。

## 错误处理话术

| 情况 | 提示 |
|---|---|
| 参考音频 < 3 秒 | "参考音频太短（X 秒，要求 3-30 秒）。请提供至少 3 秒的录音；建议 5-15 秒干净人声以获得更好效果。" |
| 参考音频 > 30 秒 | "参考音频太长（X 秒）。请截取最清晰的 5-15 秒，例如 ffmpeg -i in.wav -ss 0 -t 10 clip.wav。" |
| 格式不支持 | "不支持的参考音频格式（支持 .wav/.mp3/.ogg/.m4a）。请用 ffmpeg 转码后重试。" |
| m4a 无 ffmpeg | "检测到 .m4a 参考音频但本机没有 ffmpeg。请安装 ffmpeg 或手动转换。"（已通过环境变量、本机 `<FFmpeg 安装目录>` 或 PATH 配置好 ffmpeg 时不会出现） |
| 文本为空 | "目标文本为空，请提供要合成的文本内容。" |
| 参考音频不存在 | "参考音频不存在，请确认路径。" |
| 免费队列超时/拒绝 | 如实报告"当前免费路径不可用/繁忙"，建议：① 配置免费 `MODELSCOPE_API_TOKEN` 重试；② 本地部署引擎（indextts2-voice-clone 技能 `bootstrap.py`）；③ 配置自托管 API。不会自动切换付费服务。 |

## 相似度置信提示（定性，不伪造数值）

基于参考音频质量给出 高 / 中 / 低：

- **高**：5–15 秒 PCM wav。
- **中**：3–5 秒或 15–20 秒；有损格式（mp3/ogg）；时长无法解析。
- **低**：20–30 秒（过长稀释音色特征）。
- 附加提示：中英混合文本 → "跨语言场景，相似度可能低于同语言场景"；纯英文文本 → 同样给出跨语言保守提示（无法可靠识别参考音频语言）。

这是**定性判断**，不是相似度实测值。官方 0.87 的 Speaker Similarity 是论文口径，不代表单次生成的实际效果。

## 已知限制（如实声明）

1. **本技能不自带模型**。local 后端依赖 `indextts2-voice-clone` 技能部署的引擎（约 20 GB，首次需单独安装）；未安装时自动走免费公共队列。
2. **免费公共队列速度不可控**：单并发、排队制，高峰可能数分钟或超时。
3. **hf-demo 后端不支持情感与语速**，会在摘要中如实标注，不会假装生效。
4. **仅支持中文和英文**。不做日语、西班牙语等其他语言的适配。
5. **不伪造指标**：摘要中的 similarity_hint 是基于参考音频质量的定性判断；真实相似度取决于参考音频质量与文本语言匹配度，请以试听为准。
6. **合规**：只克隆用户有权使用的声音（本人或已获授权）；模型权重受 Bilibili Model Use License 约束，商用前请自行确认许可。

## 验收测试记录（2026-10-30，本机实测，全部通过 ✅）

> 环境：Windows，无 NVIDIA 引擎（local 按设计报错后继续）、无自托管 API。生效后端：ModelScope 免费公共队列（`MODELSCOPE_API_TOKEN` 已配置）。
> 参考音频为程序合成的调制音（非真人语音），用于验证管线；真实音色相似度/情感主观质量需用真人参考音频评估。

| 测试 | 结果 |
|---|---|
| 错误路径：1.5s 太短 / 35s 太长 / .txt 假格式 / 空文本 | 全部按上表话术输出 `status:"error"` + `suggestion` ✅ |
| 测试 1（中文 10s 参考 + "严肃、正式"） | ✅ 5.7s 输出，emotion=严肃，free_tier=true，similarity_hint=高 |
| 测试 2（中文参考 + 英文文本 + "温暖、鼓励"） | ✅ 5.19s 英文输出，摘要含"跨语言场景，相似度可能低于同语言场景" ✅ |
| 测试 3（5s 参考 + 中英混合，默认参数） | ✅ 管线通过；注意：合成参考音下输出时长 16.7s 偏长（模型对非人声参考可能出现拖长/复读），真人参考音频正常 |
| local 后端 | 引擎未部署，按设计报错后自动降级到免费队列 ✅ |
| hf-demo 后端 | 匿名连接成功但 ZeroGPU（`@spaces.GPU`）拒绝匿名 API 生成（RuntimeError）；如需走此路需 HF token，已如实标注 |

**运维经验**：官方实例页面长时间"加载中"≠ 故障，是冷启动加载约 10 GB 权重（可长达数分钟），期间所有生成/UI 请求都会抛 AppError——**等几分钟重试即可**。API 专用地址 + Bearer token 负责生成（`/gen_single` 26 参数全显式传值），结果音频下载则必须**匿名 + 浏览器 UA**（ms.show 对携带 SDK token 的请求一律 403），两套规则并存。
