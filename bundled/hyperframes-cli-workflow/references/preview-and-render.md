# 预览与渲染

## preview：Studio 审阅界面

```bash
npx hyperframes preview --background            # 后台持久会话（智能体 shell 用这个）
npx hyperframes preview --background --no-open  # 不打开浏览器
npx hyperframes preview --background --open     # 打开浏览器
npx hyperframes preview --background --port 4567
npx hyperframes preview --stop                  # 审阅结束后停止
npx hyperframes preview --context --json --context-fields selection
npx hyperframes preview --selection --json
```

要点：

- 交付给用户的必须是 **Studio 项目链接** `http://localhost:端口/#project/项目名`，不是 `index.html` 路径。用命令实际打印的 URL，并确认返回 HTTP 200。
- 首次为某文件夹启动会打开 Studio，之后默认不再动浏览器。整个审阅期间保持后台服务存活。
- 用户说「改这个」「移动选中的元素」时用 `--context --json --context-fields selection` 取目标；优先用 `selection.target.hfId`，没有稳定 `data-hf-id` 才回退到 selector。返回 `no-selection` 时请用户在 Studio 里点选，不要从截图猜。
- `ambiguous-preview-server` 时按错误列出的候选端口重跑并加 `--port`；`preview-port-mismatch` 同理。
- `open`（桌面应用）前要先 `preview --stop`，桌面应用无法在预览运行时编辑项目。

## play：轻量播放器

```bash
npx hyperframes play            # 当前项目，端口 3003
npx hyperframes play ./my-video
npx hyperframes play --port 8080
```

输出普通 URL `http://localhost:端口`，没有 Studio 的 `#project/` 片段。适合只播放不编辑的分享场景。播放器的 `playback-rate` 属性范围 `[0.1, 5]`，只是预览旋钮，不影响实际渲染的动效速度。

## render：渲染

```bash
npx hyperframes render --quality looks -o out.mp4       # 首次正式编码
npx hyperframes render --quality draft -o preview.mp4   # 快速迭代
npx hyperframes render --quality delivery -o final.mp4  # 最终交付
npx hyperframes render -c compositions/intro.html -o intro.mp4
npx hyperframes render --docker --strict -o out.mp4
npx hyperframes render --batch rows.json -o "renders/{name}.mp4"
npx hyperframes render --format webm
```

质量档位：`draft`（迭代）、`looks`（默认，首次正式）、`delivery`（最终，等价 `high`）；`standard` 仍可用。`looks` 是 CRF 16 + standard preset。

关键参数：

- `--fps`：1–240 或有理数如 `30000/1001`，默认取根合成 `data-fps`，否则 30。60fps 渲染时间翻倍。
- `--resolution`：超采样预设，不能与 `--hdr` 同用，比例必须与合成一致。
- `--crf` 与 `--video-bitrate` 互斥；`--max-bitrate` 需配 `--buffer-size`。
- `--chroma-subsampling 444` 保留细字全分辨率颜色，但更慢、兼容性差，仅限 SDR MP4 + 软件编码器。
- `--workers` / `auto`：每个 worker 起一个 Chrome，约 256 MB。
- `--browser-timeout` 秒数（默认 60）：重型合成可提高。
- `--strict` / `--strict-all`：lint error / warning 时失败；`--strict-variables` 用于变量未声明或类型不符时失败。
- `--variables` / `--variables-file` / `--batch`：变量覆盖与批量出片。

默认输出 `renders/项目名_日期_时间.格式`，需要稳定文件名就显式 `-o`。

**渲染前**：只在用户已在预览中确认、明确要文件、或明确要求不停下时才渲染。检查通过不是理由。

**渲染后**：

1. 确认文件非空。
2. `ffprobe` 核对时长与根合成 `data-duration`，分辨率与 `data-width` / `data-height` 一致。
3. 抽看解码帧，确认画面与预览一致。
4. 读 summary 第二行：`capture path`（`beginframe capture` 或慢路径 `screenshot capture`）、GPU 模式、compile/setup/capture/encode 耗时。`a|b` 表示并行 worker 分歧；`encode (during capture)` 是流式的，不要直接加到 wall time。

## 前台与后台

30 秒视频通常一两分钟，前台跑。只有超过工具超时才后台：独立进程组、输出重定向到日志、以日志中 `Render (complete|failed)` 为完成信号轮询。不要用 `pgrep -f`——它会匹配到轮询循环自身导致一直等到超时。

Linux 上若 summary 显示 `screenshot capture · software gpu` 且有提示，说明 BeginFrame 没跑起来：按提示处理（常见是 `chrome-headless-shell` 缺失或用了 `--resolution` 超采样）。`--docker` / `--no-browser-gpu` 下软件 GL 是预期行为，不是错误。
