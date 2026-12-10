# 时间线编辑

目标：用 Studio 自身也会做的编辑方式改时间线，结果仍能被 Studio 识别，避免手工改 HTML 造成结构漂移。

## 读取时间线

```bash
npx hyperframes timeline                 # 表格 + 条形图，按轨道分组
npx hyperframes timeline --json
npx hyperframes timeline ids             # 给缺失片段补 #id
```

JSON 结构 `{timeline: {duration, tracks: [{kind, rows: [...]}]}}`。每行关键字段：

- `id`、标签 `kind`、`trackKind`、`src`、`sourceFile`
- 本地时间 `start` / `duration` / `end`（相对于所在文件）
- **绝对时间 `absStart` / `absEnd`、`file`**：跨子合成比较片段一律用这两个字段，不要用 `start` / `end`
- `trackIndex`、`volume`、`lanes`、`playbackRate`、`audioGroup`
- `durationSource`：`authored` / `media` / `default` / `inner` / `pending`；`pendingReason` 说明为何解析不出时长
- `nested`、`host`、`hostRow`、`children`：只读取一层子合成嵌套

常用查询（jq）：

```bash
TL=$(npx hyperframes timeline --json)
# 某绝对时间正在播放的片段
jq --argjson t 12.5 '[.timeline.tracks[].rows[] | select(.absStart<=$t and .absEnd>$t)]' <<<"$TL"
# 按 id 或 src 找片段
jq --arg q outro '[.timeline.tracks[].rows[] | select(.id==$q or .src==$q)] | .[] | {file,trackKind,absStart,absEnd}' <<<"$TL"
# 同类片段的间隔（正数=空隙，负数=重叠）
jq --arg k video '(.timeline.tracks[] | select(.kind==$k).rows) as $r | [range(0;($r|length)-1) | {a:$r[.].id,b:$r[.+1].id,delta:($r[.+1].absStart-$r[.].absEnd)}]' <<<"$TL"
```

## 单次编辑

```bash
npx hyperframes timeline move    outro --start 9 --plan --json
npx hyperframes timeline trim    intro --end 3.2 --plan --json
npx hyperframes timeline split   vo --at 2.5 --plan --json
npx hyperframes timeline set     bgm --duration 12 --plan --json
npx hyperframes timeline duplicate hook --plan --json
npx hyperframes timeline delete  filler --plan --json
```

流程：先带 `--plan --json` 看预览结果，确认后去掉 `--plan` 重跑真正执行。

- `--start`、`--end`、`--duration` 分别设定左边界、右边界和长度。
- 引用用 `timeline --json` 里的 `#id`；缺 id 先 `timeline ids`。
- 编辑会因为与相邻片段重叠、或超出合成末尾而被拒绝。用 `--overwrite` 允许覆盖，或先移走相邻片段。
- `data-duration` 是根合成的全局时长，任何 `timeline` 命令都不会改它。需要更长时先手动提高 `data-duration`，再编辑片段。
- 每次执行都会打印 `receipt`，保存成文件；回滚用 `npx hyperframes timeline undo receipt.json`。

## 批量编辑

写 JSON 计划文件：

```json
[
  {"verb": "move", "ref": "#outro", "time": "9"},
  {"verb": "trim", "ref": "#logo", "duration": "2"}
]
```

执行：

```bash
npx hyperframes timeline apply plan.json --json
```

同样保存 `receipt` 以便回滚。批量执行后必须重跑 `check --json`，因为时长变化可能引入 `dead_stretch`、`blank_span` 或音频问题。
