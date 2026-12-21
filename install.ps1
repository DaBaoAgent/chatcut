# install.ps1 — 把 koubo-jianji 技能装到本机 Agent 的技能目录，并跑 doctor 体检
# 用法：
#   powershell -ExecutionPolicy Bypass -File .\install.ps1            # 自动探测所有已存在的技能目录
#   powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkillsDir "D:\xxx\.user_skills"
param(
    [string]$SkillsDir = ""
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src  = Join-Path $here "koubo-jianji"
if (-not (Test-Path -LiteralPath $src)) { throw "找不到 koubo-jianji 目录: $src" }

function Get-DefaultSkillDirs {
    $la = $env:LOCALAPPDATA
    $cands = @(
        (Join-Path $la "DoubaoWork\User Data\Default\.doubaowork\agent_mode\workspace\.user_skills"),
        (Join-Path $la "Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills"),
        (Join-Path $HOME ".agents\skills")
    )
    return @($cands | Where-Object { Test-Path -LiteralPath $_ })
}

$targets = @()
if ($SkillsDir) {
    $targets += $SkillsDir
} else {
    $targets += Get-DefaultSkillDirs
}

if ($targets.Count -eq 0) {
    Write-Host "没有探测到任何 Agent 技能目录。" -ForegroundColor Yellow
    Write-Host "请手动指定：install.ps1 -SkillsDir `"<你的技能目录，例如 ...\agent_mode\workspace\.user_skills>`""
    exit 1
}

foreach ($t in $targets) {
    if (-not (Test-Path -LiteralPath $t)) { New-Item -ItemType Directory -Path $t -Force | Out-Null }
    $dst = Join-Path $t "koubo-jianji"
    if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
    Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    # 写入本机配置：工程根目录默认指向 <克隆目录>\workspace；环境变量 CHATCUT_OUT_ROOT 可覆盖
    $cfgPath = Join-Path $dst "config.json"
    $cfgJson = @{ out_root = (Join-Path $here "workspace") } | ConvertTo-Json -Compress
    [IO.File]::WriteAllText($cfgPath, $cfgJson, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "[install] 已安装 koubo-jianji -> $dst" -ForegroundColor Green
}

$installed = Join-Path $targets[0] "koubo-jianji"
Write-Host ""
Write-Host "提示："
Write-Host "  1) 工程根目录（ROOT）已在 config.json 里指向 $(Join-Path $here 'workspace')（环境变量 CHATCUT_OUT_ROOT 可覆盖；D:\@kaifa\ChatCut 存在时优先用它）。"
Write-Host "  2) 请把 ChatCut 设置里的「新工程目录」指到同一个文件夹，再运行 doctor 确认（第一行打印 ROOT）。"
Write-Host ""

$py = Get-Command python -ErrorAction SilentlyContinue
if ($py) {
    Write-Host "[doctor] python $installed\scripts\koubo_cut.py doctor"
    & $py.Source (Join-Path $installed "scripts\koubo_cut.py") doctor
} else {
    Write-Host "未找到 python，请装 Python 3.9+ 后手动运行： python `"$installed\scripts\koubo_cut.py`" doctor"
}