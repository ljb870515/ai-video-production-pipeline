# 字幕生成（视频自动加字幕 · 音频转字幕 · SRT）

把本地视频或音频识别成带时间轴的 SRT 字幕（也可导出 TXT 文字稿、JSON 分段）；给文字稿配音时同步出 SRT 和逐句时间轴。识别在云端完成，本地无需显卡。

- 本地视频/音频 → SRT / TXT / JSON；提交前读取实时费率、大小与时长上限，费率变化会被服务端拒绝
- 配音稿一条命令出 `voiceover.wav` + 对齐字幕；任务超时可用 `task_id` 续查，不重复提交

## 安装

本模块已内置在 `ai-video-production-pipeline` 的 `bundled/ai-subtitle-generator/` 下，作为流水线的一个按需读取模块使用，**不要再单独复制到 skills 目录安装**。完整用法、写稿方法与 FAQ 见 [SKILL.md](./SKILL.md)。

## 依赖与说明

- Python 3.9+ 标准库（无需 pip、无需显卡），环境变量 `MIRAGEA_API_KEY`（在 https://www.quips.cn/workspace/api 生成，只放环境变量）。服务地址默认 `https://www.quips.cn`，无需额外设置 `MIRAGEA_BASE_URL`。没 Key 先用 `--dry-run` 离线试跑。
- 识别由灵声妙语（Quips）开放 API 提供，按媒体时长计费；`scripts/miragea_audio.py` 为官方客户端，`scripts/voiceover.py`（稿件拼接层）为原创、MIT 许可（见 `LICENSE.txt`）。示例稿件见 `examples/example.md`。
- 提交前脚本会重读 `capabilities` 的实时每秒费率作为 `expected_rate`；需锁定已确认费率时加 `--expected-rate 数值`。大小/时长超限在本地即报错，不会提交。`--output` 不覆盖已有文件。

## 两种出字幕方式

| 你手上有 | 用什么 | 得到 |
| --- | --- | --- |
| 已录好的视频/音频 | `miragea_audio.py recognize --file 文件 --wait --output 字幕.srt` | SRT；`--subtitle-format txt` 得纯文字稿，`json` 得文本+语言+时间分段 |
| 还没配音的文字稿 | `voiceover.py script 稿件.md -o out` | `voiceover.wav` + 按真实音频时长对齐的 `voiceover.srt` + `manifest.json`

## 快速开始

```bash
python3 scripts/voiceover.py check                    # 离线检查：Python 版本、Key、服务地址
export MIRAGEA_API_KEY=你的key                        # 只放环境变量
python3 scripts/miragea_audio.py capabilities         # 实时模式/标签/字数上限/费率
python3 scripts/miragea_audio.py actors --limit 20    # 账号已有角色与 actor_id
python3 scripts/miragea_audio.py recognize --file 视频.mp4 --wait --output 视频.srt   # 视频加字幕
python3 scripts/miragea_audio.py wait 任务ID --output 视频.srt                        # 超时续查，不重新提交
```

## 核心能力速查

| 项目 | 说明 |
| --- | --- |
| 输出格式 | `srt`（加字幕）、`txt`（文字稿）、`json`（`text`/`language`/`segments[{start,end,text}]`） |
| 音色来源 | 已有角色 `actor_id=`（`actors` 查询），或参考音频 URL `ref=` + 原话 `ref_text=`（克隆） |
| 生成模式 | `expressive`（默认）/ `standard`；语气标签 `tags=标签名`，取 `capabilities` 的 `tags[].label` |
| 语速 | `speed=` 0.25–4，1 为正常；多角色用稿件 `[角色]` 标签，逐句调用后本地拼接 |
| 停顿 | 行内 `[pause 0.6]` / `[停顿 0.6]`；`--gap` 设句间默认停顿 |
| 场景预设 | `--preset koubo/jieshuo/daihuo/shuziren/guanggao/youshengshu`（口播/解说/带货/数字人/广告片/有声书） |
| 改稿复用 | 每句音频存 `out/lines/`，只改那一行重跑，其余复用缓存自动重拼 |
| 离线试跑 | `voiceover.py script ... --dry-run`：不调接口，出静音占位与时间轴查稿件格式 |

## 让识别更准与字幕更好看

- 上传前：背景音乐太响时先压低人声伴奏；只传音轨更快 `ffmpeg -i 视频.mp4 -vn -ac 1 -b:a 64k 音轨.mp3`；超时长上限按段切开分别识别。
- 识别后校对清单：专有名词/人名/品牌/缩写、数字单位写法、每条字幕长度（竖屏建议 12–16 字）、口头禅、首尾时间点。
- 竖屏样式：字幕放下三分之一避开平台按钮与标题区，一屏一句，重点词用花字、SRT 只放干净文本。
- 烧录到视频：软字幕 `ffmpeg -i 视频.mp4 -i 视频.srt -c copy -c:s mov_text 带字幕.mp4`；硬字幕 `ffmpeg -i 视频.mp4 -vf subtitles=视频.srt -c:a copy 成片.mp4`；或剪映「导入字幕」。

## 常见故障

| 现象 | 处理 |
| --- | --- |
| `missing_api_key` | `export MIRAGEA_API_KEY=...` 或加 `--dry-run` |
| `speakers without a voice` | 给该角色补 `actor_id=` 或 `ref=` |
| 401 / 403 | 检查 Key 与账号 API 权限 |
| 400 / 413 | 修参数或减小上传文件、缩短媒体 |
| 409 | 幂等键换输入、或费率已变：确认后重提 |
| 429 | 额度不足或限流，等待或补充额度 |
| 超时/断网 | 同一幂等键重跑或 `wait 任务ID` 续查，不换键重发 |

官方客户端退出码：0 成功（无 `--wait` 时可能仍排队）、1 任务失败、2 客户端/接口错误。

## 合规与在主流水线中的位置

- 只克隆本人或明确授权的声音，不模仿公众人物；按平台规则标注 AI 生成内容；识别他人音视频前取得同意。
- 主流水线默认用 edge-tts 同源 SRT（零成本）；本模块是**按量计费**的云端识别/配音方案，仅用于已有音视频要转写、或用户明确要求云端识别时，使用前先说明费用。
