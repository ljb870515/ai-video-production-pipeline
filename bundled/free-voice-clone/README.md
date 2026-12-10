# 免费声音克隆（中英文）

基于 B 站 Index 团队开源的 IndexTTS2/2.5 做零样本音色克隆。用户提供 3–30 秒授权参考音频时走这里；只有文案、无参考音频的默认配音请用 `edge-tts-voiceover`。

- 3 秒参考音频即可（建议 5–15 秒），支持中文、英文及中英混合
- 自然语言情感指令（喜/怒/哀/惧等 8 维）与 0.5–1.5x 语速，输出本地 wav + 克隆摘要
- 全部后端免费，免费路径不可用时如实报告，绝不静默切换付费服务

## 安装

本模块已内置在 `ai-video-production-pipeline` 的 `bundled/free-voice-clone/` 下，作为流水线的一个按需读取模块使用，**不要再单独复制到 skills 目录安装**。完整流程、情感映射表、错误话术与验收记录见 [SKILL.md](./SKILL.md)。

## 依赖与说明

- 唯一入口脚本 `scripts/tts.py`（本机路径见 SKILL.md）。调用成功后 stdout 末行输出 JSON 摘要（`output/model/backend/free_tier/ref_duration_sec/emotion/speed/lang/similarity_hint/notes`），日志走 stderr。
- **本模块不自带模型**：`local` 后端依赖 `indextts2-voice-clone` 技能部署的引擎（约 20 GB，首次需单独安装）；未部署时自动走免费公共队列。
- ffmpeg/ffprobe 用于 `.m4a` 转码与非 PCM wav 时长解析，由脚本按 **PATH → HYPERFRAMES_* 环境变量 → 本机 `<FFmpeg 安装目录>` → 技能自带 `tools/` → 常见安装位置** 顺序查找，均不可用时跳过时长校验并在 notes 标注。
- 只克隆用户本人或已明确授权的声音；模型权重受 Bilibili Model Use License 约束，商用前自行确认许可。

## 标准用法

```bash
python <技能目录>/scripts/tts.py \
  --text "今天的会议非常重要，请大家务必准时参加。" \
  --voice "D:/ref/voice.wav" \
  --output "D:/out/meeting.wav" \
  --emotion "严肃、正式" \
  --speed 1.0
```

## 后端链（全部免费，按序回退）

| 顺序 | 后端 | 模型 | 启用条件 |
| --- | --- | --- | --- |
| 1 | `local` | IndexTTS 2.5 本机引擎 | 已部署 `~/.workbuddy/skills/indextts2-voice-clone` 引擎 |
| 2 | `api` | 自托管 IndexTTS2 | 环境变量 `INDEXTTS_API_URL` + `INDEXTTS_API_KEY` 同时存在 |
| 3 | `ms-demo` | IndexTTS-2.5（ModelScope 免费队列） | 配置免费 `MODELSCOPE_API_TOKEN`（魔搭注册即得） |
| 4 | `hf-demo` | IndexTTS（官方 HF Demo，匿名） | 无需 key，但不支持情感/语速 |

## 关键规则速查

| 项目 | 规则 |
| --- | --- |
| 参考音频 | 存在且为 `.wav/.mp3/.ogg/.m4a`，时长 3–30 秒（建议 5–15 秒）；过短/过长按话术报错 |
| `.m4a` | 调用前自动转码为 22050Hz 单声道 wav（依赖上表 ffmpeg 查找链） |
| 语言识别 | 文本含 CJK → `zh`，否则 `en`；IndexTTS 原生处理中英混合 |
| 情感 | 关键词映射到 8 维向量（喜/怒/哀/惧/厌恶/低落/惊喜/平静）；`hf-demo` 不支持，会如实标注 |
| 语速 | 0.5–1.5x，超范围截断并在 notes 标注；`hf-demo` 不支持 |
| 相似度提示 | 基于参考音频质量给「高/中/低」定性判断，不伪造数值；跨语言给保守提示 |
| 全部失败 | 输出 `status:"error"` + 建议话术，绝不切 ElevenLabs 等付费服务 |

## 已知限制

1. 免费公共队列单并发、排队制，高峰可能数分钟或超时；官方实例冷启动加载约 10GB 权重时需等几分钟重试。
2. `hf-demo` 无情感/语速参数；实测匿名请求可能被 ZeroGPU 拒绝，需 HF token。
3. 仅支持中文和英文，不做其他语言适配。
4. 相似度提示是定性判断，真实效果以试听为准（官方 Speaker Similarity 0.87 是论文口径）。

## 与主流水线的关系

流水线默认配音走 `edge-tts-voiceover`；只有用户提供授权录音且明确要求克隆时，才读本模块 SKILL.md 生成 `assets/voiceover.wav`。字幕优先用配音时间信息，缺失时再用 edge-tts 同源 SRT 或识别服务。
