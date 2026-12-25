# chatcut —— ChatCut 本地操控桥 + 剪口播技能（koubo-jianji）

把 **ChatCut Desktop**（视频剪辑桌面端）接入 AI Agent 的本地工具包：一个零依赖的 MCP 命令行桥，加上一套已经验收过的抖音竖屏口播成片管线——**剪口播**。

克隆本仓库到任意一台 Windows 电脑，装上 `koubo-jianji` 技能，就能用一句话让 Agent 把一条口播视频剪成 1080×1920 的抖音爆款成片。

## 仓库内容

| 路径 | 说明 |
|---|---|
| `koubo-jianji/` | 剪口播技能（`SKILL.md` + 参考文档 + 模板素材 + 一键脚本），可整目录拷进任何支持 `SKILL.md` 的 Agent |
| `koubo-jianji/scripts/koubo_cut.py` | 一键管线：建工程 → 转写选稿 → 剪口播 → 字幕/分色/重点词 → BGM 副歌起 + 闪避 → 轻音效 → 明快封面 + 纯图形贴纸 + 结尾特效 → 美颜 → 字幕审校门禁 → 导出校验（只用 Python 标准库） |
| `koubo-jianji/scripts/chatcut_mcp.mjs` | ChatCut Desktop 本地 MCP 桥（Node，JSON-RPC over stdio），也可单独当命令行用 |
| `koubo-jianji/scripts/v6/` | v6 口径留档：30–33 的贴纸生成器、字幕重点词高亮、贴纸/封面/美颜/BGM 快捷操作（`ops.py` / `caps.py` / `gen_mg_30_33.py` / `README.md`） |
| `koubo-jianji/assets/mg/` | 可 `push_asset` 的 MG HTML：v6 明快封面 + 27 个纯图形贴纸（`v6/`）+ 5 个旧文字模板（兜底） |
| `koubo-jianji/assets/examples/` | `plan.template.json`（v6 默认值示例）、`plan.wheelchair.json`（验收样例）、`f2q-series/`（F2Q 实拍钩子 + 动态品牌结束卡参考实现） |
| `koubo-jianji/references/` | `workflow.md` 全流程命令与硬坑、`packaging.md` 字幕/BGM/音效/贴纸/特效参数对照（§9 为 v6 口径）、`f2q-series-style.md` F2Q/佳康顺系列固化规范 |
| `install.ps1` | 一键把 `koubo-jianji` 安装到本机 Agent 的技能目录并跑 `doctor` |

## 前置条件（新电脑）

1. **Windows 10/11**。
2. **ChatCut Desktop 已安装、已登录、正在运行**（中文版/国际版均可；登录后 `%APPDATA%\ChatCut\chatcut-mcp.cmd` 会自动生成）。
   - 本地桥走 `%APPDATA%\ChatCut\chatcut-mcp.cmd`，由 `ChatCut.exe` 以 Node 模式运行；脚本默认找 `%LOCALAPPDATA%\Programs\ChatCut\resources\flux-runtime\node.exe`，装在别处就用 `CHATCUT_NODE` 指定。
3. **Python 3.9+**（`python` 在 PATH 中即可，无第三方依赖）。
4. **ffmpeg / ffprobe**（可选）：只用于成片规格/响度校验与抽帧联系表，不影响导出。查找顺序：`CHATCUT_FFMPEG_DIR` → `D:\@kaifa\tools\ffmpeg\bin` → `C:\ffmpeg\bin` → PATH。
5. 一个能读 `SKILL.md` 的 Agent（豆包工作/办公等）。ChatCut 自带的 `chatcut-*` 工作流技能（口播包装、UGC 带货、视频复刻等）由 ChatCut Desktop 自己提供，不在本仓库内。

## 快速开始

```powershell
# 1) 克隆（任意目录；下面以 D:\@kaifa\ChatCut 为例）
git clone https://github.com/DaBaoAgent/chatcut.git D:\@kaifa\ChatCut

# 2) 安装技能到本机 Agent 的技能目录（自动探测豆包工作/办公的 .user_skills 与 ~\.agents\skills）
powershell -ExecutionPolicy Bypass -File D:\@kaifa\ChatCut\install.ps1

# 3) 体检：必须 PASS（会打印实际生效的 ROOT / NODE / BRIDGE / FFMPEG 路径）
python D:\@kaifa\ChatCut\koubo-jianji\scripts\koubo_cut.py doctor
```

**工程根目录（ROOT）**：取值顺序为 `CHATCUT_OUT_ROOT` → `D:\@kaifa\ChatCut`（存在即用）→ 技能目录 `config.json` 的 `out_root`（`install.ps1` 会自动写成 `<克隆目录>\workspace`）→ `<技能目录上级>\workspace`。
请把 **ChatCut 设置里的「新工程目录 / newProjectFolder」指到同一个文件夹**，这样工程目录、状态文件、签核记录、联系表都落在 `ROOT` 与 `ROOT\.agent\` 下；`doctor` 第一行会打印实际生效的 ROOT。

然后在对话里直接说：

> 剪口播：`D:\素材\IMG_0001.MOV`

Agent 会按 `koubo-jianji/SKILL.md` 的标准五步走：`prep` 建工程转写 → 按爆款结构选稿重排 → `apply` 上时间线 → 写 `plan.json` 后 `finish` → 逐条审校字幕并 `caption-gate --approve` 签核 → `render` 导出并校验，成片默认落在**源素材同目录**（`<源文件名>_口播爆款.mp4`）。

## 环境变量

| 变量 | 作用 | 默认 |
|---|---|---|
| `CHATCUT_OUT_ROOT` | ChatCut 工程根目录（= 新工程目录） | `D:\@kaifa\ChatCut`（存在时）→ 技能 `config.json` 的 `out_root`（`install.ps1` 写入 `<克隆目录>\workspace`）→ `<技能目录上级>\workspace` |
| `CHATCUT_NODE` | ChatCut 自带的 node.exe | `%LOCALAPPDATA%\Programs\ChatCut\resources\flux-runtime\node.exe` → `C:\Program Files\ChatCut\resources\flux-runtime\node.exe` |
| `CHATCUT_FFMPEG_DIR` | ffmpeg/ffprobe 所在目录 | `D:\@kaifa\tools\ffmpeg\bin` → `C:\ffmpeg\bin` → PATH |
| `CHATCUT_MCP_CMD` | MCP 启动器路径 | `%APPDATA%\ChatCut\chatcut-mcp.cmd` |
| `CHATCUT_MCP_TIMEOUT_MS` | 单次 MCP 调用超时 | `180000`（导出类会单独调大） |

## ChatCut 本地桥（单独用法）

ChatCut Desktop 自带本地 MCP 服务（stdio），官方安装脚本只自动注册了少数客户端；`chatcut_mcp.mjs` 用零依赖 Node 直接和它讲 JSON-RPC：

```powershell
$node = "$env:LOCALAPPDATA\Programs\ChatCut\resources\flux-runtime\node.exe"
$mcp  = "D:\@kaifa\ChatCut\koubo-jianji\scripts\chatcut_mcp.mjs"

& $node $mcp tools                 # 列出全部工具（可加过滤词，如 tools project）
& $node $mcp describe create_project   # 看某工具的说明与参数 schema
& $node $mcp call get_active_project '{}'
& $node $mcp call list_projects '{}'
& $node $mcp call create_project --file args.json     # 复杂参数写文件
echo '{"..."}' | & $node $mcp call <工具名> -         # 或走 stdin
```

- 输出为 MCP `content[].text`；图片/音频内容会存到 `%TEMP%\chatcut-mcp-media\`。
- 多数工具要传 `projectId`；先 `get_active_project` / `list_projects` / `create_project` 拿。
- 生成类操作（图片/视频/配音/音乐）与导出会消耗账号积分或额度，先 `estimate_generation` / `read_billing`。
- 报错先确认 ChatCut Desktop 在运行；`chatcut-mcp.cmd` 由 Desktop 启动时生成，重装/重开会刷新管道名与令牌。

## 剪口播 v6 口径（代码默认值，`finish` 自动应用）

- **字幕**：思源黑体 `Noto Sans SC`、字重 `400`（不加粗）、字号 `0.064`（小两号）、白字无描边、`0px 4px 4px #000000` 阴影；重点词薄荷绿 `#8ffbe6` ×1.28（每卡 ≤4 字，`scripts/v6/caps.py`）。
- **封面**：明快浅色 `assets/mg/v6/v4_cover_title.html`，0–120f，单独放「封面标题」轨。
- **贴纸**：纯图形小贴纸（`assets/mg/v6/s_*.html`、`v3_*.html`），按口播词贴到对应部位，避开脸与字幕带（y1320–1408），右缘 ≤960；同轨时间不得重叠。
- **BGM**：`library:music:warm-vigil`，-10dB，fade 30/45，duck -7.5，**从副歌起（sourceIn 32.5s）**。
- **美颜**：主画面自动写 磨皮35/美白20/匀肤25/祛黑眼圈20/祛法令纹12/亮眼15（`plan.beauty:false` 可关）。
- **音效**：口播 -8dB；音效 whoosh -8 / pop -10 / reveal -9 / stamp -6 / snappy -5 / confirm -9 / bling -7，`fromFrame` 间距 <70f 会预警。
- **结尾**：`curated:fx-gilded-confetti-drift`，`flakeCount 0.7`，`startFrame = 总帧 − 67`。
- **门禁**：字幕必须逐条审校并 `caption-gate --approve` 签核后才允许 `render`。

细则见 `koubo-jianji/references/packaging.md` §9、`koubo-jianji/scripts/v6/README.md`。

## 目录结构

```
chatcut/
├── README.md
├── install.ps1
└── koubo-jianji/
    ├── SKILL.md
    ├── assets/
    │   ├── caption-gate-rules.json
    │   ├── examples/            plan.template.json · plan.wheelchair.json
    │   └── mg/                  cover_title.html · sticker_*.html · v6/（27 个纯图形贴纸 + 明快封面）
    ├── references/              workflow.md · packaging.md
    └── scripts/
        ├── koubo_cut.py         doctor/prep/apply/finish/caption-gate/render/run/verify/inspect/clear
        ├── chatcut_mcp.mjs
        └── v6/                  ops.py · caps.py · gen_mg_30_33.py · README.md
```

运行时会在 `ROOT\` 下生成 UUID 命名的 ChatCut 工程目录，在 `ROOT\.agent\` 下生成 `koubo-states\`、`caption-gates\`、`koubo-checks\`（联系表）与 `plan_*.json`；UUID 工程目录、`workspace\`、`ROOT\.agent\` 均已在 `.gitignore` 中忽略，不会污染仓库。

## 说明

- 本仓库只含工具、模板与脚本，不含任何账号凭据、素材视频或成片；ChatCut 账号与积分额度需自备。
- 脚本面向 Windows + ChatCut Desktop 桌面版；`ffmpeg` 缺失时 `doctor` 仍 PASS（只影响校验）。