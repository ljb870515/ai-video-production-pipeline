# 云端与自有云渲染（可选）

仅在用户**主动要求**云端渲染，且明确接受账号登录与费用时使用。本技能默认走本地渲染，不主动引导上云。

## 渲染位置对照

| 需求 | 命令 | 前提 |
| --- | --- | --- |
| 本机无 Chrome/FFmpeg | `npx hyperframes cloud render` | HeyGen 账号登录，按 credit 计费 |
| 自有 AWS | `npx hyperframes lambda render` | 用户自己的 AWS 配置 |
| 自有 GCP | `npx hyperframes cloudrun render` | 用户自己的 GCP 配置 |

- 登录：`npx hyperframes auth login`。云端会上传打包后的项目到 HeyGen 托管云，直接上传上限 200 MB。
- `lambda` / `cloudrun` 的 `--fps` 只接受 24 / 25 / 30 / 60；`hls` 格式不支持这两条路径。
- `cloud render --dry-run --json` 可在接近 200 MB 上限时预检，并给出 `.hyperframesignore` 排查方向；不要因为文件大就忽略素材。
- 付费计划的最终渲染可用 `cloud render --fps 数据帧率 --quality high -o out.mp4`。

## 分享与发布

- `publish` 对新项目已废弃。更新旧链接：`npx hyperframes publish --update <url-or-id>`。
- 审阅分享用 `share`，受众参数 `--public` / `--team` / `--invite-only` / `--private` 受工作区权限限制。`--yes` 不代表用户同意公开，公开受众必须单独确认。
- 分享前读 `npx hyperframes share --status --json`，只有 `ready: true` 才能说视频可观看。
- 出现 `review_confirmation_required` 时，展示 `share --status --json` 里的 review 标题与链接，询问用户后再带 `--review review-id` 重跑，不要自行决定。

## 遥测说明

CLI 自带匿名使用计数；登录后会计入用户账号。本技能不主动调用 `events` / `feedback` / `usage` / `memory` 等遥测与账户类命令。用户如要关闭，可用 `npx hyperframes telemetry disable` 或 `HYPERFRAMES_NO_TELEMETRY=1`。
