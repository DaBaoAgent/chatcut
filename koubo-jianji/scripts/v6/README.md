# v6 口播包装（2026-12-19 固化，29 / 30–33 五条成片口径）

标准：**明快浅色封面 + 纯图形小贴纸 + 思源黑体不加粗白字字幕（重点词薄荷绿放大）+ BGM 副歌起 + 美颜**。
`koubo_cut.py` 已把这些做成默认值，常规流程 `prep → apply → finish --no-export → 补贴纸/字幕重点词 → preview 复核 → caption-gate → render` 即可；本目录是当时跑 29–33 的辅助脚本与生成器留档。

## 一、代码默认值（koubo_cut.py）

| 项 | 默认 | 覆盖方式 |
|---|---|---|
| 字幕字体 | `Noto Sans SC` / `400` / `0.064` / 白字无描边 / shadow `0px 4px 4px #000000` / layout `81,1320,918×73` | plan `caption.style` |
| 封面 | `assets/mg/v6/v4_cover_title.html`（粉底+柠檬黄高亮，props：kicker/line1/line2/titleFont），0–120f，独立「封面标题」轨 | plan `cover`；老模板在 `assets/mg/cover_title.html` |
| 贴纸 | 仍放「贴纸包装」轨（旧 5 个文字模板兜底；v6 用纯图形 `s_*.html`/`v3_*.html` 另行 push） | plan `stickers` |
| BGM | `library:music:warm-vigil`，-10dB，fade 30/45，duck -7.5，**sourceIn 32500000（副歌起）** | plan `bgm.sourceIn` 给值覆盖，`null` 从头播 |
| 美颜 | 主画面每个视频片段：磨皮35 / 美白20 / 匀肤25 / 祛黑眼圈20 / 祛法令纹12 / 亮眼15 | `beauty:false` 关，`beauty.values` 局部覆盖；工程需先在 Desktop 开窗 |
| 音效 | fromFrame 间距 <70f 会 warn（bling 67f，同轨重叠整批 adds 失败） | plan `sfx` |
| clear | `--track` 支持 封面标题 / 贴纸包装 / 画面特效 / 背景音乐 / 音效 | — |

## 二、v6 口径数值

- 字幕重点词：`#8ffbe6`（薄荷绿），`fontSizeScale 1.28`，**每张卡 ≤4 字**；白字 `#ffffff`。
- 口播 -8dB；音效电平 whoosh -8 / pop -10 / reveal -9 / stamp -6 / snappy -5 / confirm -9 / bling -7；音效轨 `audioDucking:null`。
- 结尾特效 `curated:fx-gilded-confetti-drift`，`flakeCount 0.7`，`startFrame = 总帧 − 67`；不加提问问号 builtin 特效。
- 贴纸：纯图形、无文字横幅、小一点有趣一点；**右缘 ≤960**，避开人脸框与字幕带 y1320–1408；红圈类放字幕带下方（y≥1390）；红圈 28f，其它 39–57f；同一轨时间半开区间不得重叠。
- 明快封面颜色：粉底 `#ffd9e8` 一类浅色 + 柠檬黄高亮，**不用黑底黄字厚描边**（用户嫌"脏/太重"）。

## 三、本目录文件

- `ops.py`：30–33 期间的 MCP 快捷操作（`cover` 推明快封面 / `covertrack` 封面挪「封面标题」轨 / `beauty` 美颜 / `bgmsrc` BGM sourceIn / `stickers` 批量加纯图形贴纸 / `updates` 改贴纸框 / `info` / `inspect`）。路径已相对技能目录与 `koubo_cut.ROOT`（`CHATCUT_OUT_ROOT` 可覆盖），换机可直接用；`stickers` 的 spec 里 `file` 填 `assets/mg/v6/` 下的文件名即可。
- `caps.py`：字幕重点词 span 高亮（读工程 timeline JSON，写 `edit_captions` style spans）。
- `gen_mg_30_33.py`：30–33 的 19 个纯图形贴纸 + v3 7 个 + 明快封面 v4 的 HTML 生成器；产物已拷进 `assets/mg/v6/`，新视频可仿照写新贴纸。
- `assets/mg/v6/`：27 个可直接 `push_asset` 的 HTML（`s_*.html` 19 个纯图形贴纸、`v3_*.html` 7 个、`v4_cover_title.html` 明快封面）。

## 四、30–33 踩过的坑

1. 封面 MG 占 [0,120)f 时，贴纸放同一轨且 startFrame<120 → `edit_item adds` 整批 `Cannot place Item ... conflicts`。→ 封面必须独立「封面标题」轨（代码默认已改）。
2. 同轨贴纸/音效时间重叠（哪怕差 1 帧）会整批失败；半开区间 `[start,start+dur)` 边界相接可以。误撞了就把短的那个挪开。
3. 贴纸/封面/字幕改完必须 `preview_timeline` + `measure`（platform douyin）核对右缘 ≤960、不压脸、不压字幕带。
4. 工程需先在 ChatCut Desktop 开窗（`target_project openWindow:true`）才能写美颜等 processing 字段。
5. 成片目录只留原 MOV + 最终 mp4；Z 盘 `.chatcut-export-*` 删不掉用 WMI 外部 `cmd /c rd /s /q`。