---
name: elevenlabs-tts
version: "1.0.0"
display_name: "语音合成（elevenlabs-tts）"
display_name_en: "text-to-speech synthesis (elevenlabs-tts)"
description: "text-to-speech synthesis capability in the creative, voice and multimedia domain. Use when the user wants to 使用 ElevenLabs 生成高质量、多音色的语音. Triggers: elevenlabs-tts, sag. Not for requests unrelated to text-to-speech synthesis. Risk level L1. 中文触发：elevenlabs-tts、sag。"
description_zh: "使用 ElevenLabs 生成高质量、多音色的语音。（类别：六、创意、语音与多媒体类；风险等级：中（调用付费 API 产生费用））当用户需要语音合成相关能力、或提到 elevenlabs-tts、sag 时使用；与语音合成无关的请求不要触发。"
description_en: "text-to-speech synthesis capability in the creative, voice and multimedia domain. Use when the user wants to 使用 ElevenLabs 生成高质量、多音色的语音. Triggers: elevenlabs-tts, sag. Not for requests unrelated to text-to-speech synthesis. Risk level L1."
agent_created: true
---

# 语音合成（elevenlabs-tts）

## 用途

使用 ElevenLabs 生成高质量、多音色的语音。

> 分类：六、创意、语音与多媒体类（creative, voice and multimedia）  
> 技能类型：语音合成  
> 风险等级：中（调用付费 API 产生费用）  
> 门禁档位：**L1** — 涉及读写个人数据或外部账号，先列影响面，关键写操作逐项确认。

## 触发条件

- 用户提到 `elevenlabs-tts`、需要语音合成能力，或提出对应诉求时触发。
- 典型触发词：elevenlabs-tts、使用 ElevenLabs 生成高质量、多音色的语音。
- 关联技能：sag。

## 何时不要使用

- 与语音合成无关的请求：不要触发，交给更合适的技能或直接回答。
- 前置依赖未就绪（未授权 / 缺 CLI / 缺网络）时：**停下并报告**，不要降级为让用户粘贴明文凭据。
- 超出本技能声明范围的目标（其他系统、其他账号）：不越权操作。

## 功能清单

- ElevenLabs 语音合成
- 多音色与情感控制
- 文本转语音

## 标准操作流程

1. 确认输入素材的版权与授权状态，不使用无授权的内容。
2. 明确输出格式/质量/语言等参数，必要时先出小样。
3. 调用外部付费模型（图像/语音/视频）前确认成本与额度。
4. 本地可离线完成的优先本地执行，敏感音频不外传。
5. 交付产物路径与播放/查看方式说明清楚。

## 外部依赖与前置检查

- 依赖：ElevenLabs API Key
- 执行前确认依赖已就绪（账号已授权 / CLI 已安装 / 环境变量已设置）。
- 凭据通过环境变量或密钥管理器注入，不落盘、不进版本控制。
- 详细配置见 `references/setup.md`。

## 典型使用场景

1. 专业配音生成
2. 多语言语音输出

## 使用提示

与 sag 能力相近，按需选择。

## 备注

- 关联技能：sag。
- 本技能由规划规格 README 自动落地生成，操作细节（具体 API/CLI/连接）应在接入真实运行时补全。
- 通用铁律：先验证现状 → 列影响面 → 取得确认 → 再执行；不可逆或涉钱/涉密的动作用最高门禁。
