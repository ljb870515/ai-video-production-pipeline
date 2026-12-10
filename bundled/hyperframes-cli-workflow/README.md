# HyperFrames CLI 工作流

通过 `npx hyperframes` 命令编排 HTML/CSS 视频项目——脚手架、静态检查、浏览器门禁、快照审片、Studio 预览、时间线编辑与本地/容器渲染。

- 固定顺序：脚手架 → 检查 → 看帧 → 预览 → 渲染，用 JSON 输出做客观判定，不凭感觉交付
- 命令统一写作 `npx hyperframes 命令名`，不用项目自带 `npm run` 包装（超时中断时 `check` 会写盘报告，`npm run` 会被 SIGTERM 直接杀死）

## 安装

本模块已内置在 `ai-video-production-pipeline` 的 `bundled/hyperframes-cli-workflow/` 下，作为流水线的一个按需读取模块使用，**不要再单独复制到 skills 目录安装**。完整命令契约见 [SKILL.md](./SKILL.md)。

## 依赖与说明

- 依赖 **Node.js 22.19+** 与 **FFmpeg / FFprobe**。首次或渲染报错先跑 `npx hyperframes doctor --json`，但该命令**永远退出 0**，必须读 JSON 的 `.ok` 字段判定。
- 非交互 shell 用 `npx --yes hyperframes@latest` 避免安装确认提示；智能体/CI 调用一律优先 `--json`，同一轮验证循环复用同一个 `HYPERFRAMES_RUN_ID`。
- 工作目录就是项目根目录；`init` 在无 TTY 下自动进入 flag-only 模式，只有用户明确要求模板才传 `--example 模板名`。
- 本机 `produce.py` 已自动定位 ffmpeg 并把系统 Chrome 设为 `CHROME_PATH` / `PUPPETEER_EXECUTABLE_PATH` 绕开 headless-shell 下载；但**不负责清理残留锁**，若 `.chrome.install.lock` / `.chrome-staging-*` 卡住需手动删。

## 核心开发循环（不得跳步）

1. **脚手架**：`npx hyperframes init 目录 --skip-skills`（`--skip-skills` 必传；可加 `--resolution portrait|landscape|square`、`--video`/`--audio`）。
2. **写合成**：编辑 `index.html` 与 `compositions/`，先跑 `lint`。中文视频 CSS **不要写 `Microsoft YaHei` / `PingFang SC` 等系统字体名**（lint 报 `font_family_without_font_face`），用通用 `sans-serif`。
3. **门禁检查**：`npx hyperframes check --json`，修复每个 error。stdout 可能混入提示行，直接管道给 JSON 解析器会失败；报告存到 `.hyperframes/artifacts/checks/*.json`，取最新文件最稳。`browserSkipped: true` 表示浏览器没跑，不代表通过；对比度失败带 `suggestedColor` 可直接采纳；`0 samples` 要排查合成挂载。
4. **看帧**：`npx hyperframes snapshot --at 时间点`，并**实际读取**生成的 PNG（`.hyperframes/artifacts/snapshots/`）。每个场景取中间帧，确认不是黑屏或挂载缺陷。
5. **预览**：`npx hyperframes preview --background`，确认 URL 返回 HTTP 200，把 Studio 链接交用户并**等待确认**——默认停在这里。
6. **渲染**：确认后 `npx hyperframes render --quality looks -o out.mp4`（档位 `draft`/`looks`/`delivery`）。渲染后用 ffprobe 核对时长与根合成 `data-duration`/`data-width`/`data-height` 一致，再抽看解码帧。

## 命令速查

| 任务 | 命令 |
| --- | --- |
| 开始 | `init 目录 --skip-skills`、`capture url`（抓外部网页后再确认） |
| 读项目 | `info`、`compositions`、`timeline --json`、`docs 主题` |
| 检查 | 编写中 `lint`；交付门禁 `check --json`（含 lint、运行时、布局、动效、对比度） |
| 看帧 | `snapshot`（`--at`/`--range`/`--composition`/`--zoom`/`--angle`/`--against`）、`keyframes`、`compare`、`audio` |
| 改时间线 | `timeline` 的 `move`/`trim`/`split`/`set`/`duplicate`/`delete`/`apply`/`undo`/`ids` |
| 展示与输出 | `preview`、`play`、`render` |
| 环境维护 | `doctor`、`browser`、`upgrade`、`clean`、`usage` |

`captions` 不是命令：先 `transcribe` 再按字幕规则处理；`validate`/`inspect`/`layout` 是 `check` 的废弃别名，不要用。

## 时间线编辑与渲染位置

- 时间线：`timeline --json` 取片段绝对时间与 `#id`（缺 id 先 `timeline ids`）；编辑用 `timeline move|trim|split|... --plan --json` 预览，去掉 `--plan` 执行，保存 `receipt`，用 `timeline undo receipt.json` 回滚。任何 `timeline` 命令都**不改根合成 `data-duration`**，需延长时手动改。
- 渲染位置：本地 `render --quality looks -o out.mp4`；可复现容器 `render --docker --strict -o out.mp4`；变量批量 `render --batch rows.json -o "renders/{name}.mp4"`；云端/Lambda/Cloud Run 仅当用户主动要求且接受账号与费用（见 `references/cloud-optional.md`）。
- HyperFrames 有**账号级全局渲染锁**：并发 render 后者会被拒，必须串行。30 秒视频通常一两分钟，前台运行即可。

## 参考文档索引

| 文件 | 何时读取 |
| --- | --- |
| `references/scaffold-and-check.md` | 执行 `init`/`capture`/`lint`/`check`/`snapshot`/`keyframes` 前 |
| `references/preview-and-render.md` | 执行 `preview`/`play`/`render` 前 |
| `references/timeline-editing.md` | 用户要求移动、裁剪、拆分、复制、删除片段时 |
| `references/troubleshooting.md` | 环境报错、渲染失败、磁盘或浏览器问题时 |
| `references/conventions.md` | 确认 JSON 字段、严格标志、清理与目录约定时 |
| `references/cloud-optional.md` | 仅当用户主动要求云端或 Lambda/Cloud Run 渲染时 |

## 与主流水线的关系

「投文案即出片」走主 skill `ai-video-production-pipeline` 的 `produce.py`（已封装好本模块的环境变量与门禁）；本模块用于需要精细控制 HTML 合成、手动审片或时间线编辑的场景。媒体预处理（TTS、转写、去背景）不属于本模块，交给对应媒体技能。
