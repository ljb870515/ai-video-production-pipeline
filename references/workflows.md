# 端到端工作流模板

本文件是 `ai-video-production-pipeline` 的详细参考。只在执行组合任务时读取；命令细节以 `bundled/` 下对应内置模块的最新文档为准。

**默认配音已改为内置 edge-tts（无参考音频时）**——免费、免密钥、一次生成语音 + 逐句 SRT（`bundled/edge-tts-voiceover/`）。`bundled/free-voice-clone/` 仅在用户提供授权录音且明确要克隆时使用；`bundled/elevenlabs-tts/` 仅作需确认费用的可选升级。六类能力均内置在 `bundled/`，不再是独立顶层 skill。

## 模板 0：一键出片（投文案即出片，默认）

适用：用户给一段文案，直接要完整 MP4，没有参考音频。这是最常用路径。

文案格式：**一句话一行**，每行 = 一个场景 = 一条 SRT。例如 `script.txt`：

```text
你好，欢迎来到 AI 视频制作流水线。
配音、字幕、画面、渲染，一步到位。
免费优先，本地出片，无需云服务。
现在，开始你的创作吧。
```

一条命令跑完（内部串起配音 → 字幕 → 自动分镜 → 门禁 → 渲染）：

```bash
python "C:/Users/Administrator/.workbuddy/skills/ai-video-production-pipeline/scripts/produce.py" \
  --script script.txt \
  --out-dir "./my-project" \
  --template statement \
  --voice zh-CN-XiaoxiaoNeural \
  --resolution landscape
```

`produce.py` 内部顺序：
1. `edge-tts` 生成 `assets/voiceover.mp3` + `subtitles/captions.srt`（同源时间轴，无需识别服务）。
2. **校验 TTS 产物与对齐**：mp3/SRT 存在且非空，SRT cue 数 == 脚本行数；不等即中止（edge-tts 拆/并句会静默替换你的原句措辞），要求按「一句一行」重排。
3. `build_composition.py` 解析 SRT、逐句拆场景、套模板、写 `index.html`（背景持续运动避免 dead_stretch；中文统一 `sans-serif` 避免 lint error）。行数与 cue 数不等时打印明确 WARN，不再静默用 SRT 文本。
4. 自动校验：skill 结构 + 图片配置（`scripts/quick_validate.py`，失败即中止）+ 设置 FFmpeg 与系统 Chrome 环境变量（绕开下载坑）。
5. `npx hyperframes check --json` 门禁 + `npx hyperframes render --quality looks --workers 2` 出片。
6. **成片验收**：ffprobe 核对 MP4 存在、非空、时长/分辨率/音轨；渲染退出码非 0 但 MP4 校验通过时按成功处理并告警（规避遥测命令被安全策略拦截的误报）。

**中文多音字修正（默认自动）**：edge-tts 会把多音字读错（如「一行」的「行」读成 xíng），SSML `<phoneme>` 标签在本链路无效（文本被 XML escape）。`produce.py` 用同音字替换 + 字幕还原解决：按 `scripts/pronunciation_fixes.json` 把 `from`（显示词）换成 `to`（等长同音词）喂给 TTS，配音后把 SRT 里的 `to` 还原成 `from`；画面文字本就取原始 `script.txt`，不受影响。结果：发音对、字幕对、画面文字对、原脚本零改动。`--pron-file` 自定义词典，`--no-pron` 关闭。规则：`from`/`to` 必须等长、词组级匹配、只放实测误读的词；一词多语境读音不同（「一行人」读 xíng）时删条或改写文案。

先只生成工程不渲染：加 `--no-render`，随后用 `npx hyperframes preview --background` 给用户审片，确认后再 `render`。

### 三套视觉模板

| 模板 | 画面 | 适用 |
| --- | --- | --- |
| `statement` | 每句大字金句 + 序号 + 底部字幕条 | 通用默认，口播/知识/标语 |
| `cards` | 每句一张编号大卡片 | 并列要点、步骤、清单 |
| `minimal` | 细线 + 单句白字 + 字幕条 | 极简、情绪、引用 |

模板都自带：深色渐变背景、缓慢漂移光球与网格（保证每帧有变化）、品牌角标、逐句 GSAP 入场。换风格就改 `--template`，无需手改 HTML。

### 环境坑与自动处理

- **chrome-headless-shell 下载限速**：渲染卡在 `Checking browser...`。`produce.py` 会设 `CHROME_PATH` / `PUPPETEER_EXECUTABLE_PATH` 指向系统 Chrome 来绕开下载；若以前跑崩残留了 `~/.cache/hyperframes/.chrome.install.lock` 或 `.chrome-staging-*`，需手动删除（脚本不负责清锁）。手动跑渲染时若未用 `produce.py`，这两步都要自己做。
- **中文路径**：HyperFrames PATH 扫描可能漏掉中文安装目录，靠 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH` 环境变量绕过；`produce.py` 自动设置。
- **edge-tts 安装**：`python -m pip install edge-tts`，用官方 PyPI 源；清华镜像无此包。走在线非官方接口，需联网，生产链路备本地 TTS。

## 模板 0b：图片素材 + 文案 → 图文视频（--images）

适用：用户给了文案，同时提供自己的图片/照片，要图片做背景的成片。其余链路与模板 0 相同。

**默认自动探测（无需参数）：** 只要把图片放进工程的 `images/`（或 `pictures/`/`photos/`/`图片/`/`素材/`）目录，或散放在工程根目录，`produce.py` 会自动识别并铺成背景。这就是为什么"投文案+图片即自动出片"。

```bash
# 图片已放在工程 images/ 下——直接跑，不用 --images
python ".../produce.py" --script script.txt --out-dir "./my-project" \
  --template minimal --voice zh-CN-XiaoxiaoNeural --resolution landscape

# 显式指定来源（覆盖自动探测）
python ".../produce.py" ... --images "D:/photos/旅行照片"
# 强制不用图片
python ".../produce.py" ... --no-images
```

**自动校验（出片前必跑）：** `produce.py` 在建合成页前会调用本 skill 自带的 `scripts/quick_validate.py`（不是 WorkBuddy 内置的同名全局工具），校验 skill 结构 + 图片配置：路径是否存在、格式是否受支持、文件是否非空。图片数少于场景数是允许的（会循环复用、生成独立副本），不算失败；只有路径不存在、格式不支持或空文件才会中止出片。也可单独运行：

```bash
python ".../scripts/quick_validate.py" ".../skills/ai-video-production-pipeline" \
  --images "D:/photos/旅行照片" --scenes 4
```

`--images` 取值：
- **图片目录**：自动按文件名排序，取 `png/jpg/jpeg/webp/gif/bmp`。
- **逗号分隔的多张图片**：`--images "a.png,b.jpg,c.webp"`。
- 按句顺序分配；图片数少于场景数时循环复用（例：3 张图配 4 句 → 第 4 句复用第 1 张）。

图片渲染规则（`build_composition.py` 自动处理）：
- 全屏 `object-fit: cover` 铺底，居中裁切；横屏 1920×1080 / 竖屏 1080×1920，比例不符会裁边。
- 叠一层从上到下的渐变遮罩，保证中央大字和底部字幕条可读。
- 每张图配 Ken Burns 缓慢推近（scale 1→1.12 + 轻微横移，持续整句时长），既出运镜感又避免 `dead_stretch` 门禁报错。
- 图片复制到工程 `assets/images/NN_name.ext`，**不改动用户原图**。

注意事项：
- **只用干净图片**：图片若自带文字，会和叠加的大字/字幕叠字糊成一团；发现后提示用户换无文字原图。
- 图片只做背景，不承担信息主体；关键信息仍走字幕条。
- 可用任意 `--template`，图片与三套模板都兼容；`minimal` 最突出图片，`cards` 卡片会盖住图片中部。

## 模板 A：有录音 + 免费克隆 + 字幕

适用：用户提供 3–30 秒授权参考音频、明确要克隆音色。

1. 读 `bundled/free-voice-clone/SKILL.md`，用授权参考音频生成 `assets/voiceover.wav`；回报克隆摘要。
2. 字幕优先复用配音时间信息；无时间信息时用 edge-tts 同源 SRT 或 `bundled/ai-subtitle-generator/` 识别。
3. 用 `build_composition.py`（把 `--audio` 指向克隆 wav）生成 `index.html`，再按模板 0 的步骤 3–4 门禁与渲染。
   - 免费队列不可用时如实报告，给出配置免费 `MODELSCOPE_API_TOKEN`、本地部署引擎或明确选 ElevenLabs 的选项；不得自动切付费。

## 模板 B：Remotion + 免费配音 + 字幕

适用：React 组件化、数据驱动、批量变体、图表/3D/复杂动画。

1. 用模板 0 步骤 1 的 edge-tts（或克隆）生成配音 + SRT。
2. 读 `bundled/remotion-video-toolkit/SKILL.md`（本机安装的模块只含这份文档，原 `rules/*.md` 分册未随包提供，不要引用不存在的路径；细分主题按文末 Source 查原仓库）。
3. 预览 `npm start`，渲染 `npx remotion render src/index.ts MyComposition final.mp4`。

`durationInFrames = 音频秒数 × fps`；字幕时间 `frame = seconds × fps`。

## 模板 C：已有视频/音频 → 字幕 → 成片

适用：已有素材，只需加字幕或转写。

1. 默认在用户接受的前提下用免费本地方案；用户要云端识别才读 `bundled/ai-subtitle-generator/SKILL.md`。
2. 用 `bundled/ai-subtitle-generator/` 时先 `capabilities` 确认大小/时长上限与费率；文件过大先抽音轨：
   `ffmpeg -i input.mp4 -vn -ac 1 -b:a 64k audio.mp3`
3. `recognize --file audio.mp3 --wait --output captions.srt`。
4. 硬字幕：`ffmpeg -i input.mp4 -vf subtitles=captions.srt -c:a copy final.mp4`；软字幕：`ffmpeg -i input.mp4 -i captions.srt -c copy -c:s mov_text final.mp4`。
5. 只要文稿用 `--subtitle-format txt`；程序处理用 `json`。

## 字幕与配音对齐检查表

- [ ] 视频总时长 ≥ 最后一条字幕的 `end`。
- [ ] 配音开始时间与字幕第一条偏差不超过 0.3 秒（同源 SRT 天然对齐）。
- [ ] 竖屏字幕每条 12–16 字，位于下三分之一，避开平台按钮与标题。
- [ ] 人名、品牌、数字、单位、英文缩写已校对。
- [ ] 关键帧截图实际查看过，字幕未遮挡主体。
- [ ] 配音已试听：音色、情感、语速、中英混合发音符合要求。
- [ ] `ffprobe` 已确认成片时长、宽高、编码、音轨。
- [ ] 默认零付费；用付费服务已获确认并交付时说明。
- [ ] 克隆参考音频已授权；免费队列失败未静默切付费。

## 服务选择说明

- **配音**：无参考音频默认内置 edge-tts（免费免密钥）；用户给授权录音且要克隆走 `bundled/free-voice-clone/`；`bundled/elevenlabs-tts/` 仅点名时启用并先确认费用。
- **字幕**：默认 edge-tts 同源 SRT（零成本）；`bundled/ai-subtitle-generator/` 按量计费，仅用于已有音视频转写或用户要求云端识别。
- **图片素材**：用户提供图片时走模板 0b（`--images`），免费、本地处理，图片只做背景 + Ken Burns，不改原图；用干净无文字图片。
- **同一条视频不混用多家配音**，除非用户明确要求。
- **免费失败如实报告**，给出选项，绝不静默切付费。
- HyperFrames 与 Remotion 都能实现时，尊重用户已有技术栈：已有 React 工程走 Remotion，其他默认 HyperFrames 一键出片。
