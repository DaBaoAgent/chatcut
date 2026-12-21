# 口播剪辑完整流程（ChatCut Desktop 本地桥）

本文件是 `koubo-jianji` 的执行手册。所有 ChatCut 操作都通过本机 ChatCut Desktop 的本地桥完成，
不直接调云端 HTTP；ChatCut Desktop 必须正在运行且已登录。

## 0. 路径与工具

| 项 | 位置 |
|---|---|
| 工程输出根目录 | `D:\@kaifa\ChatCut`（`CHATCUT_OUT_ROOT` 可覆盖） |
| 一键脚本 | `<skill>\scripts\koubo_cut.py`（只依赖 Python 标准库） |
| 本地桥副本 | `<skill>\scripts\chatcut_mcp.mjs` |
| ChatCut 自带 node | `%LOCALAPPDATA%\Programs\ChatCut\resources\flux-runtime\node.exe` |
| ffmpeg / ffprobe | `D:\@kaifa\tools\ffmpeg\bin\`（只用于成片校验/抽帧） |
| 工程状态文件 | `D:\@kaifa\ChatCut\.agent\koubo-states\<projectId>.json` |
| 工程工作区 | `D:\@kaifa\ChatCut\<projectId>\project.chatcutproject\.agent-workspace\` |

跑脚本（PowerShell）：

```powershell
$py = "<技能目录>\scripts\koubo_cut.py"   # 例：D:\@kaifa\ChatCut\koubo-jianji\scripts\koubo_cut.py
python $py doctor
```

`doctor` 必须 PASS（至少 ChatCut 桥连通）。若节点路径不同，设 `CHATCUT_NODE` 环境变量。

直接调 MCP 桥（脚本没覆盖的查询/微调时用）：

```powershell
$node = "$env:LOCALAPPDATA\Programs\ChatCut\resources\flux-runtime\node.exe"
$mcp  = "<技能目录>\scripts\chatcut_mcp.mjs"
& $node $mcp tools                       # 列出全部工具
& $node $mcp describe <tool>             # 查参数（返回长，建议 Select-Object -First N）
'{"projectId":"..."}' | & $node $mcp call edit_track - 2>$null
```

- 输出常带 `<memory>...</memory>`、`<assets>...</assets>` 尾块，**只取前面 JSON**；Python 脚本已自动截断。
- 参数 JSON 一律 UTF-8，中文不转义也能用。
- PowerShell 里别用 `$Host` 当变量（只读保留变量），用 `$body` / `$payload`。

## 1. 一条口播从 0 到交付的标准顺序

### 1.1 `prep`：建工程 + 导入 + 转写

```powershell
python $py prep "Z:\素材\口播\IMG_5851.MOV" --name "口播_IMG_5851_抖音爆款"
```

脚本做 4 件事并写入 state：
1. `create_project`（1080×1920，30fps，名称为 `--name`，空则 `<文件名>_口播剪辑`）；
2. `push_asset` 导入本地视频（自动触发云端转写，`push_asset` 超时给足 600s）；
3. `track_progress`：`target:"transcription", action:"wait", assetIds:[assetId]` 轮询直到 `terminal:true` 且 `transcriptAvailable:true`；
4. `read_script` → 生成 `.agent-workspace/timeline.md` 与 `.agent-workspace/library/<文件名>.md`。

记下输出的 `projectId`、`timelinePath`、`libraryFiles`。若已有素材重跑，加 `--project <id>` 可跳过建工程。

### 1.2 选稿剪 A-roll（爆款结构）

读 `library\<源文件名>.md`：每行 `[sN] 文本`，`[pause X.XXs]` 是只读停顿说明（进 timeline 时删掉）。

**选 `[sN]` 行重排**，顺序按抖音口播爆款逻辑：
1. **0–3 秒钩子**：从素材里挑最反常识/最有情绪的一句（不是原片开场客套），例：`其实我们残友最需要出门。`；
2. **痛点/共鸣**：在家胡思乱想、不出门的状态；
3. **方案/干货**：产品/方法逐点讲清，保留具体数字与画面感（60 公里、双碟刹、手掌一推）；
4. **行动/信任**：拆装方便、细节证明；
5. **情绪收尾/祝福**：一句暖话收束，留互动感。
6. 去掉：喊拍、闲聊、口癖（嗯/啊/呃/那个）、重复句、说错重来的一半；保留完整语义，不跨句硬拼。

**先改 `timeline.md`，再 apply。** 格式严格如下（保留文件顶部 `<!-- script-* -->` 注释和 `<!-- script:body -->` 标记，不手改它们）：

```markdown
<!-- ...（保留 read_script 生成的全部 script 头注释）... -->
<!-- script:body -->

## V1

### IMG_5851.MOV

[s5] 其实我们残友最需要出门。
[s7] 哎，因为整天在家里面，就待在家里面的话，第一个是会胡思乱想。
[s12] ……
```

- `### <文件名>` 要与 library 文件首行 `# <文件名>` 一致；每个 `[sN]` 只能出现一次（要复用就先别删原行/或遵循脚本报错）。
- 不会写或要求“先全量粗剪再改”时：保持 timeline.md 空，运行 `apply` 会自动把逐字稿全部 `[sN]` 行按原顺序填入 V1（脚本按 `<!-- script:body -->` 重建），再 `clean_script` 删口癖压停顿。
- `apply_script` 报 stale / “source library transcript changed”：重新 `read_script`（或重跑 `prep --project`），再重新编辑/自动填充。脚本 `apply` 已内置一次自动重试，但会覆盖你的手选稿为全量稿——**手动选稿遇到 stale 时，先重跑 prep 拿到新 library，再重排 timeline.md**。

提交并清理：

```powershell
python $py apply --project <projectId>
```

脚本内部顺序：`apply_script`（原子提交时间线，自动生成 V1 主画面 + 链接的口播 A1）→ `clean_script`（机械删口癖 + 停顿压到 250ms）→ `smooth_audio`（口播轨切点交叉淡变，幂等）→ 把主画面轨命名「主画面」、口播轨命名「口播」并设 `audioDucking.role="anchor"`。

### 1.3 字幕精修（可选但推荐）

`apply` 后已有字幕卡。快速看卡片文本与时间：

```powershell
'{"projectId":"<id>","limit":100}' | Set-Content -Encoding utf8 "$env:TEMP\rc.json"
& $node $mcp call read_captions --file "$env:TEMP\rc.json" | Select-Object -First 1
```

- 分页：若 `page.nextOffset` 不为空，用 `{"projectId","limit":100,"offset":<nextOffset>,"revision":"<rev>"}` 取下一页。
- **ASR 错字修正**（只改字幕不动音轨）：`edit_captions action:"batch"`，单条 `edit` 为 `{"action":"set_card_text","cardId":"<id>","text":"残友最需要出门"}`（可同时带 `start`/`end` 改时长）。例：蚕友→残友、双铁砂/双碟砂→双碟刹、一吹→一推。`set_card_text` 保留 transcript 原稿与音频绑定。
- **合并碎字幕**：`{"action":"merge_cards","cardIds":["<id1>","<id2>",...]}` 合并 2–4 张为一句完整意群（每句 ≤ 约 14–16 字，单行不折行最好），一次 batch 可放几十条 edit。
- 改文字/时间/结构要带 `revision`（从最近一次 read_captions 取）；`set_card_style`/`set_track_style`/`update_track` 改样式不需要 revision。**改完任何结构编辑后重新 read_captions 取新 revision。**
- 样式统一由 `finish` 套（见 `packaging.md`）；精修合并放在 `finish` 之前做，避免 style 改动导致 Cards 重排后 ID 失效。

### 1.4 写 plan JSON → `finish` 一键包装

复制 `assets/examples/plan.template.json` 为本次视频的 plan（例：`D:\@kaifa\ChatCut\.agent\plan_IMG_5851.json`），按逐字稿填：
- 封面：`cover.kicker`、`cover.line1`（≤5 字）、`cover.line2`（≤4 字，可含 `！` 自动变红）；
- 主持人/提问者分色：`hostCues` 填每句提问卡里会出现的短语（如 `["车头","续航","拆下来"]`），命中的卡变 `hostColor`（白），其余 `baseColor`（黄）；没有第二人就留空数组；
- 贴纸：每个贴纸的 `template`/`startFrame`/`props`；触发帧对照逐字稿节点（如说“60 公里”时弹出数字爆炸贴纸）；
- 音效：`sfx` 的 `assetId`/`fromFrame`/`gainDb`（轻音效，见 `packaging.md` 默认电平）；
- 特效：`effects` 列表（源片段挂载用 `targetFrame`，或直接 `targetItemId` 10 位；时间线特效带 `startFrame/durationFrames`，可带 `propertyOverrides`）。

```powershell
python $py finish --project <projectId> --plan "<plan.json>" --no-export
```

`finish` 顺序：轨道命名/anchor → 字幕 enable + template + layout + style + 主持人分色 → 口播统一 `speechGainDb`(-8) → BGM 添加/follower ducking/裁剪淡入淡出 → 音效轨添加/刷新电平 → 封面+贴纸（push MG HTML→放入「贴纸包装」）→ 特效（「画面特效」轨 + 源片段挂载）→ **字幕门禁 → 自动导出**（加 `--no-export` 只包装不导出；不加时也会在提交 export 前强制检查门禁）。新片先 `--no-export`，做完下面 1.5 的字幕门禁再 `render`。

- 重做某一层包装：先前次残留跳过新增会打印 warn；按需清轨后再 `finish`：
  ```powershell
  python $py clear --project <id> --track 贴纸包装 --yes
  python $py clear --project <id> --track 画面特效 --yes   # 只清 V2 时间线特效；源片段挂载的特效需用 edit_item deletes 删其 10 位 id
  ```
  清「背景音乐」「音效」同理。**不要 clear 主画面/口播**。
- 调音效电平/贴纸位置等单项微调也可直接 MCP `edit_item updates`（见 `packaging.md`）。

### 1.5 质检 + 字幕审校门禁（导出前必须）

```powershell
'{"projectId":"<id>","views":["viewer"],"viewerFrames":[20,300,1600,2550,3700],"measure":{"platform":"douyin"}}' | Set-Content -Encoding utf8 "$env:TEMP\pv.json"
& $node $mcp call preview_timeline --file "$env:TEMP\pv.json" 2>$null

# 逐条列出全部字幕 + 自动检查（错字词表/单行长度/无描边+4px黑影/主持白主讲黄/layout）
python $py caption-gate --project <id>
```

- `views:["viewer"]` 输出联系表图片路径（临时文件），用 `Read` 看字幕/贴纸/封面是否被挡、是否折行、主持人白字是否生效。
- `views:["measure"]` 查安全区/人脸/字幕带重叠；贴纸放左上或人物肩侧，避开脸、主字幕带（字幕在 y=1320–1393）、底部 UI 热区。
- `views:["sound"]` 分段看 LUFS/peak；成片目标口播清晰、BGM 低约 18dB、音效轻不抢人声。目标整体约 -16 ± 2 LUFS、true peak 不超 -1 dBFS。
- **字幕门禁是强制的**：`caption-gate` 自动拦截 `assets/caption-gate-rules.json` 里的禁用错字（含「能不做就不做 → 能不坐就不坐」「做轮椅 → 坐轮椅」「蚕友 → 残友」「双碟砂 → 双碟刹」等）、>12 汉字（会折行）、空卡/换行、描边未归零、阴影不是 4px 黑、主讲/主持分色错、hostCues 未命中、layout 不符。
- 自动检查 PASS 后，**仍必须逐条通读所有字幕**（同音字 做/坐、的/得/地、在/再；漏字；断句/语病；轮椅/翘轮/双碟刹/残友等专有名词）。发现错字用 MCP `edit_captions action:"batch"` 的 `set_card_text` 改（带 revision），再 `read_captions` 确认样式还在（若被重置则重跑 `finish --no-export`），然后重新 `caption-gate`。
- 审校完成并签核：
  ```powershell
  python $py caption-gate --project <id> --approve --note "逐条审校：改了什么，其余无错字"
  ```
  签核记录写 `D:\@kaifa\ChatCut\.agent\caption-gates\<projectId>.json`，审校表写同目录 `<projectId>_review.md`。门禁用语义指纹（字幕文字+主持人标记+ownStyle 颜色+effectiveStyle+layout+字幕轨/时间线 id）比对，签核后只要任何一项有改动即判 STALE，必须重新审校签核；导出可能刷新 revision，所以不以 revision 判过期。
- 无需反复导出试错：先预览确认 + 门禁签核，再只导出一次。

### 1.6 导出 + 校验 + 内联交付

`finish` 默认已导出到**源视频同目录**（`<源素材目录>\<源文件名>_口播爆款.mp4`）；单独导出直接跑（不传 `--out` 即用默认路径）。`render` 在调用 `export` 前会强制执行 `caption-gate` 门禁，未签核/STALE/FAIL 会直接报错且不消耗 export：

```powershell
python $py render --project <id>
# 换版本名 / 自定义路径时：
python $py render --project <id> --out "Z:\素材\口播\...\源素材目录\<成片名>_v2.mp4"
```

- **export 只调用一次**。输出路径已存在会报错（避免 ChatCut 自动改名为 `-v2` 打乱预期）；要新版请用新 `--out` 文件名（`_v2`/`_v3`）。
- 后台渲染约 1–3 分钟；脚本轮询 `track_progress target:"export" action:"wait" exportTaskIds:[taskId]`。超时不要再 export，用同一 `taskId` 查状态。
- 导出完成后自动清理输出目录里的 `.chatcut-export-*` 空临时目录，**素材文件夹只留原素材和最终成片**（不生成 `_check`、旧版或中间稿）；Z 盘 SMB 直接删目录可能返回成功却残留，脚本的 `clean_export_temp_dirs` 会用 WMI 外部 `cmd rd /s /q` 兜底。
- `render/verify` 输出 ffprobe 规格（H.264 High / yuv420p / 1080×1920 / 30fps + AAC 48k）、ebur128 响度、抽帧联系表 jpg 路径（`D:\@kaifa\ChatCut\.agent\koubo-checks\<成片名>_sheet.jpg`，不写进源素材目录）。用 `Read` 看联系表确认：封面/字幕/贴纸/特效/结尾卡**已烘进最终 MP4**（不要只看时间线预览）。
- 上传并交付：在会话里调 `FileBatchUpload` 上传最终 MP4 得到可访问 URL，然后**只用 `<RichMediaCard>{"refs":["<URL>"]}</RichMediaCard>` 内联交付**（用户要求视频必须会话里可播放；不要用 present_files，不要复用旧 URL）。
- 导出完成后按工具提示可用一句话问用户是否要发布（不自动上传发布）。

## 2. `run`：真正一键（全自动粗剪模板）

```powershell
python $py run "Z:\...\源视频.MOV" --name "工程名" --plan "<plan.json>"
```

# 逐条列举字幕；不带 --approve 只检查不签核（有阻断项退出码 2）
python $py caption-gate --project <id>
# 逐条审校完后签核（render 前必须；不改字也可以先看再签）
python $py caption-gate --project <id> --approve --note "逐条审校记录"
```

= `prep` → `apply`（timeline 为空时自动把全部 `[sN]` 排入 V1 + clean + smooth）→ `finish --no-export`（全套字幕/音乐/音效/封面贴纸/特效）。**不自动导出**：必须人工/助手逐条审校全部字幕并 `caption-gate --approve`，再 `render` 导出。不传 `--out` 时成片默认落在源视频同目录 `<源文件名>_口播爆款.mp4`；需要改名/换目录才传 `--out`。
适合“按标准包装直接出片”；若要真正的爆款重排（换钩子/删句），先 `prep`，手编 `timeline.md`，再 `apply` + `finish --no-export`。

## 3. 其它子命令

| 命令 | 作用 |
|---|---|
| `inspect --project <id>` | 打印时长/各轨条目数/字幕 preset、颜色、描边、阴影、门禁签核状态 |
| `caption-gate --project <id> [--approve]` | 字幕逐条审校门禁：列全卡 + 自动检查；`--approve` 签核，之后才能 `render` |
| `verify --file <mp4>` | 只校验成片规格、响度并生成联系表 |
| `clear --project <id> --track <轨名> --yes` | 清空包装轨（贴纸包装/画面特效/背景音乐/音效） |

## 4. 硬坑清单

1. **不要重复 export**：同一时间线再次 export 会多渲染一份并可能命名成 `-v2.mp4`；只查原 `taskId`。
2. **导出校验以最终 MP4 为准**：字幕/贴纸/特效的最终效果可能和 viewer 预览有细微差异，联系表里逐帧核对。
3. **国内平台画面文字一律中文**：封面、贴纸、字幕、标题都不得出现英文标注（aside from 必要数字/单位）。
4. **字幕不要描边**：用户口径已固化为 `strokeWidth:0, strokeOpacity:0` + `textShadow:"0px 4px 4px #000000"`；贴纸/封面自身描边风格不受影响。
5. **文字长度**：cover line1 ≤5 个汉字、line2 ≤4 个汉字（超长模板会自动缩字号但会显小）；贴纸 word ≤4 字、ribbon ≤5 字、banner 的 t1/t2 合计 ≤8 字。
6. **MG 文本属性必须声明**：`push_asset` 的 `properties` 要含模板用到的每个 key（text/font 类型），否则实际渲染可能是默认文案（脚本已按模板自动声明）。
7. **`clean_script` 后再 `smooth_audio`**：新产生的切点由 clean_script 自动平滑一次，全量 smooth_audio 幂等补齐；口播统一 -8dB 放在 smooth 之后不会破坏渐变。
8. **`edit_item` 删除/更新用 10 位安全 id**：来自 `preview_timeline views:["timeline"]` 的 id 即 10 位；完整 UUID 亦可。给 `edit_item` 传 `startFrame` 是无效的（放素材用 `fromFrame`/adds 的 `startFrame`）。
9. **口播视频无音轨/转写失败**：prep 会触发 `trigger_transcript` 重试；仍失败时在 ChatCut Desktop 里确认网络/登录后重跑 `prep --project <id>`。
10. **修改已打开工程**：脚本所有调用带 `projectId`，无需 GUI 切工程；若 Desktop 弹出对话框或退出登录，先人工恢复再跑 `doctor`。
11. **耗时**：转写 15–90 秒、导出 1–3 分钟；`cc` 单次调用设 `CHATCUT_MCP_TIMEOUT_MS`，脚本已按操作类型设超时，不要给 export 设短超时。
12. **状态恢复**：忘 projectId 时看 `D:\@kaifa\ChatCut\.agent\koubo-states\*.json`（含 sourceVideo/时间线路径/历史 outputs），或调 MCP `list_projects`。
13. **最终成片默认位置**：跟源素材同目录（`<源素材目录>\<源文件名>_口播爆款.mp4`），工程包留在 `D:\@kaifa\ChatCut`；`state` 缺失时脚本会自动从工程 `assets/video/*.json` 的 `path` 反查源视频路径。
14. **字幕门禁不可绕过**：`render`/`finish` 导出前强制 `enforce_caption_gate`；没有签核记录、签核后改动（STALE）、自动检查 FAIL 都会在 `export` 调用前被拒，不会浪费导出次数。用户纠正过的同音错字要写进 `assets/caption-gate-rules.json`（已含「能不做就不做 → 能不坐就不坐」），但词表只是兜底，仍要逐条通读全部字幕。
15. **默认成片抽帧不覆盖开头**：`verify` 的默认联系表从约 10s 开始抽帧，封面（0–4s）和改过的台词要自行用 ffmpeg 抽 0.7s/2.0s/3.8s 等关键帧核对。
16. **素材文件夹只留原素材和成片**：导出后 `render_project` 自动调用 `clean_export_temp_dirs` 清 `.chatcut-export-*` 空目录；在 Z 盘（SMB 网络盘）普通删除/`cmd rd` 可能返回成功但目录残留，必须用 WMI `Win32_Process.Create` 外部 `cmd /c rd /s /q`（脚本 `_delete_dir_via_wmi` 已实现），删完用 `dir /a` 复核只剩源文件与成片。