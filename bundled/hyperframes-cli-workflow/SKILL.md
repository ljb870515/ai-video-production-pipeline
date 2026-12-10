---
name: hyperframes-cli-workflow
version: 1.0.0
display_name: HyperFrames CLI 工作流
display_name_en: HyperFrames CLI Workflow
description: 通过 npx hyperframes 命令编排 HTML/CSS 视频项目的工作流——脚手架初始化、静态检查、浏览器门禁、快照审片、Studio 预览、时间线片段编辑与本地/容器渲染。当用户要用 HTML 合成制作 MP4、需要检查动画布局与对比度、需要移动裁剪拼接时间线片段，或排查 HyperFrames 渲染环境问题时使用；要求 Node.js 22.19+ 与 FFmpeg。
description_zh: 通过 npx hyperframes 命令编排 HTML/CSS 视频项目的工作流——脚手架初始化、静态检查、浏览器门禁、快照审片、Studio 预览、时间线片段编辑与本地/容器渲染。当用户要用 HTML 合成制作 MP4、需要检查动画布局与对比度、需要移动裁剪拼接时间线片段，或排查 HyperFrames 渲染环境问题时使用；要求 Node.js 22.19+ 与 FFmpeg。
description_en: "Orchestrate HTML/CSS video projects through npx hyperframes - scaffolding, linting, browser gates, frame snapshots, Studio preview, timeline editing, and local or container rendering. Use when creating MP4s from HTML compositions, checking animation layout and contrast, editing timeline clips, or troubleshooting HyperFrames render environments. Requires Node.js 22.19+ and FFmpeg."
agent_created: true
---

# HyperFrames CLI 工作流

## 概述

HyperFrames 把「时间驱动的 HTML 合成」渲染成视频。本技能提供 `npx hyperframes` 的**命令契约与质量闸门**：让智能体按固定顺序完成脚手架 → 检查 → 看帧 → 预览 → 渲染，并用 JSON 输出做客观判定，而不是凭感觉交付。

所有命令统一写作 `npx hyperframes 命令名`，不要改用项目自带的 `npm run` 脚本或其他包装命令——超时中断时 `check` 会把报告写盘，而 `npm run` 会立刻被 SIGTERM 杀死。每个命令都有 `--help`，多数支持 `--json`；失败时输出以 `✗` 开头，附带 `Fix:` 行并非零退出。

**适用边界**：媒体预处理（TTS、转写、去背景、节拍）不属于本技能，交给相应媒体技能；云端渲染、账号登录、分享发布等环节本技能不主动执行，涉及费用或外部状态必须由用户明确决定。

## 环境与约定

- 依赖 **Node.js 22.19+** 与 **FFmpeg / FFprobe**。首次使用或渲染报错时先跑 `npx hyperframes doctor --json`，但注意该命令**永远退出 0**，必须读 JSON 的 `.ok` 字段判定。
- Windows 上 `winget install Gyan.FFmpeg` 可能因 GitHub 下载被拦而失败；此时从 `https://www.gyan.dev/ffmpeg/builds/` 下载 essentials zip，解压到项目外目录，再用 `HYPERFRAMES_FFMPEG_PATH` / `HYPERFRAMES_FFPROBE_PATH` 指向 `bin/ffmpeg.exe` 与 `bin/ffprobe.exe`（见 `references/troubleshooting.md`）。
- 非交互 shell 下用 `npx --yes hyperframes@latest` 可避免 npx 的安装确认提示；下文简写为 `npx hyperframes`。
- 工作目录就是项目根目录；也可在任意命令后加项目路径参数（如 `npx hyperframes lint ./my-video`）。
- 本环境为无 TTY 的非交互 shell：`init` 会自动进入 flag-only 模式并生成居中空白合成。只有用户明确要求从模板起步时才传 `--example 模板名`。
- 智能体/CI 调用一律优先 `--json`。同一轮验证循环复用同一个 `HYPERFRAMES_RUN_ID`。
- 不要因为检查通过就渲染：渲染的触发条件是用户已在预览中确认、明确要文件、或明确要求「不要停下来」。

## 核心开发循环

按顺序执行，不得跳步：

1. **脚手架**：`npx hyperframes init 目录 --skip-skills`。`--skip-skills` 必须传——安装其他 AI 技能属于用户步骤，不由智能体代劳。需要指定比例时加 `--resolution portrait|landscape|square`，有素材时加 `--video`/`--audio`。
2. **写合成**：编辑 `index.html` 与 `compositions/`。第一遍写完后跑 `npx hyperframes lint` 拿早期反馈；结构改动后再跑一次。不要在 `check` 前紧接着重复跑一次独立 `lint`。**中文视频不要在 CSS 里写 `Microsoft YaHei` / `PingFang SC` 等系统字体名**——lint 会报 `font_family_without_font_face` error，改用通用 `sans-serif`（Chrome 会自动回退到可用的中文字体）。
3. **门禁检查**：`npx hyperframes check --json`，修复每一个 error。**注意**：`check --json` 的 stdout 可能混入进度/提示行，直接管道给 JSON 解析器会失败；报告会存到 `.hyperframes/artifacts/checks/*.json`，取最新文件读取最稳。`check` 一次启动浏览器，合并静态检查、运行时、布局、动效、对比度审计。判定要点：
   - `browserSkipped: true` 表示浏览器根本没跑（无合成可加载、linter 崩溃或浏览器启动失败），此时布局/对比度段落为空**不等于通过**。
   - 单个采样点出现的问题（如正在入场的瞬态）降级为 info，不设闸门。
   - 对比度失败是 error，报告里带 `suggestedColor`，可直接采纳改色，不必看截图。
   - `"0 samples"` 表示什么都没检查到，需要排查合成是否挂载。
   - 3 秒以上的视频若 `sweep_static` 判无可见变化会失败。
   - 布局类问题默认视为缺陷；若确认是有意叠层，用 `data-layout-allow-overflow` / `data-layout-allow-overlap` / `data-layout-allow-occlusion` 显式放行。
4. **看帧**：`npx hyperframes snapshot --at 时间点` 并**实际读取生成的 PNG**（在 `.hyperframes/artifacts/snapshots/`）。这是「看见视频」的方式。有子合成时，每个场景各取一个中间帧；画面只有零星无样式文字或缺少主角，通常是挂载缺陷。带视频的场景渲染后要逐场景快照，确认面板真的显示画面而不是黑屏。
5. **预览**：`npx hyperframes preview --background`，确认返回的 URL 返回 HTTP 200，把 Studio 项目链接交给用户并**等待确认**，除非用户已要求文件或明确不要停下。默认停在预览，这就是循环的终点。
6. **渲染**：收到确认后 `npx hyperframes render --quality looks -o out.mp4`。迭代中用 `draft`，最终交付用 `delivery`。渲染后确认文件非空，用 `ffprobe` 核对时长与根合成的 `data-duration`、`data-width`、`data-height` 一致，再抽看解码帧。

细节见 `references/scaffold-and-check.md` 与 `references/preview-and-render.md`。

## 命令速查

| 任务 | 命令 |
| --- | --- |
| 开始 | `init 目录 --skip-skills`、`capture url`（抓取外部网页后再确认内容） |
| 读项目 | `info`、`compositions`、`timeline --json`、`docs 主题` |
| 检查 | 编写中 `lint`；交付门禁 `check --json`（含 lint、运行时、布局、动效、对比度） |
| 看帧 | `snapshot`（`--at 时间点`、`--range START,END`、`--composition 合成id`、`--zoom`、`--angle`、`--against 视频`）、`keyframes`、`compare`、`audio` |
| 改时间线 | `timeline` 的 `move`、`trim`、`split`、`set`、`duplicate`、`delete`、`apply`、`undo`、`ids` |
| 展示与输出 | `preview`、`play`、`render` |
| 环境维护 | `doctor`、`browser`、`upgrade`、`clean`、`usage` |

`captions` 不是命令：先 `transcribe`，再按字幕规则处理。`validate`、`inspect`、`layout` 是 `check` 的废弃别名，不要用。

## 时间线编辑

用户说「把片尾移到 9 秒」「把 logo 动画裁到 2 秒」这类需求时使用，让编辑结果保持 Studio 原生形状：

- `npx hyperframes timeline --json` 列出所有片段，带绝对时间 `absStart`/`absEnd`、所属 `file` 和编辑命令要用的 `#id` 引用。缺 id 时先跑 `timeline ids` 补上。
- `npx hyperframes timeline move|trim|split|set|duplicate|delete 引用 … --plan --json` 先预览单次编辑；确认无误后去掉 `--plan` 重跑。
- `--start`、`--end`、`--duration` 分别设定单边或长度。
- 编辑会因为与相邻片段重叠、或超出合成末尾而被拒绝。此时用 `--overwrite`，或先移走相邻片段；任何 `timeline` 命令都不改根合成 `data-duration`，需要延长时先手动改它。
- 一次做多处编辑：写 JSON 计划文件（如 `[{"verb":"move","ref":"#outro","time":"9"}]`），再 `timeline apply plan.json --json`。每次执行都打印 `receipt`，保存它；`timeline undo receipt.json` 可回滚。

细节见 `references/timeline-editing.md`。

## 渲染位置

| 需求 | 命令 |
| --- | --- |
| 本地渲染 | `render --quality looks -o out.mp4`（档位 `draft` / `looks` / `delivery`） |
| 可复现容器 | `render --docker --strict -o out.mp4` |
| 变量批量出片 | `render --batch rows.json -o "renders/{name}.mp4"` |
| 本机无 Chrome/FFmpeg | 云端渲染（需账号与费用，先取得用户同意，见 `references/cloud-optional.md`） |

30 秒视频通常一两分钟，前台运行即可。只有超过工具超时才考虑后台运行：用独立进程组、输出到日志，并以日志中 `Render (complete|failed)` 作为完成信号轮询；不要用 `pgrep -f` 匹配，那会命中轮询进程自身导致超时。

## 命令失败排查

| 现象 | 处理 |
| --- | --- |
| Chrome 缺失或启动失败 | `npx hyperframes browser ensure`；`doctor --json` 仍退出 0，读 `.ok` 判定 |
| 重型页面来不及就绪 | 提高 `check` / `snapshot` / `render` 的 `--timeout` 或 `--browser-timeout` |
| 非常规编码看起来黑屏 | 保持 `--proxy`（默认开启） |
| Linux 渲染慢 | 看 summary 第二行是否 `screenshot` + `software gpu`，这是慢路径 |
| `capture` 失败或生成 `BLOCKED.md` | 忽略其残缺产物，换新的 `-o` 目录重试 |
| 磁盘紧张 | `clean --dry-run` 先看再 `clean`；不要整体删除 `.hyperframes`（里面有项目历史） |
| 预览目标指代不清 | `preview --context --json --context-fields selection`；`no-selection` 时请用户在 Studio 里点选目标 |

完整诊断步骤见 `references/troubleshooting.md`，通用约定见 `references/conventions.md`。

## 参考文档

| 文件 | 何时读取 |
| --- | --- |
| `references/scaffold-and-check.md` | 执行 `init`、`capture`、`lint`、`check`、`snapshot`、`keyframes` 之前 |
| `references/preview-and-render.md` | 执行 `preview`、`play`、`render` 之前 |
| `references/timeline-editing.md` | 用户要求移动、裁剪、拆分、复制、删除片段时 |
| `references/troubleshooting.md` | 环境报错、渲染失败、磁盘或浏览器问题时 |
| `references/conventions.md` | 需要确认 JSON 字段、严格标志、清理与目录约定时 |
| `references/cloud-optional.md` | 仅当用户主动要求云端或 Lambda/Cloud Run 渲染时 |
