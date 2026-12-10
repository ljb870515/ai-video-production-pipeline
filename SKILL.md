---
name: ai-video-production-pipeline
version: 1.5.0
display_name: "AI 视频制作流水线（投文案即出片·免费优先·支持图片素材）"
display_name_en: "AI Video Production Pipeline (Script-to-Video, Free First, Image-Ready)"
description: "Use when the user asks to produce a video from a text script, wants script-to-video one-shot output, or needs any combination of HyperFrames HTML video, Remotion/React video, free voiceover, voice cloning, SRT captions, and user-supplied image materials. Given a plain-text script with no reference audio, generate a complete MP4 in one shot via edge-tts + auto-composition + HyperFrames, all free. Optional --images assigns the user's photos to scenes as full-bleed backgrounds with Ken Burns motion and a legibility scrim. Voice cloning via the bundled free-voice-clone module when a reference sample is provided; ElevenLabs is opt-in only. This single self-contained skill bundles all capability modules under bundled/ and reads only the relevant one on demand. Triggers: 投文案出片, 脚本生成视频, 一键出片, 文案转视频, 图片生成视频, 照片做成视频, 图文视频, 配图成片, HyperFrames, Remotion, ElevenLabs, 字幕, SRT, 免费声音克隆, 用我的声音读, 代码生成视频, 配音+字幕成片, 视频流水线."
description_zh: "投文案即出片的统一流水线：无参考音频时用免费 edge-tts 配音并直出 SRT，自动拆句成片、HyperFrames 渲染 MP4；支持用户自备图片按句做背景并加 Ken Burns 动效；有录音可走免费克隆，ElevenLabs 仅作可选升级。"
description_en: "Unified script-to-video pipeline: free edge-tts voiceover + SRT, auto scene generation, optional user images as Ken Burns backgrounds, HyperFrames render. Free voice clone when a sample is provided; ElevenLabs opt-in only."
agent_created: true
---

# AI 视频制作流水线

## 用途

统一入口，把「脚本文案 → 配音 → 字幕 → 自动分镜 → 代码成片 → 质检交付」串成一条流水线。本技能是**单一整体 skill**：自动化脚本在 `scripts/`，路由/门禁/交付约定在本文件与各 `references/`，六类外部能力的完整文档内置在 `bundled/<模块名>/`（含各自 `SKILL.md`、`scripts/`、`references/`），按需只读对应模块，不一次性全读。

**核心能力：投文案即出片。** 用户给一段纯文本文案、没有参考音频时，走全免费默认链路一键出 MP4：
`edge-tts 配音+SRT` → `build_composition.py 自动分镜` → `HyperFrames check + render`。

**图片素材（可选，自动探测）：** 用户提供了图片时，图片按句分配到各场景做全屏背景，自动加渐变遮罩保证文字可读、加 Ken Burns 缓慢推近避免静止帧。`produce.py` **自动探测**工程目录下的图片（`images/`、`pictures/`、`photos/`、`图片/`、`素材/` 目录，或工程根目录散放的图片），有图片就自动用上，**无需手敲 `--images`**——这是"以后自动跑"的默认行为。要指定来源用 `--images`（图片目录或逗号分隔的文件）；要强制不用图片用 `--no-images`。图片数少于场景数时循环复用（每句独立副本，避免重复告警）；不支持图片自带文字（会与叠加文字打架），提示用户用干净图片；图片复制到工程 `assets/images/`，不修改原图。

配音策略：
- **无参考音频（默认）**：内置 edge-tts 免费通用音色旁白，一次生成语音 + 逐句 SRT（见 `bundled/edge-tts-voiceover/SKILL.md`）。
- **有参考音频且要克隆**：内置免费声音克隆，用 3–30 秒授权录音（见 `bundled/free-voice-clone/SKILL.md`）。
- **点名 ElevenLabs**：先确认 Key 与费用（见 `bundled/elevenlabs-tts/SKILL.md`）。

## 触发条件

- 投文案/脚本就要完整视频、一键出片、文案转视频。
- 用户给图片/照片，要配文案做成图片视频、图文视频、照片动效成片。
- 用代码生成视频：HyperFrames / HTML 转视频 / React + Remotion。
- 视频配音：免费配音 / 免密钥旁白 / 音色克隆 / ElevenLabs / 文字转语音。
- 字幕：音频或视频转 SRT / 自动加字幕 / 字幕与配音对齐。
- 组合需求：写稿 + 配音 + 字幕 + 出 MP4，或把能力配成流程。

不用于纯图片/PPT 美化、不涉及视频的问答、或仅讨论概念不实际制作。

## 内置模块（bundled/，按需只读对应目录）

| 模块目录 | 显示名 | 读取时机 | 负责 |
| --- | --- | --- | --- |
| `bundled/edge-tts-voiceover/` | 免费旁白配音（edge-tts） | **默认配音**：只有文案、无参考音频时 | 免费免密钥配音，一次生成 mp3 + 逐句 SRT |
| `bundled/free-voice-clone/` | 免费声音克隆（中英文） | 用户给了 3–30 秒授权录音且明确要克隆时 | IndexTTS2/2.5 克隆，情感/语速 |
| `bundled/hyperframes-cli-workflow/` | HyperFrames CLI 工作流 | HTML/CSS 合成、时间线、检查/预览/渲染时 | 脚手架、lint/check、快照、render |
| `bundled/remotion-video-toolkit/` | Remotion 视频创作 | React 组件、数据驱动、图表/3D、批量渲染时 | Composition、动画、字幕组件、CLI 渲染 |
| `bundled/elevenlabs-tts/` | 语音合成（elevenlabs-tts） | **可选升级**：用户点名 ElevenLabs 或指定音色/质量时 | ElevenLabs 语音生成（付费） |
| `bundled/ai-subtitle-generator/` | 字幕生成｜音频转字幕·SRT | 已有音视频要转写、或用户要求云端识别时 | 识别、SRT、字幕烧录（按量计费） |

这些模块已完整并入本 skill，不再是独立顶层 skill。模块内命令/API 细节以各自 `SKILL.md` 和 `references/`、`scripts/` 为准；不可用时明确告知，不假装执行。免费链路失败时如实报告，绝不静默切换到付费服务。

## 决策树

1. **已有成片/录音只要字幕**：读 `bundled/ai-subtitle-generator/SKILL.md`（或用户要免费时用本地字幕方案），生成 SRT 后烧录。
2. **从零做新视频，只有文案、无参考音频（默认路径）**：走「一键出片」——内置 edge-tts 配音+SRT → `build_composition.py` 自动分镜 → HyperFrames 渲染。详见下方「一键出片流程」。若用户同时给了图片，加 `--images` 走图片背景路径。
3. **从零做新视频，有授权参考音频且要克隆**：读 `bundled/free-voice-clone/SKILL.md` 生成配音；字幕优先用配音时间信息，缺失时再用 edge-tts 同源 SRT 或识别服务。
4. **用户点名 ElevenLabs**：读 `bundled/elevenlabs-tts/SKILL.md`，先确认 Key 与费用授权。
5. **视觉路线选择**：页面式/快出片/要 Studio 审片 → HyperFrames；组件化/模板复用/数据驱动/批量 → Remotion；用户不关心实现时默认 HyperFrames。
6. **渲染位置**：默认本地。云端渲染、Lambda、付费 API 必须先取得明确同意。

## 一键出片流程（投文案即出片）

准备好纯文本文案（**一句话一行**，每行 = 一个场景 = 一条 SRT），存为 `script.txt`，然后一条命令跑完：

```bash
python "C:/Users/Administrator/.workbuddy/skills/ai-video-production-pipeline/scripts/produce.py" \
  --script script.txt \
  --out-dir "./my-project" \
  --template statement \
  --voice zh-CN-XiaoxiaoNeural \
  --resolution landscape

# 带图片素材：图片目录或逗号分隔的多张图片
python ".../produce.py" --script script.txt --out-dir "./my-project" \
  --template minimal --images "D:/photos/旅行照片"
```

`produce.py` 自动完成：
1. edge-tts 生成 `assets/voiceover.mp3` + `subtitles/captions.srt`（同源时间轴，免识别服务）。
2. **自动校验**（失败即中止，共四道）：
   - TTS 产物落地：mp3/SRT 必须存在、非空；SRT cue 数必须等于脚本文本行数——不等说明 edge-tts 拆/并了句子，会静默丢掉你的原句措辞，直接中止并要求「一句一行」重排。
   - skill 结构 + 图片配置：调用 `scripts/quick_validate.py` 校验（路径存在/格式/数量 vs 场景数）。
   - 句数异常再兜底：`build_composition.py` 遇到行数≠cue 数时打印明确 WARN，不再静默回退到 SRT 文本。
   - 成片验收：`render` 后用 ffprobe 核对 MP4 存在、非空、时长（对最后一句字幕）、分辨率、音轨；渲染命令退出码非 0 但 MP4 校验通过时按成功处理并告警（规避遥测命令被安全策略拦截的误报）。
3. `build_composition.py` 按句拆场景、套模板、写 `index.html`（背景持续运动，中文用 sans-serif）。
4. HyperFrames `check --json` 门禁 + `render` 出 `final.mp4`。

> 校验脚本是本 skill 自带的 `scripts/quick_validate.py`（**不是** WorkBuddy 内置的同名全局工具）。它是唯一承载 `--images` 校验逻辑的地方，可独立运行：`python scripts/quick_validate.py <skill目录> --images <图片路径> --scenes <句数>`。放在 skill 内，升级 WorkBuddy 不会被覆盖。

参数：
- `--template`：`statement`（大字金句，通用默认）/ `cards`（编号要点卡）/ `minimal`（极简）。
- `--voice`：见 `bundled/edge-tts-voiceover/SKILL.md` 音色表；英文用 `en-US-*`。
- `--resolution`：`landscape` 1920×1080 / `portrait` 1080×1920 / `square`。
- `--rate`：语速如 `+10%`。
- 图片（默认自动）：把图片放进工程的 `images/`（或 `pictures/`/`photos/`/`图片/`/`素材/`）目录，或散放在工程根目录，`produce.py` 会自动识别并用作背景，无需额外参数。按句分配、不足循环复用，做全屏背景 + 渐变遮罩 + Ken Burns 推近；图片复制到工程 `assets/images/`，原图不动。用干净无文字的图片。
- `--images`：显式指定图片来源（目录或逗号分隔文件），覆盖自动探测。
- `--no-images`：强制关闭自动探测，即使工程里有图片也用模板背景。
- 校验默认自动执行，无需开关；校验逻辑在 `scripts/quick_validate.py`（支持 `--images`），出片前自动跑，失败即中止。
- 中文多音字修正默认自动执行：词典 `scripts/pronunciation_fixes.json`（如 `一行→一航`），配音前替换同音词纠正发音、配音后把字幕还原成原文，画面文字不变。`--pron-file <json>` 用自定义词典、`--no-pron` 关闭——用法见下方「多音字修正与 `--pron-file`」。
- `--no-render`：只生成工程和 HTML，停在本地预览前。
- `--output`：MP4 文件名，默认 `final.mp4`。

### 多音字修正与 `--pron-file`

edge-tts 会把中文多音字按上下文猜错（如「一句话一行」的「行」háng 读成 xíng）。SSML `<phoneme>` 标签在本链路无效（文本被 XML escape），所以 `produce.py` 默认走「同音字替换 + 字幕还原」：配音前把词典里的 `from`（显示词）换成 `to`（等长同音词）喂 TTS，配音后把 SRT 里的 `to` 还原成 `from`；画面文字取原始 `script.txt`，全程不变。

- **默认**：读 skill 自带 `scripts/pronunciation_fixes.json`，当前含 `一行→一航`。直接跑即可，无需参数。

- **`--pron-file <json>`**：改用你自己的词典文件（绝对路径）。给某个项目定制读音时，先写一个 JSON 词典，例如 `./pron.json`：

  ```json
  {
    "fixes": [
      { "from": "一行", "to": "一航" }
    ]
  }
  ```

  字段说明：`fixes` 是修正规则数组；每条 `from` 是字幕/画面显示的原文词，`to` 是只喂给 TTS 的等长同音词。需要多条就往数组里加，例如：

  ```json
  {
    "fixes": [
      { "from": "一行", "to": "一航" },
      { "from": "音乐", "to": "音月" }
    ]
  }
  ```
  （`音乐→音月`：`月`是单音字 yuè，可纠正把「乐」读成 lè 的情况；仅作结构示例，实际只放你确实遇到误读的词。）

  完整命令（可直接复制运行，其他参数照常带）：

  ```bash
  python "C:/Users/Administrator/.workbuddy/skills/ai-video-production-pipeline/scripts/produce.py" \
    --script "./my-project/script.txt" \
    --out-dir "./my-project" \
    --template statement \
    --voice zh-CN-XiaoxiaoNeural \
    --resolution landscape \
    --pron-file "./pron.json"
  ```

  若词典路径写错或 JSON 无法解析，`produce.py` 会打印 WARN 并**退回原始脚本**继续出片（不中止），注意听发音是否回退。

- **`--no-pron`**：完全关闭修正、用原始脚本配音（如确认音色不会读错、或词典误伤时）。示例：
  ```bash
  python "C:/Users/Administrator/.workbuddy/skills/ai-video-production-pipeline/scripts/produce.py" \
    --script script.txt --out-dir "./my-project" --no-pron
  ```
- **词典规则**：`from`/`to` 必须**字数相同**（否则时间轴错位）；用**词组级**匹配而非单字（避免「行」→「航」把「行走」也读错）；只放实测会被读错的词；一词多语境读音不同（「一行人」读 xíng）时删掉该条或改写文案。
- 判定成功的标准：发音正确、SRT 字幕正确、画面文字正确、原始 `script.txt` 零改动。详见 `bundled/edge-tts-voiceover/SKILL.md`。

脚本内置的环境处理：自动定位 ffmpeg/ffprobe 并设 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH`；自动把系统 Chrome 设为 `CHROME_PATH` / `PUPPETEER_EXECUTABLE_PATH`，绕开 chrome-headless-shell 下载限速（见「环境预检」）。

## 手动分步流程（需要精细控制时）

### 0. 需求确认
能由上下文推定的就不问。只在涉及付费、音色克隆授权、或画幅/风格确实无法判断时才确认。默认：横屏 16:9、通用音色、随文案长度自动定时长、零付费。

### 1. 环境预检
- 免费配音：edge-tts 已装（`python -m edge_tts --version`）；未装用 `python -m pip install edge-tts`（**官方 PyPI 源，清华镜像无此包**）；需联网。
- 免费克隆：需 3–30 秒授权录音，建议 5–15 秒 PCM wav；可选免费 `MODELSCOPE_API_TOKEN`。
- HyperFrames：Node 22.19+、FFmpeg。FFmpeg/FFprobe 缺失时**直接安装并配置，无需询问**：本机在 `<FFmpeg 安装目录>`，已写入 PATH 与 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH`。
- **Chrome 渲染坑（重要）**：HyperFrames 渲染要 `chrome-headless-shell`，其下载常被限速，会卡在 `Checking browser...`。处理：设 `CHROME_PATH` / `PUPPETEER_EXECUTABLE_PATH` 指向系统 Chrome（`C:\Program Files\Google\Chrome\Application\chrome.exe`），`produce.py` 已自动设置这两个变量来绕开下载。若以前跑崩残留了 `~/.cache/hyperframes/.chrome.install.lock` 或 `.chrome-staging-*`，需手动删除它们（脚本不负责清锁）；check/snapshot 用内置浏览器，不受影响。
- Remotion：Node 18+、React 18+，`npx create-video@latest` 初始化。
- 所有密钥只放环境变量，禁止写入聊天、工程文件或技能目录。

### 2. 资产制作
- 默认配音：内置 edge-tts，`--file script.txt` 一次生成 `assets/voiceover.mp3` + `subtitles/captions.srt`；视频时长由配音时长决定。
- 克隆配音：内置 `bundled/free-voice-clone/`，回报输出路径与克隆摘要。
- 字幕：默认直接用 edge-tts 同源 SRT，校对人名/数字/断句；`bundled/ai-subtitle-generator/` 仅用于已有音视频转写或用户要求云端识别时（按量计费，先说明）。

### 3. 画面制作
- 自动：`build_composition.py` 按 SRT 逐句拆场景、套模板生成 `index.html`；有 `--images` 时按句给场景铺图片背景（遮罩 + Ken Burns）。
- 图片素材注意：只用干净图片（自带文字会与字幕叠字）；横屏 1920×1080、竖屏 1080×1920，不符会 `object-fit: cover` 裁边；图片少于句子数时循环复用。
- 手动 HyperFrames：`npx hyperframes init 目录 --skip-skills`，编写 `index.html`，lint → check → snapshot → preview → render。中文 CSS 禁用系统字体名，统一 `sans-serif`。
- 手动 Remotion：按 `bundled/remotion-video-toolkit/` 规则建 Composition、接字幕、`npx remotion render`。

### 4. 质检与交付
- `ffprobe` 核对成片时长、分辨率、音轨与计划一致。
- 抽关键帧实际查看：字幕不遮挡、对比度够、音画对齐。
- 试听配音：音色/情感/语速/中英混合符合要求。
- HyperFrames 默认停在预览等确认；用户明确要文件、说「不要停下」、或走「一键出片」时直接渲染。
- 交付列出成片路径、工程目录、字幕文件；默认零付费，用了付费服务需明确列明。

## 目录约定

```text
project/
├── script.txt                 # 用户文案，一句一行
├── assets/voiceover.mp3        # 配音（edge-tts 或克隆）
├── assets/reference.wav        # 可选：克隆参考音频
├── assets/images/              # 可选：用户图片副本（--images 自动复制，原图不动）
├── subtitles/captions.srt      # 逐句字幕
├── index.html                  # HyperFrames 合成（自动生成）
└── final.mp4                   # 成片
```

## 门禁与禁忌

- 不在用户确认前调用付费 API 或云端渲染；免费链路失败不静默切付费。
- 不把 API Key 写进聊天、脚本、日志或仓库。
- 只克隆用户本人或已授权声音；按平台规则标注 AI 生成内容。
- HyperFrames 命令统一用 `npx hyperframes ...`，不用 `npm run` 包装命令。
- `check --json` 的 stdout 可能混入提示行，优先读 `.hyperframes/artifacts/checks/` 下最新报告。
- 不把字幕压在平台按钮区、标题区或已有文字上。
- edge-tts 走在线非官方接口，生产链路提示备用方案；不声称完全离线。

## 详细参考

- 一键出片模板、三套视觉模板、字幕对齐检查表、故障处理见 `references/workflows.md`。
- 本 skill 的合并/维护标准与复用指南（目录结构、双份同步、路径与文档规范、四道校验、复用 Checklist）见 `references/STANDARDS.md`——新增或修改模块、重建同类 skill 时先对照它。
