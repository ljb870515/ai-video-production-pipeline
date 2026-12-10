---
name: remotion-video-toolkit
description: Complete toolkit for programmatic video creation with Remotion + React. Covers animations, timing, rendering (CLI/Node.js/Lambda/Cloud Run), captions, 3D, charts, text effects, transitions, and media handling. Use when writing Remotion code, building video generation pipelines, or creating data-driven video templates.
description_zh: "用 React + Remotion 编写代码生成程序化视频，支持动画、字幕、3D、云端渲染"
description_en: "Programmatic video creation with Remotion + React: animations, rendering, captions, 3D, cloud rendering"
version: 1.4.1
display_name: "Remotion 视频创作"
display_name_en: "Remotion Video Toolkit"
visibility: "public"
---

# Remotion Video Toolkit

Write React components, get real MP4 videos. This skill teaches your AI agent how to build with Remotion — from a first animation to a production rendering pipeline.

本机安装的这个模块**只包含这份 `SKILL.md`**（另有安装元信息 `_skillhub_meta.json`）；原技能市场的 `rules/*.md` 分册未随包提供，因此下方不再列出指向不存在文件的链接。能力概述与 Quick start 可直接用于建项目和出片；需要各主题分册细则时查文末 Source 所列原仓库。

---

## What you can build with this

**Personalized video at scale**
Feed user data as JSON props, render a unique video per user. Think Spotify Wrapped, GitHub Unwrapped, onboarding walkthroughs — one template, thousands of outputs.

**Automated social media clips**
Pull live data (stats, leaderboards, product metrics) and render daily or weekly video posts without anyone touching a timeline editor.

**Dynamic ads and marketing videos**
Swap in customer name, product image, pricing. Same template, infinite variations. Render server-side via API or Lambda.

**Animated data visualizations**
Turn dashboards and KPI reports into shareable video clips with animated charts and transitions.

**TikTok and Reels captions**
Transcribe audio, display word-by-word highlighted subtitles, export ready for upload.

**Product showcase videos**
Auto-generate from your database — images, specs, pricing — straight to MP4.

**Educational and explainer content**
Animated course materials, certificate videos, step-by-step walkthroughs — all driven by code.

**Video generation as a service**
Expose rendering as an HTTP endpoint. Your app sends JSON, gets back a video file.

---

## Requirements

- **Node.js** 18+
- **React** 18+ (Remotion renders React components frame-by-frame)
- **Remotion** — scaffold with `npx create-video@latest`
- **FFmpeg** — ships with `@remotion/renderer`, no separate install needed
- For serverless rendering: **AWS** account (Lambda) or **GCP** account (Cloud Run)

---

## What's inside

本模块在本机只包含 `SKILL.md` 与 `_skillhub_meta.json`（安装元信息）。原作者技能包宣称的 29 个 `rules/*.md` 分册（Compositions / Rendering / Animations / Timing / Captions / 3D / Charts 等）**未随安装提供**，因此这里不列出指向这些文件的链接，避免误认为本机已有这些文档。

- **命令与流程**：以本文件「Quick start」为准（`npx create-video@latest` → `npm start` → `npx remotion render ...`）。
- **分册细则**：需要某一主题的专门说明时，访问文末 Source 给出的原仓库 (github.com/shreefentsar/remotion-video-toolkit) 在线查阅对应 `rules/` 文档；本机不缓存这些文件。
- **字幕 / 配音 / 时长**：优先走主流水线 `ai-video-production-pipeline` 的 edge-tts 同源 SRT 与 `build_composition.py`，无需依赖这些分册。

---

## Quick start

```bash
# Scaffold a project
npx create-video@latest my-video

# Preview in browser
cd my-video && npm start

# Render to MP4
npx remotion render src/index.ts MyComposition out/video.mp4

# Pass dynamic data
npx remotion render src/index.ts MyComposition out.mp4 --props '{"title": "Hello"}'
```

---

## Contribute

**Source:** [github.com/shreefentsar/remotion-video-toolkit](https://github.com/shreefentsar/remotion-video-toolkit)

Missing something? Found a better approach? Open a PR — new rules, improved examples, bug fixes all welcome.

Built by [Zone 99](https://99.zone)
