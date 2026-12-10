# Remotion 视频创作

用 React + Remotion 编写代码生成程序化视频——组件化、数据驱动、批量变体、图表与 3D 动画。

- React 组件逐帧渲染，JSON props 批量出变体视频
- 支持字幕、图表、3D、转场，CLI / Node.js / Lambda / Cloud Run 渲染

## 安装

本模块已内置在 `ai-video-production-pipeline` 的 `bundled/remotion-video-toolkit/` 下，作为流水线的一个按需读取模块使用，**不要再单独复制到 skills 目录安装**。完整用法与命令示例见 [SKILL.md](./SKILL.md)。

## 依赖与说明

需要 Node.js 18+、React 18+，`npx create-video@latest` 脚手架。本机安装的模块**只含 `SKILL.md`**（另有安装元信息 `_skillhub_meta.json`），原技能市场的 `rules/*.md` 分册未随包提供。下方「Rules 细则速查」是从源仓库 (github.com/shreefentsar/remotion-video-toolkit) 的 29 个 `rules/*.md` 提炼的要点摘要，供本机直接查阅；**完整代码样例与示例文件仍需在线查原仓库的 `rules/` 目录**，本机不缓存这些分册原文。

## Rules 细则速查（源自原仓库 29 个分册）

### 核心铁律（贯穿所有分册）

- 所有动画**必须**由 `useCurrentFrame()` 驱动，按秒书写再乘 `useVideoConfig()` 的 `fps`。
- **禁用** CSS `transition` / `animation`、Tailwind `transition-*` / `animate-*`——渲染会闪烁或不正确。
- 媒体文件放 `public/`，用 `staticFile()` 引用（返回编码 URL，支持子目录部署）；远程 URL 可直用，但需 CORS。
- 媒体一律用 Remotion 组件（`<Img>` / `<Video>` / `<Audio>`），保证渲染前加载完成，避免白帧。

### 基础与合成

| 分册 | 要点 |
| --- | --- |
| `compositions.md` | `<Composition>` 定义 component / width / height / fps / durationInFrames，通常放 `src/Root.tsx`。`defaultProps` 必须 JSON 可序列化（支持 Date/Map/Set/staticFile），props 用 `type` 而非 `interface` 保证类型安全。`<Folder>` 分组（仅字母数字连字符）；`<Still>` 单帧图无需 duration/fps。 |
| `assets.md` | `public/` + `staticFile()` 引用图片/视频/音频/字体；特殊字符 `#?&` 自动编码；远程 URL 免 `staticFile()`。 |
| `calculate-metadata.md` | `<Composition calculateMetadata>` 在渲染前动态设定时长、尺寸、props、默认输出名与 codec；用 `getMediaMetadata()` 读媒体时长，`abortSignal` 取消 Studio 中过期请求。返回值字段均可省略，覆盖 Composition 同名 props。 |

### 动画、时间轴与转场

| 分册 | 要点 |
| --- | --- |
| `animations.md` | 动画只走 `useCurrentFrame()`，以秒为单位乘 `fps`；禁 CSS 动画与 Tailwind 动画类。 |
| `timing.md` | `interpolate()` 线性插值（默认不 clamp，需显式 `extrapolateLeft/Right: "clamp"`）；`spring()` 默认 `mass:1 damping:10 stiffness:100` 带回弹，推荐无回弹配 `{damping:200}`，支持 `delay` / `durationInFrames`、与 interpolate 组合、spring 间做数学运算；`Easing.in/out/inOut` 配 `quad/sin/exp/circle` 曲线，支持三次贝塞尔。 |
| `sequencing.md` | `<Sequence>` 延迟出现，默认 absolute fill，`layout="none"` 取消包裹；**始终用 `premountFor` 预挂载**；`<Series>` 顺序播放，`offset` 负值做重叠；序列内 `useCurrentFrame()` 从 0 起；可嵌套。 |
| `trimming.md` | `<Sequence from={负值}>` 裁开头（内部帧从正值起）；`durationInFrames` 裁结尾；嵌套序列同时实现裁剪 + 延迟。 |
| `transitions.md` | `<TransitionSeries>` 全屏转场；`fade()` / `slide({direction:'from-left'})` 等，配 `linearTiming` / `springTiming`；转场会重叠相邻场景，**总时长 = 各段之和 − 转场时长**（60+60−15=105 帧）；`getDurationInFrames()` 取转场帧数。 |

### 媒体（图 / 视频 / 音频 / GIF / Lottie）

| 分册 | 要点 |
| --- | --- |
| `images.md` | 必须用 `<Img>`，禁原生 `<img>`、Next `<Image>`、CSS `background-image`；`staticFile()` 本地图、模板字符串做动态路径（序列帧/头像/主题图标）；`getImageDimensions()` 取尺寸。 |
| `videos.md` | `@remotion/media` 的 `<Video>`；`trimBefore/trimAfter` 按**秒**裁剪；`<Sequence>` 延迟；`style` 控尺寸；`volume` 静态或回调、`muted`；`playbackRate` 变速（不支持倒放）、`loop`、`toneFrequency` 调音高（仅服务端渲染生效，Studio/Player 无效）。 |
| `audio.md` | `@remotion/media` 的 `<Audio>`；`trimBefore/trimAfter` 按**帧**裁剪；`<Sequence>` 延迟；`volume` 静态或按帧回调（回调帧从音频起播算，非合成帧）、`muted`、`playbackRate`（不支持倒放）、`loop`、`loopVolumeCurveBehavior`（repeat/extend）；多音轨叠加多个 `<Audio>`。 |
| `gifs.md` | `<AnimatedImage>` 同步时间轴播放 GIF/APNG/AVIF/WebP（仅 Chrome/Firefox）；`fit`（contain/cover/fill）、`loopBehavior`、`playbackRate`；`getGifDurationInSeconds()` 取时长；不兼容时用 `@remotion/gif` 的 `<Gif>`。 |
| `lottie.md` | `@remotion/lottie`；fetch 资源并用 `delayRender()` / `continueRender()` 包裹加载，存入 state 后用 `<Lottie>` 渲染；支持 `style` 动画。 |

### 字幕与文字动画

| 分册 | 要点 |
| --- | --- |
| `import-srt-captions.md` | `@remotion/captions` 的 `parseSrt()` 解析 `.srt`；`staticFile()` 读 `public/` 下字幕或 `fetch()` 远程 URL；解析后为 `Caption` 格式，可用所有 captions 工具。 |
| `display-captions.md` | `@remotion/captions` 的 `createTikTokStyleCaptions()` 按 `combineTokensWithinMilliseconds` 分页；逐页 `<Sequence>` 渲染；`tokens` 做逐词高亮。 |
| `transcribe-captions.md` | 三种转写：`@remotion/install-whisper-cpp`（服务端本地、快且免费，需服务器）、`@remotion/whisper-web`（浏览器 WASM、免服务器但慢）、`@remotion/openai-whisper`（云端付费）。 |
| `text-animations.md` | 打字机效应用 `useCurrentFrame()` 逐字符**切字符串**（不要逐字符 opacity）；逐词高亮用字符串切片模拟马克笔。 |

### 字体与测量

| 分册 | 要点 |
| --- | --- |
| `fonts.md` | 推荐 `@remotion/google-fonts`（类型安全、自动阻塞渲染，`waitUntilDone()` 等待加载，只指定所需 weights/subsets）；本地字体用 `@remotion/fonts` 的 `loadFont()`（文件放 `public/`，多字重分别加载），在组件顶层或提前导入的文件中调用。 |
| `measuring-text.md` | `@remotion/layout-utils` 的 `measureText()`（结果缓存）、`fitText()`（适配宽度求字号）、`fillTextBox()`（检测溢出）；先加载字体再测量，用 `validateFontIsLoaded`；测量与渲染属性一致；用 `outline` 代替 `border`。 |
| `measuring-dom-nodes.md` | 容器有 `scale()` 变换会使 `getBoundingClientRect()` 失准，用 `useCurrentScale()` 修正测量。 |

### 图表与 3D

| 分册 | 要点 |
| --- | --- |
| `charts.md` | 用普通 React/HTML/SVG/D3 绘图；禁用第三方库自带动画；柱状图逐条错峰动画、饼图用 `stroke-dashoffset` 从 12 点方向展开。 |
| `3d.md` | `@remotion/three` 的 `<ThreeCanvas>` 必须带 `width`/`height` 与灯光；动画只能由 `useCurrentFrame()` 驱动，**禁用 `useFrame()`**、shader/模型自主动画（渲染会闪）；内部 `<Sequence>` 的 `layout` 必须为 `none`。 |

### 渲染与样式

| 分册 | 要点 |
| --- | --- |
| `rendering.md` | CLI `npx remotion render`，常用 flag：格式、分辨率/帧范围、CRF（默认 18，越低越清晰）、`--concurrency`、`--props` JSON 或文件；codec：h264（默认兼容）/h265（小）/vp8、vp9（webm）/prores（mov）/gif。Node API `@remotion/renderer`：`bundle()` + `renderMedia()` / `renderStill()` / buffer 渲染；云端 `@remotion/lambda`（单次上限 15 分钟、分片并行拼接）或 Cloud Run；Express 暴露 HTTP 渲染端点。性能：bundle 一次复用、组件内禁网络请求、预缩放图片、长片分段。 |
| `tailwind.md` | 项目装了 Tailwind 就可以用；仍禁用 `transition-*` / `animate-*` 类，动画一律 `useCurrentFrame()`；需先在 Remotion 项目安装启用 Tailwind。 |

### 媒体探测工具（Mediabunny）

| 分册 | 要点 |
| --- | --- |
| `can-decode.md` | `canDecode()` 在播放前检测浏览器能否解码视频；上传/拖拽场景用 `BlobSource`。 |
| `extract-frames.md` | `extractFrames()` 按时间戳抽帧做缩略图/filmstrip；回调按元数据动态算时间戳；`AbortSignal` 取消、`Promise.race` 超时。 |
| `get-audio-duration.md` | Mediabunny 读音频时长，浏览器/Node/Bun 通用；本地文件用 `FileSource`，Remotion 中用 `staticFile()`。 |
| `get-video-dimensions.md` | Mediabunny 读视频宽高，用法同上（UrlSource / FileSource / staticFile）。 |
| `get-video-duration.md` | Mediabunny 读视频时长，用法同上。 |

## 与主流水线的关系

字幕 / 配音 / 时长对齐优先走主 skill `ai-video-production-pipeline` 的 edge-tts 同源 SRT 与 `build_composition.py`（HyperFrames 路线），无需依赖这些 Remotion 分册。只有选 Remotion 手动路线（组件化 / 数据驱动 / 批量变体）时才按上面细则与 [SKILL.md](./SKILL.md) 的 Quick start 编写。
