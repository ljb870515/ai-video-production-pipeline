# AI 视频制作流水线

> **投文案即出片**：给一段纯文本脚本，自动完成配音、逐句字幕、分镜画面、渲染编码，直接产出 MP4。
> 免费优先，支持自备图片素材，全文案可一句话交给 Agent 完成。

这是一个 WorkBuddy Skill：把 HyperFrames、Remotion、edge-tts、免费声音克隆、字幕生成等能力整合为**单一入口**，按任务自动选择路径，不需要手动拼装多个技能。

## 特性

- **一键出片**：文案 → `edge-tts` 配音 + SRT → 自动分镜 → HyperFrames 渲染 → 成片验收。
- **免费优先**：无参考音频时走免费 edge-tts；有授权录音可走内置免费声音克隆；ElevenLabs 仅作可选的付费升级。
- **图片素材**：自动探测项目内的图片目录，按句分配到场景做全屏背景，附渐变遮罩与 Ken Burns 缓慢推近；少于场景数时循环复用，不修改原图。
- **多音字修正**：内置等长同音词词典（如「一行→一航」），只改配音不改字幕与画面，支持自定义词典。
- **四道校验**：TTS 产物、脚本/SRT 句数对齐、结构与图片、成片 ffprobe 验收，失败即中止。
- **可移植**：FFmpeg / Chrome 按环境变量 → PATH → 项目目录 → 系统标准位置自动探测，无硬编码私人路径。

## 安装

任选一种：

1. **WorkBuddy 客户端**：左侧栏「专家 · 技能 · 连接器」→ 技能 → 添加技能 → 上传技能，选择本仓库的 ZIP 包。
2. **Git 克隆**：把本仓库克隆到用户级技能目录，保留仓库根目录这一层：
   ```bash
   git clone <本仓库地址> ~/.workbuddy/skills/ai-video-production-pipeline
   ```
3. **直接下载**：下载仓库 ZIP 并解压到 `~/.workbuddy/skills/`，确保 `SKILL.md` 位于 `ai-video-production-pipeline/` 目录内。
4. **项目级**：解压到 `<你的项目>/.workbuddy/skills/`，仅该项目可见。

安装后**新开一个会话**才会完全生效（已加载技能的旧会话本次仍可用）。

## 环境依赖

| 依赖 | 用途 | 安装 |
| --- | --- | --- |
| Python 3.10+ | 主流程 | python.org，加入 PATH |
| edge-tts | 免费配音 + SRT | `pip install edge-tts` |
| Node.js 22.19+ | 运行 HyperFrames | nodejs.org，加入 PATH |
| FFmpeg / FFprobe | 渲染编码与成片验收 | 加入 PATH，或设置 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH` |
| Google Chrome / Chromium | 渲染浏览器 | 装到系统默认位置即可，脚本会自动探测 |

## 快速开始

### 在 WorkBuddy 里

直接说需求即可，技能会按描述自动匹配：

- 「用这段文案出个视频，一句一行：……」
- 「用这几张照片配文案做个图文视频」
- 「用我这段录音克隆声音读这段话」
- 「给这个 mp4 加字幕」

也可在输入框输入 `/`，从已安装技能中手动选择 `ai-video-production-pipeline`。

### 命令行

```bash
python SKILL_DIR/scripts/produce.py \
  --script script.txt \
  --out-dir ./my-project \
  --template statement \
  --voice zh-CN-XiaoxiaoNeural \
  --resolution landscape
```

`SKILL_DIR` 替换为本技能所在目录。**文案规则：一句一行**，每一行对应一句字幕和一个画面。

## 参数速查

| 参数 | 作用 |
| --- | --- |
| `--script` | 文案路径，一句一行（必需） |
| `--out-dir` | 输出目录（必需） |
| `--template` | 视觉模板：`statement` / `cards` / `minimal` |
| `--voice` | edge-tts 音色，默认 `zh-CN-XiaoxiaoNeural` |
| `--resolution` | `landscape` 或 `portrait` |
| `--images` | 指定图片目录或逗号分隔的图片文件 |
| `--no-images` | 强制不使用图片 |
| `--pron-file` | 自定义多音字修正词典 |
| `--no-pron` | 关闭多音字修正 |
| `--no-render` | 只生成工程与 HTML，不渲染 |
| `--output` | MP4 文件名，默认 `final.mp4` |

自定义词典的完整 JSON 格式与命令示例见 `SKILL.md` 的「多音字修正与 `--pron-file`」小节。

## 图片素材

把图片放进工程目录下的 `images/`、`pictures/`、`photos/`、`图片/`、`素材/`，或直接散放在工程根目录，脚本会自动使用；也可用 `--images` 显式指定。图片会被复制到 `assets/images/`，原图不动。建议使用不带文字的干净图片，避免与叠加字幕打架。

## 多音字修正

内置词典 `scripts/pronunciation_fixes.json` 默认含「一行→一航」。流程是：配音前把原文替换为等长同音词 → 生成 mp3 和 SRT → 把 SRT 文字还原成原文。画面文字始终取自原始脚本，因此字幕和画面都不会被改写。

自定义词典格式：

```json
{
  "fixes": [
    { "from": "一行", "to": "一航" }
  ]
}
```

规则：`from` / `to` 必须**字数相同**（否则时间轴错位）；用词组级匹配而非单字；只放实测误读的词。多语境词（如「一行人」读 xíng）需删条或改写文案。

## 声音克隆与 ElevenLabs

- **免费克隆**：提供 3–30 秒参考录音走内置的 `free-voice-clone`。只克隆本人或已明确授权的声音；模型权重受 Bilibili Model Use License 约束，商用前请自行确认许可。
- **ElevenLabs**：仅当用户明确点名时启用，会先确认 API Key 与费用。密钥不要写进仓库或脚本。

## 校验机制

1. TTS 产物落地：mp3 / SRT 存在且非空。
2. 结构对齐：一行脚本对应一条 SRT cue，拆句/并句直接中止。
3. 工程校验：`scripts/quick_validate.py` 检查 SKILL.md frontmatter、图片路径与格式，输出 `VALID` 才继续。
4. 成片验收：ffprobe 核对 MP4 时长 / 分辨率 / 音轨。渲染退出码非 0 但 MP4 通过验收时按成功处理并告警（规避某些环境下遥测命令被安全策略拦截的误报）。

## 目录结构

```
ai-video-production-pipeline/
├── SKILL.md              入口：触发条件、决策树、参数、门禁
├── scripts/              主流程 produce.py、自动分镜、校验、发音词典
├── references/           workflows.md（流程模板）、STANDARDS.md（维护标准）
└── bundled/              6 个内置能力模块，按需读取
    ├── edge-tts-voiceover/
    ├── free-voice-clone/
    ├── elevenlabs-tts/
    ├── hyperframes-cli-workflow/
    ├── remotion-video-toolkit/
    └── ai-subtitle-generator/
```

## 内置模块归属

本技能把以下能力以内置模块形式随包分发，版权与许可归各自原作者所有，使用前请遵守其原始条款：

- `ai-subtitle-generator`：含原始 `LICENSE.txt`；配音字幕能力由灵声妙语（Quips）开放 API 提供，稿件拼接层为 MIT 许可。
- `free-voice-clone`：基于 B 站 Index 团队开源的 IndexTTS2/2.5。
- `remotion-video-toolkit`：来源 [github.com/shreefentsar/remotion-video-toolkit](https://github.com/shreefentsar/remotion-video-toolkit)。
- `edge-tts-voiceover` / `elevenlabs-tts` / `hyperframes-cli-workflow`：来源与许可见各模块 README。

本仓库自身未指定开源许可证；如需再分发或商用，请先确认上述上游许可。

## 已知事项

- edge-tts 依赖微软提供的免费在线服务，可用性受其接口影响；发音质量因音色而异。
- HyperFrames 渲染完成后可能调用遥测命令，在受限环境下会产生非 0 退出码，但成片验收以 MP4 为准。
- 免费声音克隆需要本地模型权重，首次运行可能较慢；请确保有授权录音。

---

有问题先看 `SKILL.md` 与 `references/workflows.md`；维护与二次开发见 `references/STANDARDS.md`。
