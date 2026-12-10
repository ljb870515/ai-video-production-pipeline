# 统一标准与复用指南

本文件记录 `ai-video-production-pipeline` 在「多技能合并为单一整体 skill」过程中确立的全部标准与约定，供以后维护、新增模块或重建同类 skill 时直接复用。当前版本：`v1.5.0`。

> 定位：这是**维护者元文档**（给未来的自己/协作者看），不是运行时流程。运行时流程见 [workflows.md](./workflows.md)，能力路由见 [SKILL.md](../SKILL.md)。

---

## 0. 两个副本与同步铁律

| 副本 | 路径 | 用途 |
| --- | --- | --- |
| 用户级（主） | `C:\Users\Administrator\.workbuddy\skills\ai-video-production-pipeline` | 全局可用，所有项目可触发 |
| 项目级（D 盘） | `~/.workbuddy/skills/ai-video-production-pipeline` | 项目级专用 |

- **任何改动必须两份同步**，改完用 `diff -qr <A> <B>` 确认无差异（含隐藏文件、`__pycache__` 要清理干净再比）。
- 合并前备份保留在 `<你的备份目录>`，回滚时从此处取。
- 两份结构、字节完全一致是验收硬指标，不是「差不多」。

---

## 1. 目录结构标准

```
ai-video-production-pipeline/          # 单一整体 skill，顶层只允许这 4 项
├── SKILL.md                           # 入口：触发条件、决策树、门禁、参数
├── scripts/                           # 流水线自动化脚本（3 个，见下）
│   ├── produce.py                     # 一键主控：配音→校验→分镜→门禁→渲染→验收
│   ├── build_composition.py           # 按 SRT 拆场景、套模板、生成 index.html
│   └── quick_validate.py              # skill 自带校验器（结构 + 图片）
├── references/
│   ├── workflows.md                   # 端到端模板（模板 0/0b/A/B/C + 检查表）
│   └── STANDARDS.md                   # 本文件：维护与复用标准
└── bundled/                           # 6 个内置能力模块，按需只读对应目录
    ├── edge-tts-voiceover/            # 默认配音（免费、免密钥）
    ├── free-voice-clone/              # 免费声音克隆（中英文）
    ├── elevenlabs-tts/                # 可选付费升级
    ├── hyperframes-cli-workflow/      # HTML/CSS 代码成片
    ├── remotion-video-toolkit/        # React 组件化成片
    └── ai-subtitle-generator/         # 音视频转字幕（按量计费）
```

铁律：
- **不再有顶层子技能目录**。6 个能力已物理合并进 `bundled/`，旧顶层目录一律删除。
- 每个 `bundled/<模块>/` 至少含 `SKILL.md` + `README.md`；有可执行逻辑的加 `scripts/`，有细则的加 `references/`。
- **按需只读对应模块**：不一次性把 6 个模块全部读进上下文。
- 所有模块文档统一声明「已内置，不要再单独复制到 skills 目录安装」。

---

## 2. 命名标准

- skill `name` 必须 hyphen-case：`^[a-z0-9-]+$`，不以 `-` 开头/结尾、不含 `--`，`description` 不含尖括号（由 `quick_validate.py` 结构校验强制）。
- 免费克隆模块统一叫 **`free-voice-clone`**，历史别名 `fvc-bi` 全部清零（代码展示文本、文档、路径）。
- 视觉模板固定三种：`statement`（默认）/ `cards` / `minimal`。

---

## 3. 路径标准（最容易出错，重点复用）

- **合并后路径**：所有旧路径改为统一 skill 内路径，例：
  `C:\Users\Administrator\.workbuddy\skills\ai-video-production-pipeline\bundled\free-voice-clone\scripts\tts.py`
- **旧路径清零**：改完要扫描**所有技能目录**（不止本 skill），确认无残留旧路径。
- **禁止假 fallback**：代码里不许出现「只找一个不存在的相对目录就认定工具缺失」的写法。统一用 `find_tool()` 思路：先遍历 `PATH`，再遍历候选目录列表（如 `free-voice-clone/scripts/tts.py` 的 `_ffmpeg_tool_dirs()`）。
- **硬编码路径要有前置候选**：`produce.py` 仅保留 4 处硬编码路径作为兜底候选（ffmpeg / ffprobe / 两处系统 Chrome 位置），且都在前置候选之后才命中，实测有效才算合格。
- **文档路径必须真实**：ffmpeg 查找顺序写实际顺序——`PATH` → `HYPERFRAMES_FFMPEG_PATH`/`HYPERFRAMES_FFPROBE_PATH` → `<FFmpeg 安装目录>` → 技能内 `tools/` → 常见安装位置。文档里不许写实际不存在的目录。

---

## 4. 文档标准

- **README 统一五段结构**：标题/要点 → 安装 → 依赖与说明 → 能力速查 → 与主流水线关系。6 个模块 README 全部按此结构（31–96 行）。
- **零死链**：文档里引用的路径/文件必须真实存在。Remotion 本机模块只含 `SKILL.md`，原 `rules/*.md` 分册未随包提供——已删除 29 个死链表格，改为指向源仓库；细则以 7 类速查表覆盖全部 29 分册要点，**不落地原文文件**（避免再制造死链）。
- **零失实表述**：已修正并需长期保持的例子——Chrome 清锁不是脚本自动做（需手动删 `.chrome.install.lock`/`.chrome-staging-*`）；Remotion 不再声称本机有 29 个 rules 文件；图片数量校验措辞为「少于场景数允许循环复用，不中止」；统一用「模块」而非「子技能」。
- 免费链路失败**如实报告**，绝不写成「自动切换付费」。

---

## 5. 出片链路与四道校验标准

文案格式铁律：**一句话一行**，每行 = 一个场景 = 一条 SRT。

默认全免费链路：`edge-tts 配音+SRT` → `build_composition.py 自动分镜` → `HyperFrames check + render` → `final.mp4`。

`produce.py` 自动执行的四道校验（失败即中止）：

| # | 校验 | 实现 | 失败条件 |
| --- | --- | --- | --- |
| 1 | TTS 产物落地 | `verify_tts_outputs()` | mp3/SRT 不存在或空；SRT cue 数 ≠ 脚本文本行数（edge-tts 拆/并句会静默改写原句） |
| 2 | skill 结构 + 图片配置 | `quick_validate.py`（`--images`） | frontmatter 不合规；图片路径不存在/格式不支持/空文件 |
| 3 | 句数异常兜底 | `build_composition.py` | 行数 ≠ cue 数时打印明确 WARN，不再静默回退到 SRT 文本 |
| 4 | 成片验收 | `verify_rendered_mp4()` + ffprobe | MP4 不存在/空、时长不足、分辨率不符、无音轨 |

渲染命令退出码非 0 但 MP4 经 ffprobe 校验通过时，按成功处理并告警（规避遥测命令被安全策略拦截的误报）。

`quick_validate.py` 要点：
- 是**本 skill 自带**校验器，**不是** WorkBuddy 内置同名全局工具；升级 WorkBuddy 不会被覆盖。
- 唯一承载 `--images` 校验逻辑的地方。可独立运行：
  `python scripts/quick_validate.py <skill目录> --images <图片路径> --scenes <句数>`
- 图片数少于场景数 → 允许（循环复用、每句独立副本），不算失败；只有路径不存在/格式不支持/空文件才中止。

### 中文多音字修正标准

edge-tts 会把中文多音字按上下文猜错（如「一句话一行」的「行」háng 被读成 xíng），SSML `<phoneme>` 在本链路无效（文本被 XML escape，`communicate.py:122`）。统一解法：**同音字替换 + 字幕还原**，在 `produce.py` 自动完成：

- 词典 `scripts/pronunciation_fixes.json`：`{"from": "显示词", "to": "等长同音词"}`，如 `一行 → 一航`。
- 配音前把 `from`→`to` 写临时稿 `assets/script.tts.txt` 喂 TTS；配音后把 SRT 里的 `to` 还原为 `from`；画面文字本就取原始 `script.txt`。
- 结果：发音对、字幕对、画面文字对、原始脚本零改动；校验（`verify_tts_outputs`）在还原后执行，cue 数不受影响。
- 控制：`--pron-file <json>` 自定义词典、`--no-pron` 关闭。
- 词典规则：`from`/`to` 必须**等长**（否则时间轴错位）；**词组级**匹配而非单字（避免「行」→「航」误伤「行走」）；只放实测误读的词；一词多语境读音不同（「一行人」读 xíng）时删条或改写文案。

---

## 6. 图片素材标准

- 三种来源：自动探测工程目录（`images/`、`pictures/`、`photos/`、`图片/`、`素材/` 或根目录散放）→ `--images` 显式指定 → `--no-images` 强制关闭。
- 按句顺序分配，不足循环复用；复制到工程 `assets/images/NN_name.ext`，**不改动原图**。
- 全屏 `object-fit: cover` + 渐变遮罩（保字幕可读）+ Ken Burns 推近（scale 1→1.12，同时避免 `dead_stretch` 门禁报错）。
- 只用干净无文字图片；图片只做背景，信息主体仍走字幕条。与三套模板都兼容（`minimal` 最突出图片）。

---

## 7. 环境标准

- **FFmpeg/FFprobe**：缺失时**直接安装配置，无需询问**；本机在 `<FFmpeg 安装目录>`，已写入 PATH 与 `HYPERFRAMES_FFMPEG_PATH`/`HYPERFRAMES_FFPROBE_PATH`。下载限速时用 npm 包 `@ffmpeg-installer/win32-x64`、`@ffprobe-installer/win32-x64` 取二进制。
- **Chrome**：渲染需 chrome-headless-shell，下载常被限速卡在 `Checking browser...`。`produce.py` 自动设 `CHROME_PATH`/`PUPPETEER_EXECUTABLE_PATH` 指向系统 Chrome 绕开下载；**清锁需手动**删除残留 `.chrome.install.lock`/`.chrome-staging-*`，脚本不负责。
- **edge-tts**：`python -m pip install edge-tts`，用官方 PyPI 源（清华镜像无此包）；走在线非官方接口，需联网，生产链路要提示备用方案，不声称完全离线。
- **密钥**：只放环境变量，禁止写入聊天、脚本、日志、工程文件。
- HyperFrames `check --json` 的 stdout 可能混入提示行，优先读 `.hyperframes/artifacts/checks/` 下最新报告；渲染全局锁需串行。

---

## 8. 复用 Checklist（新增/修改模块时逐条过）

- [ ] 顶层仍是 4 项，新能力放进 `bundled/<模块>/`，含 `SKILL.md` + `README.md`
- [ ] README 按五段结构，声明已内置、不要单独安装
- [ ] 所有路径指向合并后 skill，无旧路径、无 `fvc-bi`；已扫全部技能目录
- [ ] 工具查找用 PATH + 候选目录，无「只找不存在目录」的假 fallback
- [ ] 文档引用的文件真实存在，无死链、无失实表述
- [ ] 新校验逻辑若涉及图片，接入 `quick_validate.py --images`
- [ ] 改动同步到用户级 + D 盘两份
- [ ] `diff -qr` 两份一致、清理 `__pycache__`
- [ ] `python scripts/quick_validate.py <skill目录>` 输出 `VALID`
- [ ] `python -m py_compile scripts/*.py` 通过、`--help` 正常
- [ ] 冒烟测试跑通（含一次真实出片 + ffprobe 验收）

---

## 9. 一句话总结

**单一整体 skill + bundled 按需加载 + 双份严格同步 + 真实路径与文档 + 四道强制校验 + 全免费默认链路**——这六条是整套统一工作的核心，复用时先对齐这六条，再展开细节。
