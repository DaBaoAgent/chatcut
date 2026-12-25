---
name: koubo-jianji
description: ChatCut 抖音口播爆款剪辑一键管线（口播剪辑 / 剪口播 / 口播包装 / 口播成片）。当用户说“口播剪辑”“剪口播”“把这段口播剪成抖音爆款”“给口播加字幕/BGM/封面标题/贴纸/特效/音效”“主持人和嘉宾字幕分色”“一键出口播成片”，或给出单条口播视频路径要求出竖屏成片时使用。通过本机 ChatCut Desktop 本地桥完成建工程、转写选稿、爆破点重排、无描边字幕+分色、BGM 闪避、轻音效、MG 封面/贴纸/特效、**字幕逐条审校门禁（caption-gate，未签核不得导出）**与导出校验，并内联交付成片。
---

# koubo-jianji：ChatCut 抖音口播爆款剪辑管线

把一条本地口播视频，按已验收的 v4 标准做成抖音竖屏爆款成片：**1080×1920 / 30fps / H.264 + AAC**，包含爆款重排 A-roll、无描边字幕（4px 黑阴影、主持人与主讲分色）、BGM 自动闪避、轻量音效、封面标题、中文贴纸、像素特效与成片校验。

## 环境前提

| 项 | 路径 / 要求 |
|---|---|
| ChatCut Desktop 中文版 | 已安装并**正在运行、已登录**；工程根目录（ROOT）：`CHATCUT_OUT_ROOT` → `D:\@kaifa\ChatCut`（存在即用）→ 技能目录 `config.json` 的 `out_root`（`install.ps1` 安装时自动写成 `<克隆目录>\workspace`）→ `<技能目录上级>\workspace`。请把 ChatCut 设置里的新工程目录指到同一处，`doctor` 第一行会打印实际 ROOT |
| 成片默认位置 | **原素材同目录**：`<源素材目录>\<源文件名>_口播爆款.mp4`（`--out` 可覆盖）；工程仍在 `D:\@kaifa\ChatCut` |
| 一键脚本 | `scripts/koubo_cut.py`（只用 Python 标准库，Windows PowerShell 调用） |
| 本地桥 | `scripts/chatcut_mcp.mjs`（走 `%APPDATA%\ChatCut\chatcut-mcp.cmd`） |
| ChatCut node | `%LOCALAPPDATA%\Programs\ChatCut\resources\flux-runtime\node.exe` |
| 校验 ffmpeg | 依次找 `CHATCUT_FFMPEG_DIR` → `D:\@kaifa\tools\ffmpeg\bin\ffmpeg.exe` → `C:\ffmpeg\bin` → PATH 里的 ffmpeg（缺失只影响校验，不影响导出） |
| 状态文件 | `D:\@kaifa\ChatCut\.agent\koubo-states\<projectId>.json`；抽帧联系表 `D:\@kaifa\ChatCut\.agent\koubo-checks\<成片名>_sheet.jpg` |
| 字幕门禁 | `caption-gate` 命令 + `assets/caption-gate-rules.json`（错字词表/单行上限）；签核记录 `D:\@kaifa\ChatCut\.agent\caption-gates\<projectId>.json` 与审校表 `...\<projectId>_review.md` |
| 模板/参数 | `assets/mg/*.html`（5 个 MG 模板）、`assets/examples/plan.template.json`、`assets/examples/plan.wheelchair.json`（v4 验收样例） |

脚本入口（后文 `$py` 均指它）：

```powershell
# $py = <技能目录>\scripts\koubo_cut.py（例：克隆仓库后的 <克隆目录>\koubo-jianji\scripts\koubo_cut.py，
#       或已安装到 .user_skills\koubo-jianji\scripts\koubo_cut.py）
$py = "D:\@kaifa\ChatCut\koubo-jianji\scripts\koubo_cut.py"
python $py doctor
```

`doctor` 必须 PASS（会打印实际生效的 ROOT / NODE / BRIDGE / FFMPEG 路径）。若桥不通，先确认 ChatCut Desktop 已打开登录，再重试；若 node 路径不同，设环境变量 `CHATCUT_NODE`。
后文命令里的 `D:\@kaifa\ChatCut` 均指 ROOT（即 `doctor` 打印的 ROOT；`CHATCUT_OUT_ROOT` 可改）。

## 何时走哪条路

1. **用户给了单条口播视频，要“口播剪辑/剪成抖音爆款/出一版口播”** → 走下面「标准五步」。默认先 `prep` 拿逐字稿，由你按爆款结构手选 `[sN]` 重排 `timeline.md`（这是爆款的核心，不要省）。只有用户明确说“先全量粗剪/自动跑”才用 `run` 全自动粗剪。
2. **用户只要改已剪好的成片**（字幕颜色/阴影、音效轻一点、换封面、加贴纸等）→ 直接读 `references/packaging.md` 的「常见调整对照」，改 plan 或 MCP `edit_item`/`edit_captions`，`finish --no-export` 预览后再导新版本号。
3. **用户只要包装不重剪**（新工程已经 apply 过）→ 从「第 4 步 写 plan + finish」开始。

## 标准五步（爆款成片）

### 第 1 步 建工程 + 导入 + 转写

```powershell
python $py prep "Z:\...\源视频.MOV" --name "工程名"
```

输出 `projectId`、`timelinePath`、`libraryFiles`。内部：`create_project`（1080×1920@30fps）→ `push_asset` → `track_progress` 等 `transcription`（自动，最长约 1 分钟）→ `read_script`。
记住 `projectId`（后续 `--project <id>`）。

### 第 2 步 选稿重排（爆款逻辑）

用 `Read` 打开 `libraryFiles` 里的 `<源文件名>.md`（每行 `[sN] 文本`），按下面骨架选行重排：

- **0–3 秒钩子**：挑最反常识/最有情绪的一句当第一条（例：“其实我们残友最需要出门。”），不要用原片客套开场；
- **痛点共鸣** → **方案/干货**（保留数字和画面感，如 60 公里、双碟刹、手掌一推）→ **信任细节**（拆装方便）→ **情绪祝福收尾**；
- 删掉：喊拍、闲聊、口癖（呃/啊/嗯/那个）、说错重来的半句、重复句；不硬拼跨句碎片。
- 顺带记录 ASR 错字（如 蚕友→残友、双铁砂/双碟砂→双碟刹、一吹→一推），第 3 步改字幕。

把选好的 `[sN]` 行写进 `timeline.md`：**保留文件顶部 `<!-- script-* -->` 注释与 `<!-- script:body -->`**，正文写成：

```markdown
<!-- script:body -->

## V1

### <源文件名>

[s5] 其实我们残友最需要出门。
[s7] 哎，因为整天在家里面，就待在家里面的话，第一个是会胡思乱想。
```

- `### <文件名>` 与 library 文件首行 `# 文件名` 完全一致；一行一个 `[sN]`；`[pause ...]` 说明不要抄进来。
- 想偷懒不选稿：保持 `timeline.md` 的 body 为空，第 3 步 `apply` 会自动把全部 `[sN]` 填入 V1 做全量粗剪（非爆款重排）。
- `apply_script` 报 stale/“source library transcript changed”＝逐字稿已更新：重跑 `prep --project <id>` 刷新 library，再重排 timeline.md（脚本的自动重试会改成全量稿，手选稿时别指望它）。

### 第 3 步 提交 + 清理 + 预览精修

```powershell
python $py apply --project <projectId>
```

内部：`apply_script` → `clean_script`（删口癖、停顿压到 250ms）→ `smooth_audio`（口播切点交叉淡变）→ 主画面轨命名「主画面」、口播轨命名「口播」并设 `audioDucking.role="anchor"`。输出总帧数。

**字幕精修（推荐，在 finish 之前做）**：用 `read_captions` 取分页卡片（`limit:100`，有 `nextOffset` 就带 `revision` 翻页）：
- ASR 错字：`edit_captions action:"batch"`，`{"action":"set_card_text","cardId":"<id>","text":"正确字幕"}`（只改字幕不动音轨）；
- 碎卡合并：`{"action":"merge_cards","cardIds":["<id1>","<id2>"]}`（2–4 张一意群，单行 ≤16 字最佳）；
- 改文字/时间/结构必须带 `revision`（最近一次 read 返回的）；改完重新 `read_captions` 取新 revision。

详细字段与例子见 [workflow.md](references/workflow.md) §1.3。

### 第 4 步 写 plan JSON → 一键包装

复制 `assets/examples/plan.template.json` 到 `D:\@kaifa\ChatCut\.agent\plan_<名>.json`（本片样例见 `assets/examples/plan.wheelchair.json`，已填 v4 定稿参数），按本片逐字稿填：

- `cover`：`kicker`（角标）、`line1`（黄字 ≤5 字）、`line2`（白字 ≤4 字，末尾 `！` 自动变红），`titleFont: "Xinqingnian Ti"`，0–120f 全画布；
- `hostCues`：每句主持人/提问者卡片里会出现的短语（如 `["车头","续航","拆下来"]`），命中卡片自动变 `hostColor`（白 `#ffffff`），主讲人保持 `baseColor`（黄 `#ffe20a`）；无第二人留 `[]`；
- `bgm`：默认 `library:music:warm-vigil`，`-10dB`，fade 30/45f，follower ducking `-7.5dB`；
- `sfx`：7 个轻量音效（默认电平已降过 3dB，见 [packaging.md](references/packaging.md) §4）：开场 whoosh、钩子 pop、贴纸/印章/提示条/结尾 chime；
- `stickers`：4 个内容贴纸，`template` 取 `sticker_burst` / `sticker_stamp` / `sticker_banner` / `sticker_ending`，`startFrame` 对准口播说到该信息的帧，`left/top` 放左上或肩侧，避开人脸与字幕带；
- `effects`：源片段挂载 `builtin:effect-question-marks`（配 `targetFrame` 或 `targetItemId`）+ 结尾 `curated:fx-gilded-confetti-drift`（`startFrame/durationFrames` + `propertyOverrides:{"flakeCount":0.7}`）；
- `caption`：默认模板 id `62d84fbe-7cdd-4997-8dfa-d8ab98f14808`、zh-Hans、layout `{left:81,top:1320,width:918,height:73}`、`shadow:"0px 4px 4px #000000"`（无描边 + 4px 黑影，不要描边）。

```powershell
python $py finish --project <projectId> --plan "D:\@kaifa\ChatCut\.agent\plan_<名>.json" --no-export
```

`finish` 会按顺序套：字幕 enable/模板/位置/栈样式（无描边+阴影）→ 主持人分色 → 口播统一 -8dB → BGM/ducking/裁剪淡入淡出 → 音效轨 → 封面+贴纸（`push_asset` HTML MG →「贴纸包装」轨）→ 特效（「画面特效」轨 + 源片段）→ **字幕门禁 → 自动导出并校验**。
新片建议先加 `--no-export` 包装，再进第 5 步逐条审校字幕并 `caption-gate --approve` 签核，最后 `render` 导出。`finish` 不带 `--no-export` 时也会在导出前强制过门禁。
重做某层包装先 `python $py clear --project <id> --track <贴纸包装|画面特效|背景音乐|音效> --yes`。

### 第 5 步 质检 + 字幕门禁 + 导出交付

1. **抽帧质检**（finish --no-export 后）：

```powershell
'{"projectId":"<id>","views":["viewer"],"viewerFrames":[20,300,1600,2550,3700],"measure":{"platform":"douyin"}}' | Set-Content -Encoding utf8 "$env:TEMP\pv.json"
& $node $mcp call preview_timeline --file "$env:TEMP\pv.json" 2>$null
```

用 `Read` 看输出的联系表：封面/贴纸不出安全区、不挡脸、不压字幕带（字幕 y=1320–1393）；主持人卡白字、主讲黄字；单行不折行。`views:["measure"]` 可核对贴纸框与人脸/字幕带重叠；`views:["sound"]` 看分段 LUFS/峰值（目标约 -16 LUFS、true peak ≤ -1 dBFS）。

2. **字幕逐条审校门禁（强制，不通过不得导出）**：

```powershell
python $py caption-gate --project <id>
```

会逐条列出全部字幕卡并自动检查：禁用错字词表（如 **能不做就不做 → 能不坐就不坐**、做轮椅 → 坐轮椅、蚕友 → 残友、双碟砂 → 双碟刹 等，词表在 `assets/caption-gate-rules.json`）、单行 ≤12 汉字、空卡/换行/连续空格、无描边+4px 黑色阴影、主讲黄/主持人白、`hostCues` 命中、字幕布局。
**必须像人一样逐条读完全部字幕**，核对同音字、漏字、断句/语病；发现错字用 MCP `edit_captions action:"batch"` 的 `set_card_text` 修正（带 revision；若样式被重置则重新 `finish --no-export`）。全部改完后再签核：

```powershell
python $py caption-gate --project <id> --approve --note "逐条审校：改了什么、其余无错字等"
```

签核后若再改任何字幕文字/样式/分色/布局，语义指纹失配，门禁立即判为 STALE，必须重新逐条审校并 `--approve`（导出本身可能刷新 revision，所以门禁按文字+样式+分色+布局指纹比对，不按 revision）。`render` 会在调用 `export` 前强制执行同一门禁：未签核/过期/自动检查 FAIL 都会直接拒绝且**不会消耗 export**。

3. **导出**：`finish` 已自动导出到**源视频同目录**（`<源素材目录>\<源文件名>_口播爆款.mp4`）；单独导新版本用

```powershell
python $py render --project <id> --out "Z:\5  口播素材\...\源素材目录\<成片名>_v2.mp4"
```

不传 `--out` 就自动落到源视频同目录 `<源文件名>_口播爆款.mp4`（历史工程缺 state 时从工程 VideoAsset path 自动反查源素材路径）。

**export 对同一时间线只调一次**；输出文件已存在时换新文件名（`_v2.mp4`），否则 ChatCut 会自动加 `-v2` 后缀。等待约 1–3 分钟，脚本自动轮询 `track_progress target:"export" action:"wait" exportTaskIds:[taskId]`，超时也不要重复 export。
导出完成后脚本自动清理源素材目录下 `.chatcut-export-*` 空临时目录（素材文件夹只保留原素材与成片；Z 盘 SMB 直接删目录可能返回成功却残留，脚本用 WMI 外部 `cmd rd` 兜底）。所有联系表、审校表、旧版本中间稿都不得留在素材文件夹，统一放 `D:\@kaifa\ChatCut\.agent\`。

4. **校验成片**：`render`/`finish` 自动输出 ffprobe 规格、ebur128 响度与抽帧联系表（`D:\@kaifa\ChatCut\.agent\koubo-checks\<成片名>_sheet.jpg`，不污染源素材目录）。用 `Read` 看联系表，确认字幕/贴纸/特效/封面都已**烘进最终 MP4**；特别注意默认联系表可能从 10s 后才开始抽帧，**封面（0–4s）与改过的字幕要另抽关键帧确认**。

5. **内联交付**：在会话里调用 `FileBatchUpload` 上传最终 MP4 得到 URL，只用
   `<RichMediaCard>{"refs":["<URL>"]}</RichMediaCard>` 内联交付（用户长期要求视频必须在会话里直接可播放；不要 present_files，不复用旧 URL）。导出完成后可按工具提示一句话问是否要发布，不自动发布。

## 真·一键（先全量粗剪再按默认包装）

```powershell
python $py run "Z:\...\源视频.MOV" --name "工程名" --plan "D:\@kaifa\ChatCut\.agent\plan_<名>.json"
```

不传 `--out` 时成片自动落到源视频同目录 `<源文件名>_口播爆款.mp4`；需要自定义路径才加 `--out`。

= `prep` + `apply`（自动全量 `[sN]` 入 V1 + clean + smooth）+ `finish --no-export`。**不含导出**：`run` 完成后必须逐条审校字幕并 `caption-gate --approve`，再 `render` 导出。适合快速出基准版；要爆款钩子重排请走标准五步的第 2 步。

## 固化默认口径（v4，不得回退）

| 项 | 默认值 |
|---|---|
| 画幅/帧率 | 1080×1920，30fps，H.264 High yuv420p，AAC 48k 立体声 |
| 字幕模板 | `62d84fbe-7cdd-4997-8dfa-d8ab98f14808`（Yellow Outline → 叠加本管线样式），`zh-Hans` |
| 字幕栈样式 | **字体固定 思源黑体 `Noto Sans SC`、字重 `400`（常规，严禁加粗）**；字号 `fontSize: 0.064`（较模板原生 0.075 小两号；旧 Xinqingnian Ti / 800 已废止，2026-12-19 固化，见 `DEFAULT_CAPTION_FONT/WEIGHT/FONT_SIZE`）；主讲黄 `#ffe20a`；主持人白 `#ffffff`；**无描边** `strokeWidth:0, strokeOpacity:0`；**4px 黑色阴影** `textShadow:"0px 4px 4px #000000"` |
| 字幕位置 | `{left:81, top:1320, width:918, height:73}` 居中单行 |
| 口播 | 轨名「口播」anchor，全部 clip `-8 dB`，切点 smooth_audio |
| BGM | `library:music:warm-vigil`，「背景音乐」轨 follower `duckDepthDb:-7.5`，`-10 dB`，fadeIn 30f / fadeOut 45f，覆盖全片；**sourceIn 32.5s（从副歌起，不要开头的低音量前奏）** — v6 固化 |
| 音效 | 「音效」轨 `audioDucking:null`；7 条默认电平（已 -3dB）：whoosh -8 / pop -10 / reveal chime -9 / stamp -6 / snappy -5 / confirm -9 / bling -7 dB；相邻 fromFrame 间距 ≥70f |
| 贴纸/封面 | v6 固化：**明快封面** `assets/mg/v6/v4_cover_title.html` 单独放「封面标题」轨（0–120f，避免和早段贴纸在贴纸包装轨冲突）+ **纯图形小贴纸**（`assets/mg/v6/s_*.html`、`v3_*.html`，无文字，按口播词放助行器相应部位/空白区，避开脸与 y1320–1408 字幕带，右缘 ≤960）；旧 5 个文字 MG 模板仅作兜底 |
| 字幕重点词 | 白字 + 薄荷绿 `#8ffbe6` 重点词 `fontSizeScale:1.28`（`set_card_span_style`，每卡 ≤4 字） |
| 美颜 | `beauty:{enabled:true, values:{磨皮:35,美白:20,匀肤:25,祛黑眼圈:20,祛法令纹:12,亮眼:15}}`（工程需先在 Desktop 开窗） |
| 特效 | 结尾 `curated:fx-gilded-confetti-drift` `flakeCount:0.7`，`startFrame = 总帧数 − 67`；v6 不加提问问号 builtin 特效 |
| v6 细则 | 见 [references/packaging.md](references/packaging.md) §9（明快基调 / 封面轨 / 贴纸资源与节奏 / BGM 副歌 / 美颜 / 复用脚本 `scripts/v6/`） |
| 字幕门禁 | `caption-gate --project <id>` 自动检查 + 逐条人工/助手审校后 `--approve` 签核；未签核/签核后改动（STALE）/命中禁用错字，`render` 直接拒绝导出且不消耗 export |
| 交付 | `FileBatchUpload` → `<RichMediaCard>` 内联；**成片落原素材同目录**（`<源素材目录>\<源文件名>_口播爆款.mp4`，`--out` 可覆盖）；工程落 `D:\@kaifa\ChatCut`；联系表落 `D:\@kaifa\ChatCut\.agent\koubo-checks` |
| F2Q / 佳康顺系列（2026-12-25 固化） | 见 `references/f2q-series-style.md`：**不强制每条开头都用全屏黑底波点标题卡**，重点卡可按内容放开头 / 结尾 / 关键节点；参考做法是开头实拍直出 + 顶部轻量钩子 MG，黑底波点卡移到结尾做**动态品牌结束卡**（波点/光晕/逐项入场运动到最后一帧，**禁止定格收尾**）；圈注必须套准目标部件并逐帧放大复核；中英字幕查表前做标点归一；交付前独立审核 PASS。 |
| 素材文件夹 | **只保留原素材和最终成片**：不生成 `_check`、中间稿或旧版本；导出后自动清理 ChatCut 的 `.chatcut-export-*` 空临时目录 |

## 硬坑（必须遵守）

1. **画面文字一律中文**（封面/贴纸/字幕/标题）；不写英文标签。
2. **不要描边**，阴影当前 4px 黑；旧版青蓝主持人色 `#3fe0ff` 已废弃，用白。
3. **export 只调一次**；不要为了预览反复导出；导新版用新 `--out` 文件名。
4. **最终效果以导出的 MP4 联系表为准**；不能只看 viewer 预览就交付。
5. **字幕结构编辑（merge/set_card_text）带 revision 并重新 read_captions**；样式类不带 revision。
6. **MG 的 `properties` 必须声明模板用到的每个 text/font key**（脚本已自动声明），否则渲染可能退回默认文字。
7. **贴纸/封面文案长度**：line1 ≤5 汉字、line2 ≤4 汉字；印章 word ≤4 字、ribbon ≤5 字、banner 两段合计 ≤8 字。
8. **PowerShell** 里不要用 `$Host` 作变量；参数 JSON 用 UTF-8 写文件或管道；MCP 输出尾部的 `<memory>/<assets>` 不要当 JSON 解析。
9. **MG 免费档**：本机账号已实测 MG 可 `push_asset` 并导出；若换账号后提示需 Pro，先在界面确认权益，不要擅自改动工程结构。
10. **工具细节**：`fromFrame` 用于 BGM 起点/音效锚点；`startFrame` 只用于 adds 的 MG/时间线特效；`edit_item` 的 updates/deletes 用 10 位安全 id（preview timeline 输出）或完整 UUID。改 MG 文案后 `push_asset` 会生成新 asset 再添加，旧 asset 留素材库不影响成片。
11. 用户口径“音效稍微轻一点”已固化为上表电平；后续再说轻，用 MCP `edit_item updates` 对 A3 全部 id 再降 2–3dB，不要重加音效。
12. **成片默认跟源素材放一起**：`finish` / `render` / `run` 省略 `--out` 时自动写到源视频同目录；不要改回 `D:\@kaifa\ChatCut`，也不要在源素材目录生成 `_check` 中间目录（联系表已统一存 `D:\@kaifa\ChatCut\.agent\koubo-checks`）。
13. **字幕门禁不可绕过**：没有 `caption-gate --approve` 签核记录就不能 `render`；改过任何字幕文字/样式/分色/布局（语义指纹变化）都要重新审校签核。用户点名过的错字要补进 `assets/caption-gate-rules.json` 的 `forbiddenPhrases`，让后续视频自动拦截（已收录「能不做就不做 → 能不坐就不坐」及「做轮椅 → 坐轮椅」等）。
14. **字幕审校不是只靠词表**：必须逐条通读 39+ 条字幕，检查同音字（做/坐、的/得/地、在/再）、漏字、多字、断句/语病、专有名词（轮椅/翘轮/双碟刹/残友）；词表只是兜底。默认 `verify` 联系表不抽 0–4s 封面帧，复验封面和改过的字幕要另抽关键帧。
15. **素材文件夹只留原素材和成片**：不要把联系表、审核图、旧版 mp4、中间文件写进源素材目录。导出会自动调用 `clean_export_temp_dirs` 清掉 `.chatcut-export-*` 空目录；如果在 Z 盘上 `shutil`/`Remove-Item`/普通 `cmd rd` 报成功但目录仍在（SMB 假成功），必须用 WMI `Win32_Process.Create` 在外部起 `cmd.exe /c rd /s /q` 删除（脚本已内置 `_delete_dir_via_wmi`）。
16. **v6 已是 `koubo_cut.py` 的代码默认值（2026-12-19 固化），`finish` 会自动做**：BGM `sourceIn=32500000` 副歌起（plan 里 `bgm.sourceIn:null` 可关，显式值可覆盖）；封面默认 `assets/mg/v6/v4_cover_title.html` 并单独放「封面标题」轨（重做封面 `clear --track 封面标题`，不再和贴纸抢「贴纸包装」轨）；贴纸仍进「贴纸包装」轨且同轨时间不得重叠（重做 `clear --track 贴纸包装`）；主画面视频片段自动写美颜（磨皮35/美白20/匀肤25/祛黑眼圈20/祛法令纹12/亮眼15，`plan.beauty:false` 可关、`{"values":{...}}` 可覆盖；工程需先在 Desktop 开窗，失败只 warn 不阻断）；音效 `fromFrame` 间距 <70f 会 warn（bling 长 67f，同轨重叠会让整批 adds 失败）。纯图形贴纸（`assets/mg/v6/s_*.html`、`v3_*.html`）需按口播词另行 `push_asset` 排布，见 `scripts/v6/README.md`。

## 参考文件（按需先读）

- [references/f2q-series-style.md](references/f2q-series-style.md) — F2Q/佳康顺系列「剪映高级感口播风」固化规范：灵活标题卡位置、开头实拍钩子、动态品牌结束卡（禁止定格）、圈注校准、双语字幕标点归一与复审清单。
- [references/workflow.md](references/workflow.md) — 全流程命令、timeline.md 编辑规范、MCP 直连语法、精修字幕、导出轮询、故障排查
- [references/packaging.md](references/packaging.md) — 字幕/BGM/音效/5 个 MG 模板/特效的精确参数、默认电平与「常见调整对照」
- [assets/examples/plan.wheelchair.json](assets/examples/plan.wheelchair.json) — IMG_5851 抖音爆款 v4 验收版完整 plan，可直接仿写
- [assets/mg/](assets/mg/) — 5 个可直接 `push_asset` 的 MG HTML 模板

需要改 MG 动画/新增 MG、或改字幕底层字段时，先按本机内置技能 `chatcut-talking-head-guide`、`chatcut-create-motion-graphics` 的对应章节确认语法（`%USERPROFILE%\.agents\skills\`）。