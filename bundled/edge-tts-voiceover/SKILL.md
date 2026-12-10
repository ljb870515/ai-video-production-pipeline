---
name: edge-tts-voiceover
version: 1.0.0
display_name: "免费旁白配音（edge-tts）"
display_name_en: "Free Voiceover (edge-tts)"
description: "Use when a video or audio needs free, key-free voiceover from plain text and the user has no voice-clone reference audio. Generates Chinese/English speech plus a sentence-level SRT in one pass, using edge-tts (Microsoft Edge online TTS). Free, no API key, no per-use fee. Use when the user just supplies a script and wants a narrated video; defer to free-voice-clone only when the user provides a 3-30s authorized voice sample and explicitly wants voice cloning. Triggers: 投文案出配音, 免费配音, 免密钥旁白, 文字转语音, edge-tts, 旁白+SRT, 一键出片配音."
description_zh: "基于 edge-tts 的免费、免密钥配音，从纯文本一次生成语音与逐句 SRT；用于只投文案、无参考音频的旁白场景。用户提供授权声音样本且明确要克隆时才让位给 free-voice-clone。"
description_en: "Free, key-free TTS with edge-tts; generates speech and sentence-level SRT from plain text. Default for script-only video narration without a reference voice sample."
agent_created: true
---

# 免费旁白配音（edge-tts）

## 用途

把纯文本旁白低成本转成语音 + SRT。它是流水线的**无参考音频默认配音**：用户只投文案、没有 3–30 秒授权录音时走这里。用户提供声音样本且明确要克隆音色时，改走 `free-voice-clone`。

**费用与依赖**：edge-tts 本身开源免费、无需 API Key；但走的是微软 Edge 的**在线非官方接口**，需要联网。重要生产链路要准备备用方案（本地 `sherpa-onnx-tts` / `indextts2-voice-clone`）。离线/无网环境不要用本技能。

## 环境

- Python 3.9+，包 `edge-tts`（本机已装，v7.4.2）。重装：`python -m pip install edge-tts`（**用官方 PyPI 源；清华镜像没有这个包**）。
- 无需 ffmpeg 即可生成 mp3+SRT；后续 HyperFrames 渲染需 ffmpeg（由流水线负责）。

## 标准用法

一次生成语音与字幕（最常用）：

```bash
python -m edge_tts \
  --voice zh-CN-XiaoxiaoNeural \
  --rate "+0%" \
  --text "你好，欢迎来到 AI 视频制作流水线。" \
  --write-media assets/voiceover.mp3 \
  --write-subtitles subtitles/captions.srt \
  --no-progress
```

从文案文件读取（推荐，长文避免 shell 转义问题）：

```bash
python -m edge_tts \
  --voice zh-CN-YunxiNeural \
  --file script.txt \
  --write-media assets/voiceover.mp3 \
  --write-subtitles subtitles/captions.srt \
  --no-progress
```

关键参数：
- `--voice`：音色，见下表。
- `--rate` / `--volume` / `--pitch`：语速（如 `+10%`）、音量、音调（如 `+2Hz`）。
- `--write-media`：mp3 输出路径。
- `--write-subtitles`：SRT 输出路径，**逐句时间轴**，与音频同源，无需再跑识别服务。
- `--no-progress`：非交互 shell 下避免进度条噪声。

## 中文音色速查

| 音色 | 性别 | 风格 |
| --- | --- | --- |
| `zh-CN-XiaoxiaoNeural` | 女 | 温暖，新闻/小说，默认推荐 |
| `zh-CN-XiaoyiNeural` | 女 | 活泼，卡通/小说 |
| `zh-CN-YunxiNeural` | 男 | 阳光活泼，通用旁白 |
| `zh-CN-YunyangNeural` | 男 | 专业稳重，新闻播报 |
| `zh-CN-YunjianNeural` | 男 | 激情，体育/小说 |
| `zh-CN-liaoning-XiaobeiNeural` | 女 | 东北方言，幽默 |
| `zh-CN-shaanxi-XiaoniNeural` | 女 | 陕西方言，明快 |

英文用 `en-US-*` 系列（如 `en-US-AriaNeural`、`en-US-GuyNeural`）。完整列表：`python -m edge_tts --list-voices`。

## 中文多音字修正（重要）

edge-tts 对中文多音字会按上下文猜读音，可能猜错——例如「一句话**一行**」里的「行」(háng) 被读成 xíng。SSML `<phoneme>` 标签**不可用**：edge-tts 7.x 合成前对文本做 XML escape，标签会被当普通文字读出。

可行解法是**同音字替换 + 字幕还原**，由主流水线 `produce.py` 自动完成：

- 词典：`scripts/pronunciation_fixes.json`，形如 `{"from": "一行", "to": "一航"}`。`from` 是字幕/画面显示词，`to` 是只喂给 TTS 的等长同音词。
- 流程：配音前把 `from`→`to` 生成临时 TTS 稿（`assets/script.tts.txt`）→ edge-tts 读音正确 → 把 SRT 里的 `to` 还原成 `from`；画面文字本来就取原始 `script.txt`，不受影响。
- 结果：发音对、字幕对、画面文字对，原始脚本零改动。
- 控制：`--pron-file <json>` 用自定义词典；`--no-pron` 关闭全部修正。

规则和限制：`from`/`to` 必须**字数相同**（否则时间轴错位）；用**词组级**匹配而非单字（避免「行」→「航」把「行走」也读错）；注意同一词在不同语境读音不同（「一行」在「一行人」里读 xíng），有歧义时删掉该条或改写文案。词典只放实测会被读错的词，别滥用。

## 与流水线的接口

产出两个文件，供 `ai-video-production-pipeline` 消费：
- `assets/voiceover.mp3`：配音音频，其时长决定视频总时长。
- `subtitles/captions.srt`：逐句时间轴，供画面分镜对齐与字幕显示。

需要**逐词**时间轴时，用 Python API 收集 `WordBoundary` 事件：

```python
import edge_tts, asyncio

async def run():
    c = edge_tts.Communicate("你好世界", "zh-CN-XiaoxiaoNeural")
    async for chunk in c.stream():
        if chunk["type"] == "WordBoundary":
            print(chunk["offset"] / 1e7, chunk["duration"] / 1e7, chunk["text"])

asyncio.run(run())
```

## 禁忌

- 不声称完全离线：这是在线非官方接口，可能限流或变更。
- 不把 edge-tts 当作音色克隆：它只能选预设音色，克隆需求走 `free-voice-clone`。
- 失败时如实报告错误，不静默切换到 ElevenLabs 等付费服务。
