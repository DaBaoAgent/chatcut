# 口播成片包装规范（v4 定稿参数）

以下参数来自 `IMG_5851` 成片 v1→v4 的最终验收版，已固化为 `koubo-jianji` 默认值。
用户提出修改时按文末「常见调整」改 plan 或 MCP 参数，**不要回退成旧版**（旧版：有描边、2px 阴影、主持人青蓝）。

## 1. 轨道结构（自上而下 / 视觉层序）

| 轨 | 名称 | 类型 | 内容 |
|---|---|---|---|
| V1 | 主画面 | video | 口播 A-roll 片段（68 clips 量级） |
| V2 | 画面特效 | video | 时间线像素特效（如结尾金色纸屑） |
| V3 | 贴纸包装 | video | 5 个 MG：封面标题 1 + 内容贴纸 4 |
| A1 | 口播 | audio | 口播链接音轨，`audioDucking.role="anchor"`，全部片段 `-8dB` |
| A2 | 背景音乐 | audio | `role="follower"`, `duckDepthDb:-7.5`，BGM `-10dB` |
| A3 | 音效 | audio | `audioDucking:null`，7 个 library sound，轻量电平 |

## 2. 字幕

- 开启：`edit_captions action:"enable"`；模板：`action:"template"`, `json: "{\"catalogTemplateId\":\"62d84fbe-7cdd-4997-8dfa-d8ab98f14808\",\"languageCode\":\"zh-Hans\"}"`（Yellow Outline 模板原生 Xinqingnian Ti / weight 800 / fontSize 0.075 / letterSpacing -0.02 / lineHeight 1.02）。
- **字体（2026-12-19 固化）**：栈样式统一覆盖为 **思源黑体 `Noto Sans SC`、`fontWeight:"400"`（常规，不加粗）、`fontSize:0.064`（小两号）**；`finish` 已内置为默认值（`DEFAULT_CAPTION_FONT/WEIGHT/FONT_SIZE`），plan 的 `caption.style` 可显式覆盖。不要再退回 Xinqingnian Ti（该字体只有粗面，设 400 也不会变细）。
- 位置：`action:"update_track"`, `layout: {left:81, top:1320, width:918, height:73}`，居中单行贴底，避开抖音底部 UI 与右侧按钮。
- 栈样式（最终）：
  ```json
  {
    "color": "#ffe20a",
    "strokeWidth": 0,
    "strokeOpacity": 0,
    "strokeColor": "#000000",
    "textShadow": "0px 4px 4px #000000",
    "fontFamily": "Noto Sans SC",
    "fontWeight": "400",
    "fontSize": 0.064
  }
  ```
  即**无描边 + 4px 黑色阴影**；主讲人黄字 `#ffe20a`。重点词可另用 `edit_captions action:"set_card_span_style"`（`spans:[{text, style:{color, fontSizeScale}}]`）做换色 + 放大高亮，例如白底 `#ffffff` + 薄荷绿 `#8ffbe6` 重点词 `fontSizeScale:1.28`（IMG_2285 验收样式）。
- 主持人/提问者分色：`edit_captions action:"batch"`，每张命中卡：
  ```json
  {"action":"set_card_style","cardId":"<card id>","style":{"color":"#ffffff"}}
  ```
  `plan.hostCues` 填命中卡片文字的子串（如 `["车头","续航","拆下来"]`），脚本自动匹配。当前最终版为**白色 `#ffffff`**（v2 曾用青蓝 `#3fe0ff`，已废弃）。
- 精修：
  - 合并碎卡：`{"action":"merge_cards","cardIds":["id1","id2","id3"]}`（2–4 张/句，语义完整短句，单行最佳）。
  - 改 ASR 错字：`{"action":"set_card_text","cardId":"id","text":"正确字幕"}`（不动音频）。本片经验：蚕友→残友、双铁砂/双碟砂→双碟刹、一吹→一推。
  - 文本/时间/结构修改带 `revision`；样式类（`update_track`、`set_card_style`）不带。
- 核对：`read_captions` 分页（limit 100 + `nextOffset` + `revision`），确认 total 卡数、`effectiveStyle` 里 `strokeWidth:0`、`textShadow:"0px 4px 4px #000000"`，主持人卡 ownStyle color 为 `#ffffff`。
- **字幕门禁（强制）**：`python koubo_cut.py caption-gate --project <id>` 逐条列出并自动检查所有字幕；逐条通读审校完后 `--approve --note "..."` 签核，记录落 `D:\@kaifa\ChatCut\.agent\caption-gates\<projectId>.json` 和 `_review.md`。`render` 导出前强制执行门禁，未签核/STALE/命中禁用错字一律拒绝导出。已固化错字：**能不做就不做 → 能不坐就不坐**（坐轮椅的「坐」）；词表在 `assets/caption-gate-rules.json`，用户以后点名的新错字要追加进去。签核后若改字幕文字/样式/分色/布局，门禁指纹失配即 STALE，必须重新审校签核（导出可能刷新 revision，不以 revision 判过期）。

## 3. 配乐 BGM

- 默认曲：`library:music:warm-vigil`（Warm Vigil，温暖励志钢琴，短曲可循环；`browse_library category:"music" query:"warm inspirational piano"` 可换曲）。
- 添加：`edit_item adds:[{"type":"audio","trackId":"<背景音乐 id>","assetId":"library:music:warm-vigil","startFrame":0}]`。
- 裁剪/电平/淡入淡出（添加后从 `preview_timeline views:["timeline"] tracks:[bgm轨]` 取 10 位 item id）：
  ```json
  {"projectId":"<id>","updates":[{"id":"<bgm item>","durationFrames":<总帧数>,"decibelAdjustment":-10,"fadeInDurationFrames":30,"fadeOutDurationFrames":45}]}
  ```
- 自动闪避：A2 轨 `audioDucking:{"role":"follower","duckDepthDb":-7.5}`；A1 口播 `{"role":"anchor"}`。人声出现时 BGM 自动压低约 7.5dB，无需手切音量曲线。
- 混音目标：BGM `-10dB`，比人声低约 18dB；口播统一 `-8dB`（`edit_item updates` 批量给 A1 每个 audio item 设 `decibelAdjustment:-8`）。

## 4. 音效（A3「音效」轨，轻量版最终电平）

添加音效用 `edit_item adds`：`{"type":"audio","trackId":"<音效轨 id>","fromFrame":<帧>,"assetId":"library:sound:<slug>","decibelAdjustment":<dB>}`；轨道 `audioDucking:null`（不参与闪避）。

| 触发点（本片） | 帧 | 资产 | 最终电平 |
|---|---|---|---|
| 开场封面钩子 | 6 | `library:sound:airy-short-whoosh` | **-8 dB** |
| 第一句钩子/标题落位 | 126 | `library:sound:ui-spring-pop` | **-10 dB** |
| “60 公里”贴纸弹出 | 2025 | `library:sound:sparkle-reveal-chime` | **-9 dB** |
| “双碟刹”印章砸下 | 2288 | `library:sound:rubber-stamp-thud` | **-6 dB** |
| “手掌一推”提示条弹出 | 3295 | `library:sound:snappy-ui-pop-in` | **-5 dB** |
| 结尾转折/祝福起 | 3600 | `library:sound:positive-confirm-chime` | **-9 dB** |
| 结尾祝福卡+纸屑 | 3732 | `library:sound:sparkle-bling-chime` | **-7 dB** |

> 这组电平已是「初版全部再降 3dB」后的**轻音效**版本；用户口径“音效稍微轻一点”。再调轻：`edit_item updates` 把每个 id 的 `decibelAdjustment` 再减 2–3dB。搜索新音效：`browse_library category:"sound" query:"..."`。

## 5. 封面标题 + 内容贴纸（Motion Graphics HTML 模板）

全部通过 `push_asset`（`type:"motion-graphic"`, `width/height`=模板画布, `duration`=微秒, `properties` 声明 text/font 属性）→ `edit_item adds`（`type:"motion-graphic"`, `startFrame/durationFrames`, `left/top/width/height`, `trackId`=贴纸包装）放入 V3。
模板在 `assets/mg/`，可改 props 文字与 `left/top` 位置；**所有画面文字中文**。

| template | 文件 / 原生画布 | props | 本片用法（v4 定稿） |
|---|---|---|---|
| `cover_title` | `cover_title.html` / 1080×1920 | `kicker`(角标), `line1`(黄字第一行≤5字), `line2`(白字第二行≤4字，末尾 `！` 自动变红), `titleFont` | 全画布 0–120f：kicker“运动轮椅 · 出行分享”，line1“残友最需要”，line2“出门！”；紧凑左上，动画 3.9s 退场 |
| `sticker_burst` | `sticker_burst.html` / 520×520 | `big`(大数字), `unit`(单位), `ribbon`(红飘带) | 2014–2114f，left 470 / top 300，520×520；`60 / 公里 / 一档续航` |
| `sticker_stamp` | `sticker_stamp.html` / 560×360 | `word`(红印章大字), `pill`(红底小标签) | 2284–2370f，left 56 / top 252，560×360；`双碟刹 / 安全加码` |
| `sticker_banner` | `sticker_banner.html` / 600×160 | `tab`(上红签), `t1`(黑前句), `t2`(红强调) | 3288–3384f，left 16 / top 232，560×149；`手指没力气也能用 / 手掌一推 / 就拆下` |
| `sticker_ending` | `sticker_ending.html` / 620×300 | `line1`(第一行), `pre`+`hl`(黄底高亮词)+`post`(第二行) | 3718–3884f，left 44 / top 270，540×261；`愿每一位残友 / 都能[顺利]出门` |

- **位置规则**：封面紧凑左上，不遮脸（`measure` 的 face 框与贴纸框无重叠）；内容贴纸尽量放左上/右上/人物肩侧，避开 y≥1320 字幕带、底部 200px 与右下抖音按钮区。无把握时先把 `left/top` 保守放左上（如 `left:56, top:252`），预览后用 `measure` 微调。
- **时长**：贴纸 86–100f（约 3–3.3s），结尾卡停到片尾（`durationFrames = totalFrames - startFrame`），封面 120f 后硬切进口播。
- MG 动画自带入场弹跳；贴纸音效帧建议比贴纸 `startFrame` 略晚 2–5f 落在弹出峰值（如贴纸 2014f → 音效 2025f）。
- 若导出提示 Motion Graphics 需要 Pro：本机账号当前免费档实测已可 `push_asset` + 导出（积分足够）；若账号权益变化，优先升级/用界面确认，不要私自把封面改烧进源视频。

## 6. 特效（pixel-effect）

| 场景 | 资产 | 添加参数 | 备注 |
|---|---|---|---|
| 提问/疑惑句（“它的续航能有多长啊？”等） | `builtin:effect-question-marks` | `{"type":"pixel-effect","assetId":"builtin:effect-question-marks","targetItemId":"<片段10位id>"}` | 源片段挂载，只作用于该 clip；plan 可用 `targetFrame` 自动找覆盖该帧的主画面片段 |
| 结尾祝福/高光收尾 | `curated:fx-gilded-confetti-drift` | `{"type":"pixel-effect","trackId":"<画面特效 id>","assetId":"curated:fx-gilded-confetti-drift","startFrame":3720,"durationFrames":164,"propertyOverrides":{"flakeCount":0.7}}` | `flakeCount:0.7` 降低纸屑密度，避免大光斑糊脸；时间线层特效 |

- 同一效果不要重复添加；源片段挂载特效显示在 V1 track 视图的 `effect <id> builtin:... on=item:<片段id>` 行，V2 track 只显示时间线层特效。
- 可选轻量特效（用户要更多层次时才加，默认只上这两处）：`curated:fx-*` / `builtin:effect-*`，先 `browse_library` 或查看 catalog 名称再添；不确定不要堆砌。

## 7. 常见调整对照（按用户反馈）

| 用户说 | 改哪里（plan / MCP） |
|---|---|
| 字幕描边太粗/不要描边 | `caption.style.strokeWidth=0, strokeOpacity=0`（`finish` 默认已无描边） |
| 阴影 2px / 4px / 大一点 | `caption.shadow` → `"0px 2px 2px #000000"` / `"0px 4px 4px #000000"`（**当前默认 4px**） |
| 主持人字幕改白色/双人不同色 | `hostCues` 命中卡 + `hostColor:"#ffffff"`；主讲色 `baseColor`。CLI `finish --no-export` 快速重套样式 |
| 音效轻一点 / 太响 | 各 SFX `gainDb` 再减 2–3dB（v4 已在初版基础上 -3dB），或 MCP `edit_item updates` 对 A3 各 id 设新的 `decibelAdjustment` |
| BGM 太吵/听不见 | `bgm.decibelAdjustment`（默认 -10）；`duckDepthDb`（默认 -7.5，更负=压得更低） |
| 加/换封面标题 | 改 `cover.kicker/line1/line2`；清 `贴纸包装` 轨后重跑 `finish --no-export`（或建新版导 `_v2.mp4`） |
| 加/换贴纸、特效 | 在 `stickers`/`effects` 增改条目，清对应轨后重跑 `finish --no-export` 并 viewer 预览 |
| 改字幕文案/合并短句 | `edit_captions action:"batch"`（`merge_cards` / `set_card_text`，带 revision）→ 重新 `read_captions` 核对 → `finish --no-export` 确认样式仍在（改结构可能重排卡）→ `caption-gate --approve` 重新签核 |
| 字幕错字/同音字（如 做→坐） | `edit_captions action:"batch"` 的 `set_card_text` 改文字 → `read_captions` 确认样式保留 → `caption-gate --project <id> --approve` 重新签核；把新发现的错字补进 `assets/caption-gate-rules.json` 的 `forbiddenPhrases` |
| 字幕位置遮挡 | `caption.layout.top` 上移（默认 1320），保持 left 81 / width 918 / height 73 |

## 8. 微调用 MCP 样例

```powershell
# 调 A3 音效电平（id 从 preview_timeline timeline 视图取 10 位）
'{"projectId":"<id>","updates":[{"id":"<sfx id>","decibelAdjustment":-6}]}' | Set-Content -Encoding utf8 "$env:TEMP\u.json"
& $node $mcp call edit_item --file "$env:TEMP\u.json" 2>$null

# 查当前字幕 effectiveStyle / ownStyle
'{"projectId":"<id>","limit":100}' | Set-Content -Encoding utf8 "$env:TEMP\r.json"
& $node $mcp call read_captions --file "$env:TEMP\r.json" 2>$null | Select-Object -First 1

# 清空某包装轨后重做
python $py clear --project <id> --track 贴纸包装 --yes
```

## 9. v6 固化口径（2026-12-19，IMG_2285 验收；30–33 已按此复用）

| 项 | v6 做法 |
|---|---|
| 样式总基调 | 全套包装**明快、不厚重**：不要黑底/厚描边大贴纸、不要重颜色；字幕白字不加粗、比模板小两号（0.064）、无描边 + 4px 黑影 |
| 字幕重点词 | `edit_captions action:"set_card_span_style"`：`style:{color:"#8ffbe6", fontSizeScale:1.28}`；每卡选 1 个重点词（≤4 字，避免折行），按口播词义选（主体词/数字/结论词） |
| 封面 | `assets/mg/v6/v4_cover_title.html`（白角标 pill + 亮黄 line1 + 白 line2 红“！”+ 薄荷绿下划线，紧凑左上）。**单独放「封面标题」轨**（`edit_track action:create type:video name:封面标题` 后 `edit_item updates [{id, trackId}]` 把封面 MG 挪过去）。原因：封面占 [0,120)f，若留在「贴纸包装」轨，任何 startFrame<120 的早段贴纸都会 `Cannot place Item ... conflicts` 整批失败 |
| 纯图形贴纸 | 透明底 MG 小贴纸（emoji/画圈/波浪/箭头，无文字横幅），画布 140–480px；资源在 `assets/mg/v6/`（s_*.html 新贴纸、v3_*.html 复用，s_ring_wide 480×360 / s_ring_mid 420×300 / s_ring_wheel 230×250 为手绘红圈变体）。按口播词挑选并放到主播说到的助行器部位（万向轮→前轮、坐垫/车架→对应部位、储物袋）或右侧/左侧空白区；避开人脸框与字幕带 y1320–1408，右边缘 ≤960 给抖音右侧按钮留位；每枚 40–57f（红圈 28f）。直接用 `ops.py stickers <pid> <spec.json>`（push_asset motion-graphic → edit_item adds 到「贴纸包装」）；同轨条目时间不得重叠（`[start,start+dur)` 半开区间，边界相接可以） |
| 贴纸节奏 | 贴纸 startFrame 对准口播说到该词的帧；音效 fromFrame 与贴纸 start 差 0–6f 最自然；相邻音效 fromFrame 间距 ≥70f（bling 时长 67f），否则 batch 冲突整批失败 |
| BGM | `warm-vigil` 仍 -10 dB follower ducking -7.5 dB，但 **`edit_item updates [{id:bgmId, sourceIn: 32500000}]`** 从副歌起（跳过开头低音量前奏）；`ops.py bgmsrc <pid> 32500000` |
| 美颜 | `edit_item updates [{id:videoItemId, beauty:{enabled:true, values:{磨皮:35,美白:20,匀肤:25,祛黑眼圈:20,祛法令纹:12,亮眼:15}}}]`；**工程须先在 Desktop 开窗**（`target_project {projectId, openWindow:true}`），否则报 invalid processing frame query；多段 V1 项目每个 videoItem 都要设 |
| 特效 | 结尾 `curated:fx-gilded-confetti-drift` `flakeCount:0.7`，`startFrame = 总帧数 − 67`；不加 builtin:effect-question-marks |
| 画面文字 | 全部中文；纯图形贴纸不含任何文字 |
| 复用脚本 | `scripts/v6/ops.py`（info/cover/beauty/bgmsrc/stickers/updates/covertrack）、`caps.py`（list/plan/batch/spans）、`gen_mg_30_33.py`（贴纸 HTML 生成器，可按词换 emoji 改作新贴纸） |