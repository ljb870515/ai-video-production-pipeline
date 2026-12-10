# 免费旁白配音（edge-tts）

用微软 Edge 的在线 TTS 把纯文本转成语音 + 逐句 SRT，免费、免密钥。它是流水线在「只有文案、没有参考音频」时的默认配音方案。

- 一次生成 `voiceover.mp3` + `captions.srt`，时间轴同源，无需再跑识别服务
- 中文/英文多音色，可调语速、音量、音调；有授权录音要克隆音色时让位给 `free-voice-clone`

## 安装

本模块已内置在 `ai-video-production-pipeline` 的 `bundled/edge-tts-voiceover/` 下，作为流水线的一个按需读取模块使用，**不要再单独复制到 skills 目录安装**。完整命令、音色表与 Python API 示例见 [SKILL.md](./SKILL.md)。

## 依赖与说明

- Python 3.9+，包 `edge-tts`（本机已装 v7.4.2）。重装：`python -m pip install edge-tts`，**必须用官方 PyPI 源，清华镜像没有这个包**。
- 走微软 Edge 的**在线非官方接口**，需要联网；不声称完全离线，可能限流或变更。生产链路要准备备用方案（本地 `sherpa-onnx-tts` / `indextts2-voice-clone`）。离线/无网环境不要用本模块。
- 生成 mp3 + SRT 本身**不需要 ffmpeg**；后续 HyperFrames 渲染所需的 ffmpeg 由流水线负责。

## 核心用法

一次生成语音与字幕（长文推荐 `--file`，避免 shell 转义问题）：

```bash
python -m edge_tts \
  --voice zh-CN-XiaoxiaoNeural \
  --file script.txt \
  --write-media assets/voiceover.mp3 \
  --write-subtitles subtitles/captions.srt \
  --no-progress
```

| 参数 | 用途 |
| --- | --- |
| `--voice` | 音色，见下表；英文用 `en-US-*`（如 `en-US-AriaNeural`、`en-US-GuyNeural`） |
| `--rate` / `--volume` / `--pitch` | 语速（如 `+10%`）、音量、音调（如 `+2Hz`） |
| `--text` / `--file` | 直接给文本，或从文件读（长文推荐） |
| `--write-media` | mp3 输出路径 |
| `--write-subtitles` | SRT 输出路径，**逐句时间轴**，与音频同源 |
| `--no-progress` | 非交互 shell 下去掉进度条噪声 |
| `--list-voices` | 列出全部可用音色 |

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

完整音色列表：`python -m edge_tts --list-voices`。

## 中文多音字修正
edge-tts 会把多音字猜错（如「一行」的「行」读成 xíng），且 SSML `<phoneme>` 标签无效（文本被 XML escape）。主流水线用**同音字替换 + 字幕还原**解决：词典 `scripts/pronunciation_fixes.json`（`from` 显示词 → `to` 等长同音词），配音前替换、生成后把 SRT 还原，画面文字与原始脚本不变。`--pron-file` 自定义词典、`--no-pron` 关闭。规则：`from`/`to` 等长、用词组级匹配、只放实测误读的词；同一词多语境读音不同时（「一行人」读 xíng）需删条或改写文案。详见 SKILL.md。

## 与流水线的接口及禁忌

- 产出两个文件由 `ai-video-production-pipeline` 消费：`assets/voiceover.mp3`（时长决定视频总长）、`subtitles/captions.srt`（逐句时间轴，供分镜对齐与字幕显示）。
- 需要**逐词**时间轴时用 Python API 收集 `WordBoundary` 事件（示例见 SKILL.md）。
- 只能选预设音色，不能克隆；克隆需求走 `free-voice-clone`。失败时如实报告，不静默切换到 ElevenLabs 等付费服务。
