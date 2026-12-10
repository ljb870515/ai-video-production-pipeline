# 环境与故障排查

## doctor：环境体检

```bash
npx hyperframes doctor
npx hyperframes doctor --json     # 智能体用；永远退出 0
```

检查项：版本、Node.js（≥22）、CPU、内存、磁盘、环境变量、FFmpeg、FFprobe、Chrome、Docker、容器里的 /dev/shm。**永远退出 0**，必须用 JSON 的 `.ok` 字段判定，不要看退出码：

```bash
npx hyperframes doctor --json | jq -e '.ok' >/dev/null
```

只校验编码依赖：

```bash
npx hyperframes doctor --json | jq -e \
  '[.checks[] | select(.name == "FFmpeg" or .name == "FFprobe")] | length == 2 and all(.ok)'
```

顶层 `ok` 也包含 Docker、本地语音服务等可选项，本地渲染不必装它们。

FFmpeg 不在 PATH 时，可用环境变量指向可执行文件（设到启动 HyperFrames 的环境里）：

```bash
export HYPERFRAMES_FFMPEG_PATH="/absolute/path/to/ffmpeg"
export HYPERFRAMES_FFPROBE_PATH="/absolute/path/to/ffprobe"
```

Windows 用 shell 的环境变量语法指向 `ffmpeg.exe` / `ffprobe.exe`。不要把二进制放进项目目录——自动发现会刻意忽略项目内的 FFmpeg（来源不可信）。

**Windows 安装实测**：`winget install Gyan.FFmpeg` 会去 GitHub 下载 release，在国内网络下可能报 `InternetOpenUrl() failed / 0x80072f0d`。改用可直连的官方镜像：

```bash
curl -L -o ffmpeg.zip "https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip"
unzip -q ffmpeg.zip
export HYPERFRAMES_FFMPEG_PATH="/c/Users/用户名/.workbuddy/binaries/ffmpeg/ffmpeg-9.1-essentials_build/bin/ffmpeg.exe"
export HYPERFRAMES_FFPROBE_PATH="/c/Users/用户名/.workbuddy/binaries/ffmpeg/ffmpeg-9.1-essentials_build/bin/ffprobe.exe"
npx --yes hyperframes@latest doctor --json    # 确认 FFmpeg / FFprobe / Chrome 的 ok 均为 true
```

注意：Git Bash 下路径要写成 `/c/Users/...` 形式；`doctor --json` 的顶层 `ok` 还含可选项，只要必填项（Node、FFmpeg、FFprobe、Chrome）为 true 即可开跑。

## browser：Chrome 管理

```bash
npx hyperframes browser ensure   # 找到或下载固定版本 Chrome
npx hyperframes browser path     # 打印可执行文件路径
npx hyperframes browser clear    # 清除缓存的 Chrome
```

固定版本是为了跨机器像素级可复现。渲染报 Chrome 错误时先 `browser ensure`，再 `doctor --json` 确认。

## 常见症状与处理

| 症状 | 处理 |
| --- | --- |
| Chrome 缺失或启动失败 | `npx hyperframes browser ensure` |
| 重型页面导航/就绪超时 | 提高 `check` / `snapshot` 的 `--timeout`、`render --browser-timeout` |
| 非常规编码看起来黑屏 | 保持 `--proxy`（默认开） |
| Linux 渲染慢 | summary 第二行看 `screenshot` + `software gpu`，这是慢路径 |
| `browserSkipped: true` | 合成没加载成功：检查根合成有 `data-composition-id`，再查 linter 崩溃与浏览器启动 |
| `capture` 失败或生成 `BLOCKED.md` | 残缺文件一概不用，换新 `-o` 目录重试 |
| `preview-not-running` | 先 `preview --background`，再跑 context 命令 |
| `ambiguous-preview-server` | 按错误列出的候选端口加 `--port` 重跑 |
| `no-selection` | 请用户在 Studio 中点选目标，不要从截图猜 |
| CDP 参数被拒 | `--remote-debugging-port` 必须同时提供 `--browser-path` 与 `--user-data-dir` |
| 磁盘紧张 | `clean --dry-run` 先看，再 `clean`；`--global` 清其他项目。不要删 `.hyperframes` |
| 沙箱内 Chrome 秒退（macOS seatbelt） | 这是宿主机级限制，不是安装问题。编译检查仍可做；把已检查的合成 + 阻塞说明交给用户，让用户到沙箱外渲染或用 `render --docker` / 云端。**不要自建 PIL/SVG 栅格化替代渲染** |

## 不保证能修复的情况

- 浏览器被宿主机沙箱阻断：立即写明阻塞并交付已检查的合成，不要为了「有 MP4」去伪造渲染。
- JSON 路径里的 `$HOME` 是脱敏占位，不要试图还原。
- `doctor --json` 顶层 `.ok` 为 false 但 FFmpeg/FFprobe/Chrome 都 ok：可能只是 Docker 或本地语音服务缺失，不影响本地渲染。
