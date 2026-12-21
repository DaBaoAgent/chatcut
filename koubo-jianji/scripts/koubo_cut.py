#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""koubo_cut.py — ChatCut 抖音口播爆款剪辑一键管线 (Windows / 本机 ChatCut Desktop)

子命令:
  doctor                              检查 ChatCut Desktop / 桥 / ffmpeg / 输出目录
  prep <video> --name <工程名>        新建 1080x1920@30 工程 -> 导入视频 -> 等转写 -> read_script
  apply --project <id>                把所选稿（或空时间线自动全量）提交为时间线 -> clean_script -> smooth_audio
  finish --project <id> --plan p.json 套字幕/分色/布局/BGM/音效/贴纸封面/特效；默认随后导出（--no-export 可关）
  caption-gate --project <id>         审查/列出全部字幕卡并检查错字/样式/分色；--approve 签核审校结果（导出前强制门禁）
  render --project <id> [--out x.mp4] 只导出 + 等完成 + ffprobe/响度/联系表校验（默认输出到源视频同目录）
  run <video> --name ... --plan ...   全自动：prep + apply(全量粗剪) + finish + render（默认输出到源视频同目录）
  verify --file x.mp4                 校验成片规格/响度/抽帧联系表
  inspect --project <id>              打印轨道/时长/字幕/贴纸概况
  clear --project <id> --track 贴纸包装 清空某条包装轨道（重做包装时用，需 --yes）

所有 ChatCut 调用经本机 ChatCut Desktop 的本地桥（scripts/chatcut_mcp.mjs），
不直接访问云端 API；不依赖第三方 Python 包。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SRC_DIR = Path(__file__).resolve().parent
SKILL_DIR = SRC_DIR.parent
BRIDGE = SRC_DIR / "chatcut_mcp.mjs"
ASSETS_MG = SKILL_DIR / "assets" / "mg"


def _resolve_root() -> Path:
    """ChatCut 工程根目录（= ChatCut 设置里的新工程目录 newProjectFolder）。
    优先级：环境变量 CHATCUT_OUT_ROOT → 本机习惯路径 D:\\@kaifa\\ChatCut（存在则用）
    → 技能目录 config.json 的 out_root（install.ps1 安装时会写成 <克隆目录>\\workspace）→ <技能目录上级>/workspace。"""
    env = os.environ.get("CHATCUT_OUT_ROOT")
    if env:
        return Path(env)
    legacy = Path(r"D:\@kaifa\ChatCut")
    if legacy.exists():
        return legacy
    cfg = SKILL_DIR / "config.json"
    if cfg.exists():
        try:
            p = json.loads(cfg.read_text(encoding="utf-8")).get("out_root")
            if p:
                return Path(p)
        except Exception:
            pass
    return SKILL_DIR.parent / "workspace"


def _resolve_ffmpeg_dir() -> Path:
    """ffmpeg 目录：环境变量 CHATCUT_FFMPEG_DIR → D:\\@kaifa\\tools\\ffmpeg\\bin → C:\\ffmpeg\\bin → PATH 里的 ffmpeg。"""
    env = os.environ.get("CHATCUT_FFMPEG_DIR")
    cands = ([Path(env)] if env else []) + [Path(r"D:\@kaifa\tools\ffmpeg\bin"), Path(r"C:\ffmpeg\bin")]
    for c in cands:
        if (c / "ffmpeg.exe").exists():
            return c
    which = shutil.which("ffmpeg")
    if which:
        return Path(which).resolve().parent
    return cands[0] if env else Path(r"D:\@kaifa\tools\ffmpeg\bin")


ROOT = _resolve_root()
STATE_DIR = ROOT / ".agent" / "koubo-states"
FFMPEG_DIR = _resolve_ffmpeg_dir()
FFMPEG = FFMPEG_DIR / "ffmpeg.exe"
FFPROBE = FFMPEG_DIR / "ffprobe.exe"
NODE_CANDIDATES = [
    Path(os.environ.get("CHATCUT_NODE", "")) if os.environ.get("CHATCUT_NODE") else None,
    Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    / "Programs" / "ChatCut" / "resources" / "flux-runtime" / "node.exe",
    Path(r"C:\Program Files\ChatCut\resources\flux-runtime\node.exe"),
]
NODE = next((p for p in NODE_CANDIDATES if p and p.exists()), NODE_CANDIDATES[1])

DEFAULT_CAPTION_TEMPLATE = "62d84fbe-7cdd-4997-8dfa-d8ab98f14808"
DEFAULT_BASE_COLOR = "#ffe20a"
DEFAULT_HOST_COLOR = "#ffffff"
DEFAULT_SHADOW = "0px 4px 4px #000000"
DEFAULT_LAYOUT = {"left": 81, "top": 1320, "width": 918, "height": 73}
# 2026-12-19 固化：字幕字体统一 思源黑体 Noto Sans SC 常规字重(400)、不加粗，字号较模板原生 0.075 小两号 → 0.064
DEFAULT_CAPTION_FONT = "Noto Sans SC"
DEFAULT_CAPTION_WEIGHT = "400"
DEFAULT_CAPTION_FONT_SIZE = 0.064
# 2026-12-19 v6 固化（29/30–33 五条成片口径）：
# - BGM 不要开头低音量铺垫，直接从副歌起（warm-vigil 副歌在 32.5s）；plan 里 bgm.sourceIn 显式给值可覆盖，给 null 则从头播
# - 明快封面默认走 assets/mg/v6/v4_cover_title.html，单独放「封面标题」轨（不再和贴纸挤「贴纸包装」轨）
# - 主画面片段默认写美颜；plan 里 beauty:false 可关闭，beauty:{values:{...}} 可局部覆盖
DEFAULT_BGM_SOURCE_IN_US = 32500000
DEFAULT_COVER_TRACK_NAME = "封面标题"
DEFAULT_STICKER_TRACK_NAME = "贴纸包装"
DEFAULT_BEAUTY_VALUES = {"磨皮": 35, "美白": 20, "匀肤": 25, "祛黑眼圈": 20, "祛法令纹": 12, "亮眼": 15}
CAPTION_GATE_DIR = ROOT / ".agent" / "caption-gates"
CAPTION_GATE_RULES = SKILL_DIR / "assets" / "caption-gate-rules.json"

# 模板原生画布尺寸 & push_asset properties 声明
TEMPLATES = {
    "cover_title": {
        # v6 固化：明快浅色封面（粉底+柠檬黄高亮）；老模板仍在 assets/mg/cover_title.html，可用 plan.cover.html 指定回退
        "file": "v6/v4_cover_title.html", "canvas": (1080, 1920),
        "props": [
            ("kicker", "text", "角标文字", "口播分享"),
            ("line1", "text", "标题第一行", "重点来了"),
            ("line2", "text", "标题第二行", "别错过！"),
            ("titleFont", "font", "标题字体", "Xinqingnian Ti"),
        ],
    },
    "sticker_burst": {
        "file": "sticker_burst.html", "canvas": (520, 520),
        "props": [("big", "text", "大数字", "60"), ("unit", "text", "单位", "公里"), ("ribbon", "text", "飘带文字", "一档续航")],
    },
    "sticker_stamp": {
        "file": "sticker_stamp.html", "canvas": (560, 360),
        "props": [("word", "text", "印章大字", "重点"), ("pill", "text", "小标签", "划重点")],
    },
    "sticker_banner": {
        "file": "sticker_banner.html", "canvas": (600, 160),
        "props": [("tab", "text", "上标签", "关键一步"), ("t1", "text", "前半句", "这样做"), ("t2", "text", "强调词", "就对了")],
    },
    "sticker_ending": {
        "file": "sticker_ending.html", "canvas": (620, 300),
        "props": [("line1", "text", "第一行", "愿每一位朋友"), ("pre", "text", "高亮前", "都能"), ("hl", "text", "高亮词", "顺利"), ("post", "text", "高亮后", "出行")],
    },
}

METACUT_RE = re.compile(r"\[(\d+),(\d+)\)\s+([a-z][a-z-]*)\s+([0-9a-f]{10})\b(.*)$")


class CCError(RuntimeError):
    pass


def info(msg: str) -> None:
    print(f"[koubo] {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"[koubo][warn] {msg}", flush=True)


# ----------------------------------------------------------------------------- bridge
def _clean_output(text: str) -> str:
    text = text.replace("\r\n", "\n")
    cut = len(text)
    for marker in ("\n<memory>", "\n<assets>"):
        idx = text.find(marker)
        if idx != -1:
            cut = min(cut, idx)
    return text[:cut].strip()


def _parse_json_text(text: str):
    cleaned = _clean_output(text)
    if not cleaned:
        return None
    try:
        return json.loads(cleaned)
    except Exception:
        pass
    lines = cleaned.splitlines()
    for idx, line in enumerate(lines):
        s = line.strip()
        if not s.startswith("{"):
            continue
        for end in range(len(lines), idx, -1):
            chunk = "\n".join(lines[idx:end]).strip()
            try:
                return json.loads(chunk)
            except Exception:
                continue
    return None


def cc(tool: str, args: dict, timeout_ms: int = 240000, parse: bool = True):
    if not NODE.exists():
        raise CCError(f"找不到 ChatCut 自带 node: {NODE}（设 CHATCUT_NODE 环境变量可覆盖）")
    if not BRIDGE.exists():
        raise CCError(f"找不到桥脚本: {BRIDGE}")
    env = os.environ.copy()
    env["CHATCUT_MCP_TIMEOUT_MS"] = str(timeout_ms)
    payload = json.dumps(args, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [str(NODE), str(BRIDGE), "call", tool, "-"],
            input=payload, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout_ms / 1000.0 + 45, env=env, cwd=str(ROOT if ROOT.exists() else SRC_DIR.parent),
        )
    except subprocess.TimeoutExpired as exc:
        raise CCError(f"{tool} 超时（>{timeout_ms}ms）") from exc
    out = _clean_output(proc.stdout or "")
    err = _clean_output(proc.stderr or "")
    if proc.returncode != 0:
        raise CCError(f"{tool} 调用失败 (exit {proc.returncode}): {err or out[:800]}")
    if parse:
        parsed = _parse_json_text(out)
        if parsed is not None:
            if isinstance(parsed, dict) and parsed.get("success") is False and parsed.get("error"):
                raise CCError(f"{tool} 返回失败: {json.dumps(parsed, ensure_ascii=False)[:900]}")
            return parsed
        if out.lower().startswith("error") or "error:" in out[:200].lower():
            raise CCError(f"{tool} 返回错误: {out[:900]}")
        return out
    return out


# ----------------------------------------------------------------------------- state
def state_path(project_id: str) -> Path:
    return STATE_DIR / f"{project_id}.json"


def save_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state.setdefault("updatedAt", time.strftime("%Y-%m-%d %H:%M:%S"))
    state["updatedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
    state_path(state["projectId"]).write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state(project_id: str) -> dict:
    p = state_path(project_id)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    # 允许对历史工程直接工作（缺字段时从项目补）
    return {"projectId": project_id}


def project_dir(project_id: str) -> Path:
    return ROOT / project_id / "project.chatcutproject"


def find_source_video(project_id: str, state: dict | None = None) -> str | None:
    """源素材路径：优先取 state.sourceVideo；历史工程缺 state 时从工程 VideoAsset 的 path 反查。"""
    state = state if state is not None else load_state(project_id)
    src = state.get("sourceVideo")
    if src:
        return src
    vdir = project_dir(project_id) / "assets" / "video"
    if vdir.is_dir():
        for jf in sorted(vdir.glob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue
            p = data.get("path") or data.get("originalPath")
            if p:
                return p
    return None


def default_out_path(project_id: str, state: dict | None = None) -> Path:
    """默认成片路径＝原素材同目录：<源素材目录>/<源文件名>_口播爆款.mp4。"""
    state = state if state is not None else load_state(project_id)
    src = find_source_video(project_id, state)
    if src:
        sp = Path(src)
        return sp.parent / f"{sp.stem}_口播爆款.mp4"
    if state.get("defaultOut"):
        return Path(state["defaultOut"])
    return ROOT / f"{state.get('projectName', project_id)}_口播爆款.mp4"


# ----------------------------------------------------------------------------- media helpers
def run_cmd(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def probe_video(path: str) -> dict:
    if not FFPROBE.exists():
        raise CCError(f"找不到 ffprobe: {FFPROBE}")
    p = run_cmd([str(FFPROBE), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    if p.returncode != 0:
        raise CCError(f"ffprobe 失败: {p.stderr[:500]}")
    return json.loads(p.stdout)


def measure_loudness(path: str) -> dict:
    if not FFMPEG.exists():
        return {}
    p = run_cmd([str(FFMPEG), "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"])
    txt = p.stderr or ""
    out = {}
    m = re.search(r"Integrated loudness:\s*\n?\s*I:\s*([-\d.]+)\s*LUFS", txt)
    if m:
        out["integratedLufs"] = float(m.group(1))
    m = re.search(r"True peak:\s*\n?\s*Peak:\s*([-\d.]+)\s*dBFS", txt)
    if m:
        out["truePeakDbfs"] = float(m.group(1))
    m = re.search(r"Loudness range:\s*\n?\s*LRA:\s*([-\d.]+)\s*LU", txt)
    if m:
        out["lra"] = float(m.group(1))
    return out


def make_contact_sheet(video: str, out_jpg: str, interval_sec: float = 18.0, cols: int = 4, rows: int = 4) -> bool:
    if not FFMPEG.exists():
        return False
    Path(out_jpg).parent.mkdir(parents=True, exist_ok=True)
    vf = f"fps=1/{interval_sec},scale=270:-2,tile={cols}x{rows}:padding=4:margin=4"
    p = run_cmd([str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", video, "-vf", vf, "-frames:v", "1", "-q:v", "2", out_jpg])
    return p.returncode == 0 and Path(out_jpg).exists()


def verify_video(video: str, sheet: str | None = None) -> dict:
    path = Path(video)
    if not path.exists():
        raise CCError(f"成片不存在: {video}")
    pr = probe_video(str(path))
    streams = pr.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    fmt = pr.get("format", {})
    fps_txt = v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1"
    try:
        n, d = fps_txt.split("/")
        fps = round(float(n) / float(d), 3) if float(d) else 0
    except Exception:
        fps = 0
    report = {
        "file": str(path),
        "bytes": int(fmt.get("size", path.stat().st_size)),
        "durationSec": round(float(fmt.get("duration", 0) or 0), 3),
        "bitrateKbps": round(float(fmt.get("bit_rate", 0) or 0) / 1000),
        "video": {"codec": v.get("codec_name"), "profile": v.get("profile"), "pixFmt": v.get("pix_fmt"),
                  "width": v.get("width"), "height": v.get("height"), "fps": fps, "frames": v.get("nb_frames")},
        "audio": {"codec": a.get("codec_name"), "sampleRate": a.get("sample_rate"), "channels": a.get("channels")},
    }
    report["loudness"] = measure_loudness(str(path))
    if sheet is None:
        sheet = str(ROOT / ".agent" / "koubo-checks" / f"{path.stem}_sheet.jpg")
    ok = make_contact_sheet(str(path), sheet, interval_sec=max(5.0, report["durationSec"] / 12.0))
    report["contactSheet"] = sheet if ok else None
    return report


# ----------------------------------------------------------------------------- ChatCut helpers
def list_tracks(pid: str) -> list[dict]:
    res = cc("edit_track", {"projectId": pid, "action": "list"})
    tracks = res.get("tracks") if isinstance(res, dict) else None
    if tracks is None and isinstance(res, list):
        tracks = res
    return tracks or []


def find_track(tracks: list[dict], name: str | None = None, ttype: str | None = None):
    for t in tracks:
        if name is not None and t.get("name") != name:
            continue
        if ttype is not None and t.get("type") != ttype:
            continue
        return t
    return None


def ensure_track(pid: str, ttype: str, name: str) -> str:
    tracks = list_tracks(pid)
    t = find_track(tracks, name=name)
    if t:
        return t["id"]
    cc("edit_track", {"projectId": pid, "action": "create", "type": ttype, "name": name})
    tracks = list_tracks(pid)
    t = find_track(tracks, name=name)
    if not t:
        raise CCError(f"创建轨道失败: {name}")
    return t["id"]


def update_track(pid: str, track_id: str, **fields) -> None:
    payload = {"projectId": pid, "action": "update", "trackId": track_id}
    payload.update(fields)
    cc("edit_track", payload)


def get_timeline_info(pid: str) -> dict:
    txt = cc("preview_timeline", {"projectId": pid, "views": ["timeline"], "limit": 1}, parse=False)
    if not isinstance(txt, str):
        txt = "\n".join(txt)
    info_map = {"timelineId": None, "durationFrames": 0, "fps": 30, "width": 0, "height": 0}
    m = re.search(r'Timeline "[^"]*"\s+([0-9a-f-]+)\s*\|\s*(\d+)x(\d+)\s+(\d+)fps\s*\|\s*(\d+)f\s*\(', txt)
    if m:
        info_map = {"timelineId": m.group(1), "width": int(m.group(2)), "height": int(m.group(3)),
                    "fps": int(m.group(4)), "durationFrames": int(m.group(5))}
    return info_map


def list_track_items(pid: str, track_id: str) -> list[dict]:
    items, seen = [], set()
    offset, total = 0, None
    while True:
        txt = cc("preview_timeline", {"projectId": pid, "views": ["timeline"], "tracks": [track_id], "limit": 100, "offset": offset}, parse=False)
        if not isinstance(txt, str):
            txt = "\n".join(txt)
        m = re.search(r"showing (\d+) of (\d+) entries", txt)
        if m:
            total = int(m.group(2))
        for line in txt.splitlines():
            mm = METACUT_RE.search(line)
            if not mm:
                continue
            iid = mm.group(4)
            if iid in seen:
                continue
            seen.add(iid)
            items.append({"id": iid, "start": int(mm.group(1)), "end": int(mm.group(2)),
                          "type": mm.group(3), "line": mm.group(5).strip()})
        if total is None or offset + 100 >= total or not m:
            break
        offset += 100
    return items


def read_all_captions(pid: str) -> dict:
    res = cc("read_captions", {"projectId": pid, "limit": 100})
    if not isinstance(res, dict):
        raise CCError(f"read_captions 返回异常: {str(res)[:400]}")
    rev = res.get("revision")
    cards = list(res.get("cards") or [])
    page = res.get("page") or {}
    nxt = page.get("nextOffset")
    guard = 0
    while nxt is not None and guard < 30:
        guard += 1
        r2 = cc("read_captions", {"projectId": pid, "limit": 100, "offset": nxt, "revision": rev})
        cards.extend(r2.get("cards") or [])
        page = r2.get("page") or {}
        nxt = page.get("nextOffset")
        rev = r2.get("revision", rev)
    res["cards"] = cards
    res["revision"] = rev
    return res


def caption_track_of(res: dict):
    tracks = ((res.get("captions") or {}).get("tracks")) or []
    if isinstance(tracks, dict):
        tracks = [tracks]
    return tracks[0] if tracks else None


# ----------------------------------------------------------------------------- caption gate
def caption_gate_path(pid: str) -> Path:
    return CAPTION_GATE_DIR / f"{pid}.json"


def _caption_gate_rules() -> dict:
    if not CAPTION_GATE_RULES.exists():
        raise CCError(f"缺字幕门禁规则文件: {CAPTION_GATE_RULES}")
    return json.loads(CAPTION_GATE_RULES.read_text(encoding="utf-8"))


def _cap_text(card: dict) -> str:
    return (card.get("displayText") or card.get("text") or "").strip()


def _plan_for_gate(pid: str) -> dict:
    state = load_state(pid)
    lp = state.get("lastPlan")
    if lp and Path(lp).exists():
        try:
            return json.loads(Path(lp).read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def audit_captions(pid: str) -> dict:
    """字幕门禁自动检查：错字词表、CJK 单行长度、空卡/换行、样式（无描边+4px 黑影）、主持人分色/布局。"""
    rules = _caption_gate_rules()
    max_cjk = int(rules.get("maxCjkChars") or 12)
    banned = rules.get("forbiddenPhrases") or []
    plan = _plan_for_gate(pid)
    res = read_all_captions(pid)
    track = caption_track_of(res) or {}
    es = track.get("effectiveStyle") or {}
    cards = res.get("cards") or []
    errors: list[str] = []
    warnings: list[str] = []
    if not cards:
        errors.append("字幕卡为 0：请先 finish --no-export（或 edit_captions enable）")
    if not track:
        errors.append("找不到字幕轨：请先 finish --no-export（或 edit_captions enable）")

    base_color = str(plan.get("baseColor") or plan.get("base_color") or DEFAULT_BASE_COLOR).lower()
    host_color = str(plan.get("hostColor") or plan.get("host_color") or DEFAULT_HOST_COLOR).lower()
    host_cues = plan.get("hostCues") or plan.get("host_cues") or []
    cap_plan = plan.get("caption") or {}
    shadow = str(cap_plan.get("shadow") or plan.get("shadow") or DEFAULT_SHADOW)
    layout = cap_plan.get("layout") or DEFAULT_LAYOUT

    rows = []
    host_hits = 0
    for idx, c in enumerate(cards, 1):
        disp = _cap_text(c)
        cjk = len(re.findall(r"[\u4e00-\u9fff]", disp))
        own = str((c.get("ownStyle") or {}).get("color") or "")
        is_host = any(cue and cue in disp for cue in host_cues)
        if is_host:
            host_hits += 1
        rows.append({
            "index": idx, "id": c.get("id"),
            "startSec": round(float(c.get("start", 0)) / 1e6, 2),
            "endSec": round(float(c.get("end", 0)) / 1e6, 2),
            "text": disp, "cjkChars": cjk, "isHost": is_host, "ownColor": own or None,
        })
        if not disp:
            errors.append(f"第 {idx} 条字幕为空")
            continue
        if "\n" in disp or "\r" in disp:
            errors.append(f"第 {idx} 条字幕含换行：{disp!r}")
        if "  " in disp:
            errors.append(f"第 {idx} 条字幕含连续空格：{disp!r}")
        if cjk > max_cjk:
            errors.append(f"第 {idx} 条字幕 {cjk} 个汉字（上限 {max_cjk}，会折两行）：{disp}")
        for r in banned:
            pat = r.get("pattern") or ""
            if pat and pat in disp:
                rep = r.get("replace") or ""
                note = r.get("note") or ""
                errors.append(f"第 {idx} 条字幕命中禁用错字「{pat}」→ 应为「{rep}」：{disp}" + (f"（{note}）" if note else ""))
        if host_cues:
            if is_host and own.lower() != host_color:
                errors.append(f"第 {idx} 条主持人字幕应为 {host_color}，当前 ownStyle={own or '未设置'}：{disp}")
            if (not is_host) and own and own.lower() == host_color:
                errors.append(f"第 {idx} 条非主持人字幕误设为 {host_color}：{disp}")

    for cue in host_cues:
        if cue and not any(cue in _cap_text(c) for c in cards):
            errors.append(f"plan.hostCues 的「{cue}」未命中任何字幕卡（检查文案或 hostCues）")

    sw, so = es.get("strokeWidth"), es.get("strokeOpacity")
    if sw is None or so is None or abs(float(sw)) > 1e-6 or abs(float(so)) > 1e-6:
        errors.append(f"字幕描边未归零：strokeWidth={sw} strokeOpacity={so}（应为无描边 0/0）")
    got_shadow = re.sub(r"\s+", " ", str(es.get("textShadow") or "").strip().lower())
    exp_shadow = re.sub(r"\s+", " ", shadow.strip().lower())
    if got_shadow != exp_shadow:
        errors.append(f"字幕阴影不符：当前「{es.get('textShadow')}」应为「{shadow}」")
    track_color = str(es.get("color") or "").lower()
    if track_color != base_color:
        errors.append(f"字幕主讲色不符：当前 {es.get('color')} 应为 {base_color}")
    eff_layout = track.get("effectiveLayout") or track.get("layout") or {}
    for k in ("left", "top", "width", "height"):
        if k in eff_layout and abs(float(eff_layout.get(k, 0)) - float(layout.get(k, 0))) > 2:
            errors.append(f"字幕布局 {k}={eff_layout.get(k)} 与预期 {layout.get(k)} 不符")

    return {
        "ok": not errors, "errors": errors, "warnings": warnings,
        "projectId": pid,
        "timelineId": res.get("timelineId"),
        "revision": res.get("revision"),
        "captionTrackId": track.get("id") or track.get("trackId"),
        "cardCount": len(cards), "hostHits": host_hits,
        "effectiveStyle": {k: es.get(k) for k in ("color", "strokeWidth", "strokeOpacity", "textShadow", "fontFamily", "fontWeight")},
        "layout": {k: eff_layout.get(k) for k in ("left", "top", "width", "height")},
        "baseColor": base_color, "hostColor": host_color, "hostCues": host_cues,
        "texts": [_cap_text(c) for c in cards], "rows": rows,
    }


def caption_gate_fingerprint(report: dict) -> dict:
    """签核快照的语义指纹：不依赖可能被导出刷新的 revision，但任何字幕文字/样式/分色/布局变化都会失配。"""
    return {
        "timelineId": report.get("timelineId"),
        "captionTrackId": report.get("captionTrackId"),
        "texts": report.get("texts") or [],
        "hostFlags": [bool(r.get("isHost")) for r in (report.get("rows") or [])],
        "ownColors": [str(r.get("ownColor") or "").lower() for r in (report.get("rows") or [])],
        "effectiveStyle": report.get("effectiveStyle") or {},
        "layout": report.get("layout") or {},
    }


def caption_gate_status(pid: str) -> dict:
    report = audit_captions(pid)
    gp = caption_gate_path(pid)
    approved = None
    stale = None
    if gp.exists():
        try:
            approved = json.loads(gp.read_text(encoding="utf-8"))
            stale = approved.get("fingerprint") != caption_gate_fingerprint(report)
        except Exception as exc:
            stale = True
            report["errors"].append(f"门禁记录损坏：{gp} ({exc})")
    return {"report": report, "gatePath": str(gp), "approved": approved, "stale": stale, "exists": gp.exists()}


def enforce_caption_gate(pid: str) -> dict:
    st = caption_gate_status(pid)
    rep = st["report"]
    if not rep["ok"]:
        raise CCError("字幕门禁 FAIL：\n- " + "\n- ".join(rep["errors"][:20])
                      + f"\n修复后重新审校并签核：python koubo_cut.py caption-gate --project {pid} --approve")
    if not st["exists"]:
        raise CCError(f"字幕门禁未签核：导出前必须逐条审校全部 {rep['cardCount']} 条字幕，"
                      f"再运行：python koubo_cut.py caption-gate --project {pid} --approve")
    if st["stale"]:
        raise CCError(f"字幕门禁记录已过期（签核后字幕文字/样式/分色/布局发生变化）：请重新逐条审校并运行："
                      f"python koubo_cut.py caption-gate --project {pid} --approve")
    return rep


def cmd_caption_gate(args) -> int:
    pid = args.project
    st = caption_gate_status(pid)
    rep = st["report"]
    for row in rep["rows"]:
        tag = "主持-白" if row["isHost"] else "主讲-黄"
        print(f"{row['index']:02d} [{row['startSec']:6.2f}-{row['endSec']:6.2f}s] {tag} {row['text']} ({row['cjkChars']}字)")
    print(f"revision={rep['revision']} cards={rep['cardCount']} host={rep['hostHits']}")
    print("style:", json.dumps(rep["effectiveStyle"], ensure_ascii=False),
          "layout:", json.dumps(rep["layout"], ensure_ascii=False))
    for e in rep["errors"]:
        print("[GATE-FAIL] " + e)
    for w in rep["warnings"]:
        print("[GATE-WARN] " + w)
    if st["exists"]:
        approved = st["approved"] or {}
        if st["stale"]:
            print("[GATE] 已有签核记录但字幕文字/样式/分色/布局已变化：需要重新逐条审校并 --approve")
        else:
            print(f"[GATE] 已签核：{approved.get('approvedAt')} by {approved.get('approvedBy')} (rev {approved.get('revision')})")
    else:
        print("[GATE] 尚未签核：请逐条审校后运行 caption-gate --project <id> --approve")
    if not rep["ok"]:
        print("[GATE] FAIL：存在阻断项，修复后重新审校")
        return 2
    print("[GATE] 自动检查 PASS")
    if not args.approve:
        return 0

    CAPTION_GATE_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "projectId": pid, "timelineId": rep["timelineId"], "revision": rep["revision"],
        "approvedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "approvedBy": args.reviewer or "assistant",
        "note": args.note or "",
        "cardCount": rep["cardCount"], "hostHits": rep["hostHits"],
        "effectiveStyle": rep["effectiveStyle"], "layout": rep["layout"],
        "texts": rep["texts"], "fingerprint": caption_gate_fingerprint(rep),
        "rulesVersion": _caption_gate_rules().get("version"),
    }
    gp = caption_gate_path(pid)
    gp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    md = CAPTION_GATE_DIR / f"{pid}_review.md"
    lines = [
        f"# 字幕审校门禁记录 {pid}", "",
        f"- 签核时间：{record['approvedAt']}",
        f"- 签核人：{record['approvedBy']}",
        f"- revision：`{record['revision']}`",
        f"- 字幕卡：{record['cardCount']} 张（主持人白字 {record['hostHits']} 张）",
        f"- 备注：{record['note'] or '—'}", "",
        "| # | 时间 | 角色 | 字幕 | 字数 |", "|---|---|---|---|---|",
    ]
    for row in rep["rows"]:
        role = "主持人" if row["isHost"] else "主讲"
        lines.append(f"| {row['index']} | {row['startSec']:.2f}–{row['endSec']:.2f}s | {role} | {row['text']} | {row['cjkChars']} |")
    lines.append("")
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"[GATE] 签核 PASS → {gp}")
    print(f"[GATE] 审校表 → {md}")
    return 0


# ----------------------------------------------------------------------------- doctor
def cmd_doctor(_args) -> int:
    ok = True
    info(f"ROOT={ROOT} (exists={ROOT.exists()})")
    info(f"NODE={NODE} (exists={NODE.exists()})")
    if not NODE.exists():
        ok = False
    info(f"BRIDGE={BRIDGE} (exists={BRIDGE.exists()})")
    if not BRIDGE.exists():
        ok = False
    info(f"FFMPEG={FFMPEG} (exists={FFMPEG.exists()})  FFPROBE={FFPROBE.exists()}")
    if not FFMPEG.exists() or not FFPROBE.exists():
        warn("ffmpeg/ffprobe 缺失：仅影响校验与抽帧，不影响 ChatCut 导出")
    try:
        res = cc("list_projects", {"limit": 3})
        n = len(res.get("projects", [])) if isinstance(res, dict) else "?"
        info(f"ChatCut Desktop 桥连通 ✓ (projects sample={n})")
    except Exception as exc:
        ok = False
        warn(f"ChatCut Desktop 桥不可用：{exc}")
        info("请确认 ChatCut Desktop 已启动并登录（中文版/国际版均可），%APPDATA%\\ChatCut\\chatcut-mcp.cmd 存在。")
    info("doctor " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


# ----------------------------------------------------------------------------- prep
def _wait_transcription(pid: str, asset_id: str, max_tries: int = 15) -> dict:
    last = {}
    for attempt in range(max_tries):
        last = cc("track_progress", {"projectId": pid, "target": "transcription", "action": "wait",
                                     "assetIds": [asset_id]}, timeout_ms=110000)
        entries = last.get("entries") or []
        st = entries[0].get("status") if entries else None
        info(f"转写状态: {st} (attempt {attempt + 1}/{max_tries})")
        if entries and entries[0].get("terminal"):
            if entries[0].get("transcriptAvailable") or entries[0].get("ok"):
                return entries[0]
            break
    # 某些素材导入未自动排队：显式触发一次
    try:
        info("转写未完成，尝试 trigger_transcript 后继续等待…")
        cc("trigger_transcript", {"projectId": pid, "assetId": asset_id})
        last = cc("track_progress", {"projectId": pid, "target": "transcription", "action": "wait",
                                     "assetIds": [asset_id]}, timeout_ms=110000)
        entries = last.get("entries") or []
        if entries and entries[0].get("transcriptAvailable"):
            return entries[0]
    except Exception as exc:
        warn(f"trigger_transcript/wait 失败: {exc}")
    raise CCError(f"转写未完成或失败: {json.dumps(last, ensure_ascii=False)[:600]}")


def prep(video: str, name: str | None = None, project_id: str | None = None, skip_transcription: bool = False) -> dict:
    src = Path(video)
    if not src.exists():
        raise CCError(f"源视频不存在: {video}")
    pr = probe_video(str(src))
    v = next((s for s in pr.get("streams", []) if s.get("codec_type") == "video"), {})
    w, h = v.get("width"), v.get("height")
    if w and h and w > h:
        warn(f"源视频是横屏 {w}x{h}；口播爆款默认建 1080x1920 竖屏时间线（ChatCut 会缩放/裁切）")
    info(f"源视频 {w}x{h} {float(pr.get('format', {}).get('duration', 0)):.2f}s")

    if project_id:
        state = load_state(project_id)
        pid = project_id
    else:
        pname = name or f"{src.stem}_口播剪辑"
        res = cc("create_project", {
            "name": pname,
            "description": f"抖音口播爆款剪辑：{src.name}",
            "compositionWidth": 1080, "compositionHeight": 1920, "fps": 30,
        }, timeout_ms=120000)
        pid = res.get("projectId") or res.get("id")
        if not pid:
            raise CCError(f"create_project 未返回 projectId: {str(res)[:500]}")
        state = {
            "projectId": pid,
            "timelineId": res.get("timelineId"),
            "projectName": pname,
            "projectDir": str(project_dir(pid)),
            "sourceVideo": str(src),
            "defaultOut": str(src.parent / f"{src.stem}_口播爆款.mp4"),
            "exportRule": "same_dir_as_source",
        }
        save_state(state)
        info(f"已建工程 {pid} (timeline {state.get('timelineId')})")

    if state.get("assetId"):
        info(f"工程已有素材 assetId={state['assetId']}，跳过导入")
    else:
        info("导入素材并触发云端转写（push_asset）…")
        res = cc("push_asset", {"projectId": pid, "filePath": str(src)}, timeout_ms=600000)
        results = res.get("results") if isinstance(res, dict) else None
        item = results[0] if isinstance(results, list) and results else (res if isinstance(res, dict) else {})
        asset_id = item.get("assetId") or item.get("id")
        if not asset_id:
            raise CCError(f"push_asset 未返回 assetId: {json.dumps(res, ensure_ascii=False)[:800]}")
        state["assetId"] = asset_id
        save_state(state)
        info(f"素材已导入 assetId={asset_id}")
        if not skip_transcription:
            ent = _wait_transcription(pid, asset_id)
            info(f"转写完成 status={ent.get('status')}")

    rs = cc("read_script", {"projectId": pid}, timeout_ms=120000)
    state["timelinePath"] = rs.get("timelinePath") or state.get("timelinePath")
    lib = rs.get("libraryPath") or state.get("libraryPath")
    state["libraryPath"] = lib
    if lib and Path(lib).is_dir():
        state["libraryFiles"] = sorted(str(p) for p in Path(lib).glob("*.md"))
    else:
        # 兼容 libraryPath 直接给到 md 文件
        state["libraryFiles"] = [lib] if lib and Path(lib).exists() else []
    save_state(state)
    info(f"timeline.md → {state.get('timelinePath')}")
    for lf in state.get("libraryFiles", []):
        info(f"逐字稿 → {lf}")
    info("下一步：取逐字稿 [sN] 行按「钩子→痛点→方案→证据→行动→祝福结尾」排进 timeline.md 的 V1（或直接 `apply` 做全量粗剪），再 `finish --plan plan.json`。")
    return state


def cmd_prep(args) -> int:
    prep(args.video, args.name, args.project, args.skip_transcription)
    return 0


# ----------------------------------------------------------------------------- apply
def _find_library_md(state: dict) -> Path:
    libs = state.get("libraryFiles") or []
    for p in libs:
        if Path(p).exists() and Path(p).suffix.lower() == ".md":
            return Path(p)
    lp = state.get("libraryPath")
    if lp and Path(lp).is_dir():
        mds = sorted(Path(lp).glob("*.md"))
        if mds:
            return mds[0]
    if lp and Path(lp).exists() and Path(lp).suffix.lower() == ".md":
        return Path(lp)
    raise CCError("找不到逐字稿 library/*.md，请先运行 prep 或确认转写完成")


def build_full_timeline_from_library(state: dict) -> Path:
    pid = state["projectId"]
    timeline_path = Path(state.get("timelinePath") or (project_dir(pid) / ".agent-workspace" / "timeline.md"))
    lib_path = _find_library_md(state)
    lib_lines = lib_path.read_text(encoding="utf-8").splitlines()
    filename = next((ln[2:].strip() for ln in lib_lines if ln.startswith("# ")), lib_path.stem.replace(".md", ""))
    rows = []
    for ln in lib_lines:
        s = ln.strip()
        if not s.startswith("[s"):
            continue
        s = re.sub(r"\s*\[pause\s+[^\]]+\]\s*", " ", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        rows.append(s)
    if not rows:
        raise CCError(f"逐字稿里没有 [sN] 行: {lib_path}")
    old = timeline_path.read_text(encoding="utf-8") if timeline_path.exists() else "# Timeline\n\n<!-- script:body -->\n"
    idx = old.find("<!-- script:body -->")
    header = old[:idx + len("<!-- script:body -->")] if idx != -1 else "# Timeline\n\n<!-- script:body -->"
    # 去掉旧正文（含旧轨标题），重建 V1；保留 script 头注释使 apply_script 校验通过
    content = header.rstrip() + f"\n\n## V1\n\n### {filename}\n\n" + "\n".join(rows) + "\n"
    timeline_path.write_text(content, encoding="utf-8")
    info(f"已把 {len(rows)} 句逐字稿按原顺序写入 {timeline_path}（保留脚注校验头）")
    return timeline_path


def _apply_with_retry(pid: str, state: dict) -> dict:
    try:
        return cc("apply_script", {"projectId": pid}, timeout_ms=240000)
    except CCError as exc:
        if "stale" in str(exc).lower() or "changed" in str(exc).lower() or "out of date" in str(exc).lower():
            info("逐字稿/时间线版本过期，重新 read_script 后重试一次…")
            rs = cc("read_script", {"projectId": pid}, timeout_ms=120000)
            state["timelinePath"] = rs.get("timelinePath") or state.get("timelinePath")
            state["libraryPath"] = rs.get("libraryPath") or state.get("libraryPath")
            if state.get("libraryPath") and Path(state["libraryPath"]).is_dir():
                state["libraryFiles"] = sorted(str(p) for p in Path(state["libraryPath"]).glob("*.md"))
            build_full_timeline_from_library(state)
            return cc("apply_script", {"projectId": pid}, timeout_ms=240000)
        raise


def apply_edit(args_project: str, auto_place: bool = True, clean: bool = True, smooth: bool = True) -> dict:
    pid = args_project
    state = load_state(pid)
    tl_path = Path(state.get("timelinePath") or (project_dir(pid) / ".agent-workspace" / "timeline.md"))
    if not tl_path.exists():
        rs = cc("read_script", {"projectId": pid}, timeout_ms=120000)
        state["timelinePath"] = rs.get("timelinePath")
        state["libraryPath"] = rs.get("libraryPath")
        if state.get("libraryPath") and Path(state["libraryPath"]).is_dir():
            state["libraryFiles"] = sorted(str(p) for p in Path(state["libraryPath"]).glob("*.md"))
        save_state(state)
        tl_path = Path(state["timelinePath"])

    text = tl_path.read_text(encoding="utf-8")
    body = text.split("<!-- script:body -->", 1)[-1]
    has_rows = bool(re.search(r"^\s*\[s\d+\]", body, re.M))
    if not has_rows:
        if not auto_place:
            raise CCError(f"timeline.md 里没有 [sN] 行，请先按逐字稿手动编排再 apply：{tl_path}")
        build_full_timeline_from_library(state)
        has_rows = True
        save_state(state)

    info("提交剧本/剪辑到时间线（apply_script）…")
    res = _apply_with_retry(pid, state)
    info("apply_script 完成: " + json.dumps(res, ensure_ascii=False)[:500])

    if clean:
        info("清理口癖与压缩停顿（clean_script）…")
        cres = cc("clean_script", {"projectId": pid}, timeout_ms=240000)
        info("clean_script: " + str(cres.get("result") if isinstance(cres, dict) else cres)[:400])

    tracks = list_tracks(pid)
    main = find_track(tracks, ttype="video")
    # 口播音轨：优先 role anchor / 名字口播，否则第一条 audio
    speech = None
    for t in tracks:
        if t.get("type") == "audio" and (t.get("audioDucking") or {}).get("role") == "anchor":
            speech = t
            break
    if not speech:
        speech = find_track(tracks, name="口播", ttype="audio") or next((t for t in tracks if t.get("type") == "audio"), None)
    if main:
        update_track(pid, main["id"], name="主画面")
    if speech:
        update_track(pid, speech["id"], name="口播", audioDucking={"role": "anchor"})
        if smooth:
            info("平滑口播切点（smooth_audio）…")
            sres = cc("smooth_audio", {"projectId": pid, "trackIds": [speech["id"]]}, timeout_ms=180000)
            info("smooth_audio: " + json.dumps(sres.get("counts", sres), ensure_ascii=False)[:300])
        state["speechTrackId"] = speech["id"]
    else:
        warn("未找到口播音轨（可能源视频无声）；跳过 smooth_audio")
    info_map = get_timeline_info(pid)
    state["timelineId"] = info_map.get("timelineId") or state.get("timelineId")
    state["durationFrames"] = info_map.get("durationFrames")
    state["fps"] = info_map.get("fps") or 30
    save_state(state)
    info(f"时间线就绪：{state['durationFrames']} 帧 / {state['durationFrames'] / state['fps']:.2f}s")
    return state


def cmd_apply(args) -> int:
    apply_edit(args.project, auto_place=not args.manual_only, clean=not args.no_clean, smooth=not args.no_smooth)
    return 0


# ----------------------------------------------------------------------------- captions
def finish_captions(pid: str, plan: dict) -> dict:
    cap_plan = plan.get("caption") or {}
    tpl = cap_plan.get("catalogTemplateId") or DEFAULT_CAPTION_TEMPLATE
    lang = cap_plan.get("languageCode") or "zh-Hans"
    layout = cap_plan.get("layout") or DEFAULT_LAYOUT
    base_color = plan.get("baseColor") or plan.get("base_color") or DEFAULT_BASE_COLOR
    host_color = plan.get("hostColor") or plan.get("host_color") or DEFAULT_HOST_COLOR
    shadow = cap_plan.get("shadow") or plan.get("shadow") or DEFAULT_SHADOW
    host_cues = plan.get("hostCues") or plan.get("host_cues") or []

    res = read_all_captions(pid)
    ctrack = caption_track_of(res)
    if ctrack is None or not res.get("cards"):
        info("启用字幕轨（edit_captions enable）…")
        cc("edit_captions", {"projectId": pid, "action": "enable"}, timeout_ms=120000)
        res = read_all_captions(pid)
        ctrack = caption_track_of(res)
        if ctrack is None or not res.get("cards"):
            raise CCError(f"enable 后仍没有字幕卡：{json.dumps(res, ensure_ascii=False)[:400]}")

    cap_track_id = ctrack.get("id") or ctrack.get("trackId")
    preset = ((ctrack.get("effectiveStyle") or {}).get("preset")) or ""
    want_preset = f"catalog:{tpl}:{lang}"
    if preset != want_preset:
        info(f"套字幕模板 {tpl} ({lang})…")
        cc("edit_captions", {"projectId": pid, "action": "template",
                             "json": json.dumps({"catalogTemplateId": tpl, "languageCode": lang}, ensure_ascii=False)},
           timeout_ms=180000)
        res = read_all_captions(pid)
        ctrack = caption_track_of(res)
        cap_track_id = ctrack.get("id") or cap_track_id
    else:
        info(f"字幕模板已是 {preset}，跳过 template")

    info(f"设置字幕位置 {layout} 与栈样式（无描边 + 阴影 {shadow}，基础色 {base_color}）…")
    cc("edit_captions", {"projectId": pid, "action": "update_track", "trackId": cap_track_id, "layout": layout}, timeout_ms=120000)
    style = {
        "color": base_color,
        "strokeWidth": 0,
        "strokeOpacity": 0,
        "strokeColor": "#000000",
        "textShadow": shadow,
        # 固化：思源黑体常规(不加粗) + 小两号字号，覆盖字幕模板原生的 Xinqingnian Ti / 800 / 0.075
        "fontFamily": cap_plan.get("fontFamily") or DEFAULT_CAPTION_FONT,
        "fontWeight": str(cap_plan.get("fontWeight") or DEFAULT_CAPTION_WEIGHT),
        "fontSize": cap_plan.get("fontSize") or DEFAULT_CAPTION_FONT_SIZE,
    }
    for k, v in (cap_plan.get("style") or {}).items():
        style[k] = v
    cc("edit_captions", {"projectId": pid, "action": "update_track", "trackId": cap_track_id, "style": style}, timeout_ms=120000)

    # 主持人/提问者分色：按卡片文字包含关系匹配
    res = read_all_captions(pid)
    cards = res.get("cards") or []
    host_hits = []
    if host_cues:
        for c in cards:
            txt = c.get("displayText") or c.get("text") or ""
            if any(cue and cue in txt for cue in host_cues):
                host_hits.append(c)
    if host_hits:
        edits = [{"action": "set_card_style", "cardId": c["id"], "style": {"color": host_color}} for c in host_hits]
        cc("edit_captions", {"projectId": pid, "action": "batch", "edits": edits}, timeout_ms=120000)
        info(f"主持人字幕改为 {host_color}：{len(host_hits)} 张 → " + " / ".join((c.get('displayText') or c.get('text') or '') for c in host_hits))
    else:
        info("没有命中 hostCues 的主持人字幕卡（若需双人分色，检查 plan.hostCues 里应填每句提问卡片里出现的短语）")

    res = read_all_captions(pid)
    ctrack = caption_track_of(res) or {}
    es = ctrack.get("effectiveStyle") or {}
    info(f"字幕卡 {len(res.get('cards') or [])} 张 | preset={es.get('preset')} | color={es.get('color')} strokeW={es.get('strokeWidth')} shadow={es.get('textShadow')}")
    return {"captionTrackId": cap_track_id, "cards": len(res.get("cards") or []), "hostCards": len(host_hits),
            "effectiveStyle": {k: es.get(k) for k in ("preset", "color", "strokeWidth", "strokeOpacity", "textShadow", "fontFamily", "fontWeight")}}


# ----------------------------------------------------------------------------- audio
def finish_audio_mix(pid: str, plan: dict, total_frames: int, speech_track_id: str | None, fps: int) -> dict:
    out = {}
    # 1) 口播轨统一增益 -8dB（保留已有 fades/transitions）
    speech_gain = plan.get("speechGainDb", -8)
    if speech_track_id and speech_gain is not None:
        items = [it for it in list_track_items(pid, speech_track_id) if it["type"] == "audio"]
        if items:
            updates = [{"id": it["id"], "decibelAdjustment": speech_gain} for it in items]
            for i in range(0, len(updates), 80):
                cc("edit_item", {"projectId": pid, "updates": updates[i:i + 80]}, timeout_ms=180000)
            info(f"口播轨 {len(items)} 个片段统一 gain={speech_gain}dB")
            out["speechGainDb"] = speech_gain

    # 2) BGM
    bgm = plan.get("bgm")
    if bgm:
        bgm_track_id = ensure_track(pid, "audio", "背景音乐")
        duck = {"role": "follower", "duckDepthDb": bgm.get("duckDepthDb", -7.5)}
        update_track(pid, bgm_track_id, audioDucking=duck)
        items = [it for it in list_track_items(pid, bgm_track_id) if it["type"] == "audio"]
        if not items:
            asset_id = bgm.get("assetId") or "library:music:warm-vigil"
            info(f"添加 BGM {asset_id} 到 A_{bgm_track_id}…")
            cc("edit_item", {"projectId": pid, "adds": [{"type": "audio", "trackId": bgm_track_id,
                                                          "assetId": asset_id, "startFrame": bgm.get("startFrame", 0)}]},
               timeout_ms=180000)
            items = [it for it in list_track_items(pid, bgm_track_id) if it["type"] == "audio"]
        if not items:
            raise CCError("BGM 添加后未在轨道上找到条目")
        bgm_item = items[0]
        dur = int(bgm.get("durationFrames") or total_frames)
        upd = {"id": bgm_item["id"], "durationFrames": dur,
               "decibelAdjustment": bgm.get("decibelAdjustment", -10)}
        upd["fadeInDurationFrames"] = int(bgm.get("fadeInDurationFrames", 30))
        upd["fadeOutDurationFrames"] = int(bgm.get("fadeOutDurationFrames", 45))
        # v6 固化：不要开头低音量铺垫，直接从副歌起（sourceIn 微秒）；plan 显式给 sourceIn 时以 plan 为准，给 null/0 则从头播
        if "sourceIn" in bgm:
            if bgm.get("sourceIn"):
                upd["sourceIn"] = int(bgm["sourceIn"])
        else:
            upd["sourceIn"] = DEFAULT_BGM_SOURCE_IN_US
        cc("edit_item", {"projectId": pid, "updates": [upd]}, timeout_ms=120000)
        info(f"BGM 就绪：item={bgm_item['id']} gain={upd['decibelAdjustment']}dB dur={dur}f fadeIn={upd['fadeInDurationFrames']} fadeOut={upd['fadeOutDurationFrames']} sourceIn={upd.get('sourceIn', 0)} duck={duck}")
        out["bgmItemId"] = bgm_item["id"]
        out["bgmSourceIn"] = upd.get("sourceIn", 0)
    else:
        info("plan 无 bgm，跳过背景音乐")

    # 3) SFX
    sfx_list = plan.get("sfx") or []
    if sfx_list:
        sfx_track_id = ensure_track(pid, "audio", "音效")
        update_track(pid, sfx_track_id, audioDucking=None)
        items = [it for it in list_track_items(pid, sfx_track_id) if it["type"] == "audio"]
        if not items:
            # v6 固化：同轨音效半开区间不得重叠（bling 时长 67f），edit_item adds 遇冲突会整批报错；间距不足先预警
            sfx_frames = sorted(int(s.get("fromFrame", s.get("frame", 0))) for s in sfx_list)
            for a, b in zip(sfx_frames, sfx_frames[1:]):
                if b - a < 70:
                    warn(f"音效 fromFrame {a} → {b} 只差 {b - a}f（<70f）：bling 长 67f，同轨可能重叠导致整批 adds 失败，请拉开≥70f")
            adds = []
            for s in sorted(sfx_list, key=lambda x: x.get("fromFrame", x.get("frame", 0))):
                frame = s.get("fromFrame", s.get("frame", 0))
                adds.append({"type": "audio", "trackId": sfx_track_id, "fromFrame": int(frame),
                             "decibelAdjustment": float(s.get("gainDb", s.get("decibelAdjustment", -8))),
                             "assetId": s["assetId"]})
            info(f"添加 {len(adds)} 个音效到音效轨…")
            cc("edit_item", {"projectId": pid, "adds": adds}, timeout_ms=180000)
            items = [it for it in list_track_items(pid, sfx_track_id) if it["type"] == "audio"]
        else:
            # 幂等：数量一致则按时间顺序刷新电平
            if len(items) == len(sfx_list):
                ordered_plan = sorted(sfx_list, key=lambda x: x.get("fromFrame", x.get("frame", 0)))
                ordered_items = sorted(items, key=lambda x: x["start"])
                updates = [{"id": it["id"], "decibelAdjustment": float(s.get("gainDb", s.get("decibelAdjustment", -8)))}
                           for it, s in zip(ordered_items, ordered_plan)]
                cc("edit_item", {"projectId": pid, "updates": updates}, timeout_ms=120000)
                info(f"音效轨已存在 {len(items)} 个条目，按 plan 刷新电平")
            else:
                warn(f"音效轨已有 {len(items)} 个条目（plan {len(sfx_list)} 个），为避免重复未新增；重做请先 clear --track 音效")
        out["sfxCount"] = len([it for it in list_track_items(pid, sfx_track_id) if it["type"] == "audio"])
    else:
        info("plan 无 sfx，跳过音效")
    return out


# ----------------------------------------------------------------------------- packaging (MG + FX)
def _resolve_prop_defs(template: str, props: dict) -> list[dict]:
    defs = []
    for key, ptype, label, default in TEMPLATES[template]["props"]:
        defs.append({"key": key, "type": ptype, "label": label, "defaultValue": props.get(key, default)})
    return defs


def _push_mg(pid: str, template: str, name: str, props: dict, duration_frames: int, fps: int) -> str:
    meta = TEMPLATES[template]
    html = ASSETS_MG / meta["file"]
    if not html.exists():
        raise CCError(f"缺 MG 模板: {html}")
    w, h = meta["canvas"]
    payload = {
        "projectId": pid, "filePath": str(html), "type": "motion-graphic", "name": name,
        "width": w, "height": h, "duration": int(round(duration_frames / float(fps) * 1_000_000)),
        "properties": _resolve_prop_defs(template, props),
    }
    res = cc("push_asset", payload, timeout_ms=240000)
    cands = []
    if isinstance(res, dict):
        cands = res.get("results") or res.get("assets") or []
        if res.get("assetId"):
            return res["assetId"]
    if isinstance(cands, list) and cands:
        asset_id = cands[0].get("assetId") or cands[0].get("id")
        if cands[0].get("success") is False or cands[0].get("error"):
            raise CCError(f"MG push 失败 {template}: {json.dumps(cands[0], ensure_ascii=False)[:600]}")
        if asset_id:
            return asset_id
    raise CCError(f"push_asset 未返回 MG assetId ({template}): {json.dumps(res, ensure_ascii=False)[:700]}")


def finish_packaging(pid: str, plan: dict, fps: int) -> dict:
    out = {}
    cover = plan.get("cover")
    stickers = plan.get("stickers") or []
    effects = plan.get("effects") or []

    # v6 固化：封面走独立的「封面标题」轨，贴纸走「贴纸包装」轨，两轨分别判空、互不占位
    # （封面占 [0,120)f 时，同轨 startFrame<120 的贴纸会在 edit_item adds 整批报 Cannot place Item ... conflicts）
    if cover:
        cover_track_id = ensure_track(pid, "video", DEFAULT_COVER_TRACK_NAME)
        existing = list_track_items(pid, cover_track_id)
        mg_count = len([it for it in existing if it["type"] in ("motion-graphic", "mg")])
        if mg_count > 0:
            warn(f"{DEFAULT_COVER_TRACK_NAME}轨已有 {mg_count} 个条目，跳过封面新增；重做请先 clear --track {DEFAULT_COVER_TRACK_NAME}")
            out["skippedCover"] = True
        else:
            c = dict(cover)
            dur = int(c.get("durationFrames", 120))
            name = c.get("name") or "封面标题"
            props = c.get("props") or {
                "kicker": c.get("kicker", "口播分享"), "line1": c.get("line1", "重点来了"),
                "line2": c.get("line2", "别错过！"), "titleFont": c.get("titleFont", "Xinqingnian Ti"),
            }
            # tolerate top-level keys mixed into props
            for k in ("kicker", "line1", "line2", "titleFont"):
                if k in c and k not in props:
                    props[k] = c[k]
            aid = _push_mg(pid, "cover_title", name, props, dur, fps)
            add = {"type": "motion-graphic", "trackId": cover_track_id, "assetId": aid,
                   "startFrame": int(c.get("startFrame", 0)), "durationFrames": dur,
                   "left": int(c.get("left", 0)), "top": int(c.get("top", 0)),
                   "width": int(c.get("width", 1080)), "height": int(c.get("height", 1920))}
            cc("edit_item", {"projectId": pid, "adds": [add]}, timeout_ms=240000)
            info(f"封面标题 MG 已放入「{DEFAULT_COVER_TRACK_NAME}」轨：{name} ({props.get('line1','')}{props.get('line2','')})")
            out["coverAdded"] = 1

    if stickers:
        sticker_track_id = ensure_track(pid, "video", DEFAULT_STICKER_TRACK_NAME)
        existing = list_track_items(pid, sticker_track_id)
        mg_count = len([it for it in existing if it["type"] in ("motion-graphic", "mg")])
        if mg_count > 0:
            warn(f"{DEFAULT_STICKER_TRACK_NAME}轨已有 {mg_count} 个条目，为避免重复跳过贴纸新增；重做请先 clear --track {DEFAULT_STICKER_TRACK_NAME}")
            out["skippedStickers"] = True
        else:
            adds = []
            for idx, st in enumerate(sorted(stickers, key=lambda x: x.get("startFrame", 0))):
                tpl = st.get("template") or "sticker_stamp"
                if tpl not in TEMPLATES or tpl == "cover_title":
                    raise CCError(f"贴纸 template 非法: {tpl}")
                dur = int(st.get("durationFrames", 96))
                name = st.get("name") or f"贴纸_{st.get('props', {}).get('word') or idx + 1}"
                props = st.get("props") or {}
                aid = _push_mg(pid, tpl, name, props, dur, fps)
                cw, ch = TEMPLATES[tpl]["canvas"]
                adds.append({"type": "motion-graphic", "trackId": sticker_track_id, "assetId": aid,
                             "startFrame": int(st.get("startFrame", 0)), "durationFrames": dur,
                             "left": int(st.get("left", 0)), "top": int(st.get("top", 0)),
                             "width": int(st.get("width", cw)), "height": int(st.get("height", ch))})
                info(f"贴纸 MG 就绪：{name} [{st.get('startFrame')}, +{dur}f) @({st.get('left')},{st.get('top')})")
            if adds:
                cc("edit_item", {"projectId": pid, "adds": adds}, timeout_ms=240000)
                info(f"已把 {len(adds)} 个 MG 放入 {DEFAULT_STICKER_TRACK_NAME} 轨")
                out["mgAdded"] = len(adds)

    # pixel effects
    if effects:
        source_effects, track_effects = [], []
        for fx in effects:
            kind = fx.get("type") or "pixel-effect"
            if fx.get("track") or fx.get("onTrack") or (fx.get("startFrame") is not None and fx.get("targetFrame") is None and fx.get("targetItemId") is None):
                track_effects.append(fx)
            else:
                source_effects.append(fx)
        fx_track_id = None
        if track_effects:
            fx_track_id = ensure_track(pid, "video", "画面特效")
            existing_fx = [it for it in list_track_items(pid, fx_track_id) if it["type"] == "effect"]
            if existing_fx:
                warn(f"画面特效轨已有 {len(existing_fx)} 个效果，跳过时间线特效新增；重做请先 clear --track 画面特效")
                out["skippedEffects"] = True
            else:
                adds = []
                for fx in track_effects:
                    adds.append({"type": "pixel-effect", "trackId": fx_track_id, "assetId": fx["assetId"],
                                 "startFrame": int(fx.get("startFrame", 0)), "durationFrames": int(fx.get("durationFrames", 100)),
                                 **({"propertyOverrides": fx["propertyOverrides"]} if fx.get("propertyOverrides") or fx.get("overrides") else {})})
                    if fx.get("propertyOverrides") is None and fx.get("overrides"):
                        adds[-1]["propertyOverrides"] = fx["overrides"]
                cc("edit_item", {"projectId": pid, "adds": adds}, timeout_ms=180000)
                info(f"已添加 {len(adds)} 个时间线特效")
                out["timelineEffects"] = len(adds)

        if source_effects:
            tracks = list_tracks(pid)
            main = find_track(tracks, name="主画面", ttype="video") or find_track(tracks, ttype="video")
            main_items = [it for it in list_track_items(pid, main["id"]) if it["type"] == "video"] if main else []
            full_text = cc("preview_timeline", {"projectId": pid, "views": ["timeline"], "tracks": [main["id"]], "limit": 100}, parse=False) if main else ""
            full_text = full_text if isinstance(full_text, str) else "\n".join(full_text)
            adds = []
            for fx in source_effects:
                asset = fx["assetId"]
                target = fx.get("targetItemId")
                if not target and fx.get("targetFrame") is not None:
                    tf = int(fx["targetFrame"])
                    cov = [it for it in main_items if it["start"] <= tf < it["end"]]
                    if not cov:
                        raise CCError(f"targetFrame {tf} 没有落在主画面片段上")
                    target = cov[0]["id"]
                if not target:
                    raise CCError(f"源素材特效缺 targetItemId/targetFrame: {fx}")
                target10 = target[:10]
                if asset in full_text and f"on=item:{target10}" in full_text:
                    info(f"特效 {asset} 已挂在 {target10} 上，跳过重复添加")
                    continue
                adds.append({"type": "pixel-effect", "assetId": asset, "targetItemId": target10})
            if adds:
                cc("edit_item", {"projectId": pid, "adds": adds}, timeout_ms=180000)
                info(f"已挂载 {len(adds)} 个片段特效")
                out["sourceEffects"] = len(adds)
    return out


# ----------------------------------------------------------------------------- render + export
def _delete_dir_via_wmi(path: Path) -> bool:
    """Z 盘 SMB 共享直接删目录会返回成功但目录残留；改用 WMI Win32_Process 在外部起 cmd rd /s /q。"""
    inner = f'cmd.exe /c rd /s /q "{path}"'
    ps = ("Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='"
          + inner.replace("'", "''") + "'} | Out-Null")
    try:
        subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, timeout=30)
    except Exception:
        return False
    for _ in range(6):
        time.sleep(0.4)
        if not path.exists():
            return True
    return False


def clean_export_temp_dirs(folder: Path) -> list[str]:
    """清理 ChatCut 导出后留在素材文件夹里的 `.chatcut-export-*` 空临时目录。
    素材文件夹只允许保留原素材和成片；只删空目录，绝不碰任何文件。"""
    removed: list[str] = []
    try:
        if not folder.exists():
            return removed
        candidates = [p for p in folder.iterdir() if p.is_dir() and p.name.startswith(".chatcut-export-")]
    except OSError:
        return removed
    for p in candidates:
        try:
            if any(p.iterdir()):
                continue  # 非空：不碰
        except OSError:
            continue
        try:
            p.rmdir()
        except Exception:
            pass
        if p.exists():
            _delete_dir_via_wmi(p)
        if not p.exists():
            removed.append(p.name)
    return removed


def render_project(pid: str, out_path: str | None = None, verify: bool = True) -> dict:
    state = load_state(pid)
    gate = enforce_caption_gate(pid)
    info(f"字幕门禁 PASS：{gate['cardCount']} 张已逐条审校签核（revision {gate['revision']}）")
    tinfo = get_timeline_info(pid)
    timeline_id = tinfo.get("timelineId") or state.get("timelineId")
    if not timeline_id:
        raise CCError("拿不到 timelineId")
    fps = tinfo.get("fps") or state.get("fps") or 30
    out = Path(out_path) if out_path else default_out_path(pid, state)
    if out.exists():
        raise CCError(f"输出文件已存在：{out}\n为避免 ChatCut 自动加 -v2 后缀，请换一个 --out 文件名（例如 _v2.mp4）。")
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "projectId": pid, "timelineId": timeline_id, "format": "video", "resolution": "1080p",
        "videoProfile": "sdr_h264", "fps": int(fps), "codec": "h264", "outputPath": str(out),
    }
    info("提交导出（export，只调用一次）…")
    res = cc("export", payload, timeout_ms=120000)
    task_id = res.get("taskId") if isinstance(res, dict) else None
    if not task_id:
        raise CCError(f"export 未返回 taskId: {json.dumps(res, ensure_ascii=False)[:700]}")
    info(f"export taskId={task_id}; 等待渲染完成（后台，约 1–3 分钟）…")
    entry, actual = None, None
    for attempt in range(30):
        time.sleep(3)
        tp = cc("track_progress", {"projectId": pid, "target": "export", "action": "wait", "exportTaskIds": [task_id]}, timeout_ms=110000)
        entries = tp.get("entries") or []
        entry = entries[0] if entries else tp
        st = entry.get("status") if isinstance(entry, dict) else None
        p = entry.get("outputPath") if isinstance(entry, dict) else None
        info(f"导出状态: {st} (attempt {attempt + 1})")
        if isinstance(entry, dict) and entry.get("terminal"):
            if st in ("failed", "error") or entry.get("ok") is False:
                raise CCError(f"导出失败: {json.dumps(entry, ensure_ascii=False)[:800]}")
            actual = p or entry.get("savedPath") or out
            break
        if isinstance(entry, dict) and p and Path(p).exists():
            actual = p
            break
    if actual is None:
        if out.exists():
            actual = out
        else:
            raise CCError("导出等待超时，尚未发现输出文件；用 track_progress target=export 再查询同一 taskId（不要重复 export）")
    actual = Path(actual)
    state.setdefault("outputs", []).append(str(actual))
    save_state(state)
    info(f"导出完成 → {actual}")
    removed = clean_export_temp_dirs(actual.parent)
    if removed:
        info(f"已清理素材文件夹里的导出临时目录: {', '.join(removed)}（仅保留原素材与成片）")
    report = None
    if verify:
        report = verify_video(str(actual))
        info("成片校验: " + json.dumps(report, ensure_ascii=False))
        info(f"抽帧联系表: {report.get('contactSheet')}")
    return {"outputPath": str(actual), "taskId": task_id, "verify": report}


def cmd_render(args) -> int:
    render_project(args.project, args.out, verify=not args.no_verify)
    return 0


# ----------------------------------------------------------------------------- finish / run
def finish_beauty(pid: str, plan: dict) -> dict:
    """v6 固化：主画面轨所有视频片段统一写美颜（磨皮35/美白20/匀肤25/祛黑眼圈20/祛法令纹12/亮眼15）。
    plan.beauty=false 关闭；plan.beauty={"values":{...}} 局部覆盖。
    注意：ChatCut Desktop 需已打开该工程窗口（target_project openWindow:true），否则 edit_item 可能报
    invalid processing frame query；失败只 warn 不阻断 finish。"""
    beauty = plan.get("beauty")
    if beauty is False:
        info("plan beauty=false，跳过美颜")
        return {"skipped": True}
    values = dict(DEFAULT_BEAUTY_VALUES)
    if isinstance(beauty, dict):
        values.update(beauty.get("values") or {})
    tracks = list_tracks(pid)
    main = find_track(tracks, name="主画面", ttype="video") or find_track(tracks, ttype="video")
    if not main:
        warn("找不到主画面视频轨，跳过美颜")
        return {"skipped": True}
    vids = [it for it in list_track_items(pid, main["id"]) if it["type"] == "video"]
    if not vids:
        warn("主画面轨没有视频条目，跳过美颜")
        return {"skipped": True}
    updates = [{"id": it["id"], "beauty": {"enabled": True, "values": values}} for it in vids]
    try:
        cc("edit_item", {"projectId": pid, "updates": updates}, timeout_ms=120000)
        info(f"美颜已写入 {len(updates)} 个主画面片段：{values}")
        return {"videos": len(updates), "values": values}
    except CCError as exc:
        warn(f"美颜写入失败（多为工程未在 ChatCut Desktop 开窗，target_project openWindow:true 后重跑 finish 即可）：{exc}")
        return {"error": str(exc)[:300]}


def finish_project(pid: str, plan_path: str | None, no_export: bool, out_path: str | None) -> dict:
    plan = {}
    if plan_path:
        plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    state = load_state(pid)
    tinfo = get_timeline_info(pid)
    total_frames = tinfo.get("durationFrames") or 0
    fps = tinfo.get("fps") or 30
    if total_frames <= 0:
        raise CCError("时间线为空（durationFrames=0），请先 apply/apply_script")
    state["timelineId"] = tinfo.get("timelineId") or state.get("timelineId")
    state["durationFrames"] = total_frames
    state["fps"] = fps

    # 1) 轨道命名 / 角色
    tracks = list_tracks(pid)
    main = find_track(tracks, ttype="video")
    if main and main.get("name") != "主画面":
        update_track(pid, main["id"], name="主画面")
    speech = None
    for t in tracks:
        if t.get("type") == "audio" and (t.get("audioDucking") or {}).get("role") == "anchor":
            speech = t
            break
    if speech is None:
        speech = find_track(tracks, name="口播", ttype="audio") or next((t for t in tracks if t.get("type") == "audio"), None)
    speech_id = speech["id"] if speech else None
    if speech:
        update_track(pid, speech_id, name="口播", audioDucking={"role": "anchor"})
        if speech.get("name") != "口播" or (speech.get("audioDucking") or {}).get("role") != "anchor":
            info(f"口播轨命名/角色就绪: {speech_id}")
        # smooth (idempotent)
        try:
            cc("smooth_audio", {"projectId": pid, "trackIds": [speech_id]}, timeout_ms=120000)
        except Exception as exc:
            warn(f"smooth_audio 跳过: {exc}")
    state["speechTrackId"] = speech_id

    # 2) 字幕
    cap_report = finish_captions(pid, plan)

    # 3) 音频混音：先定口播增益，再加 BGM / SFX
    audio_report = finish_audio_mix(pid, plan, total_frames, speech_id, fps)

    # 4) 贴纸 / 封面 / 特效
    pack_report = finish_packaging(pid, plan, fps)

    # 5) 美颜（v6 固化默认开）
    beauty_report = finish_beauty(pid, plan)

    state["lastPlan"] = str(plan_path) if plan_path else None
    state["finish"] = {"captions": cap_report, "audio": audio_report, "packaging": pack_report,
                       "beauty": beauty_report, "durationFrames": total_frames, "fps": fps}
    save_state(state)
    result = {"projectId": pid, "timelineId": state["timelineId"], "durationFrames": total_frames,
              "captions": cap_report, "audio": audio_report, "packaging": pack_report, "beauty": beauty_report}
    if not no_export:
        result["render"] = render_project(pid, out_path, verify=True)
    else:
        info(f"未导出（--no-export）。导出前请逐条审校字幕并签核："
             f"python koubo_cut.py caption-gate --project {pid} --approve")
    return result


def cmd_finish(args) -> int:
    finish_project(args.project, args.plan, args.no_export, args.out)
    return 0


def cmd_run(args) -> int:
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    name = args.name or f"{Path(args.video).stem}_口播剪辑"
    st = prep(args.video, name=name)
    pid = st["projectId"]
    apply_edit(pid, auto_place=True, clean=True, smooth=True)
    finish_project(pid, args.plan, no_export=True, out_path=args.out)
    info("run 已完成剪辑与包装（未导出）。字幕门禁强制：请逐条审校全部字幕并运行 "
         f"caption-gate --project {pid} --approve，再 render 导出。")
    return 0


# ----------------------------------------------------------------------------- inspect / clear / verify
def cmd_inspect(args) -> int:
    pid = args.project
    tinfo = get_timeline_info(pid)
    print("timeline:", json.dumps(tinfo, ensure_ascii=False))
    tracks = list_tracks(pid)
    for t in tracks:
        its = list_track_items(pid, t["id"])
        real = [x for x in its if x["type"] not in ("gap", "audio-transition", "video-transition")]
        print(f"- {t.get('name')} [{t.get('type')}] id={t['id']} items={len(real)} role={(t.get('audioDucking') or {}).get('role')}")
    try:
        res = read_all_captions(pid)
        ct = caption_track_of(res) or {}
        es = ct.get("effectiveStyle") or {}
        print(f"captions: cards={len(res.get('cards') or [])} preset={es.get('preset')} color={es.get('color')} strokeW={es.get('strokeWidth')} shadow={es.get('textShadow')}")
    except Exception as exc:
        warn(f"读取字幕失败: {exc}")
    try:
        gs = caption_gate_status(pid)
        if gs["exists"] and not gs["stale"]:
            ap = gs["approved"] or {}
            print(f"caption-gate: APPROVED {ap.get('approvedAt')} by {ap.get('approvedBy')} rev={ap.get('revision')}")
        elif gs["exists"]:
            print("caption-gate: STALE（签核后字幕文字/样式/分色/布局有改动，需重新审校 --approve）")
        else:
            print("caption-gate: NOT APPROVED（导出前需 caption-gate --project <id> --approve）")
    except Exception as exc:
        print(f"caption-gate: unavailable ({exc})")
    return 0


def cmd_clear(args) -> int:
    pid, name = args.project, args.track
    if name in ("主画面", "口播"):
        raise CCError("拒绝清空 主画面/口播 轨；只允许清空 封面标题/贴纸包装/画面特效/背景音乐/音效")
    if not args.yes:
        raise CCError(f"将删除 {name} 轨上全部条目；确认请加 --yes")
    tracks = list_tracks(pid)
    t = find_track(tracks, name=name)
    if not t:
        warn(f"没有名为 {name} 的轨道，无需清理")
        return 0
    its = [it for it in list_track_items(pid, t["id"]) if it["type"] not in ("gap",)]
    if not its:
        info(f"{name} 轨没有条目")
        return 0
    ids = [x["id"] for x in its]
    for i in range(0, len(ids), 80):
        cc("edit_item", {"projectId": pid, "deletes": ids[i:i + 80]}, timeout_ms=120000)
    info(f"已清空 {name} 轨 {len(ids)} 个条目；重跑 finish 可重新包装")
    return 0


def cmd_verify(args) -> int:
    report = verify_video(args.file, args.sheet)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


# ----------------------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="koubo_cut.py", description="ChatCut 抖音口播爆款剪辑一键管线")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor").set_defaults(func=cmd_doctor)

    pp = sub.add_parser("prep")
    pp.add_argument("video", help="本地口播源视频路径")
    pp.add_argument("--name", help="工程名（默认 <视频名>_口播剪辑）")
    pp.add_argument("--project", help="复用已有 projectId（跳过建工程）")
    pp.add_argument("--skip-transcription", action="store_true")
    pp.set_defaults(func=cmd_prep)

    pa = sub.add_parser("apply")
    pa.add_argument("--project", required=True)
    pa.add_argument("--manual-only", action="store_true", help="timeline.md 为空时不自动全量填充，仅提交已编辑稿")
    pa.add_argument("--no-clean", action="store_true")
    pa.add_argument("--no-smooth", action="store_true")
    pa.set_defaults(func=cmd_apply)

    pf = sub.add_parser("finish")
    pf.add_argument("--project", required=True)
    pf.add_argument("--plan", help="plan JSON（封面/主持人分色/贴纸/音效/BGM 参数）")
    pf.add_argument("--no-export", action="store_true", help="只做包装与字幕，不提交导出")
    pf.add_argument("--out", help="导出 mp4 路径（默认与源视频同目录：<源文件名>_口播爆款.mp4）")
    pf.set_defaults(func=cmd_finish)

    pr = sub.add_parser("render")
    pr.add_argument("--project", required=True)
    pr.add_argument("--out", help="导出 mp4 路径（默认与源视频同目录：<源文件名>_口播爆款.mp4）")
    pr.add_argument("--no-verify", action="store_true")
    pr.set_defaults(func=cmd_render)

    pg = sub.add_parser("caption-gate", help="字幕审校门禁：逐条校对/自动检查；--approve 签核后才允许导出")
    pg.add_argument("--project", required=True)
    pg.add_argument("--approve", action="store_true", help="人工/助手已逐条审校全部字幕卡后签核")
    pg.add_argument("--note", default="", help="审校备注（可选）")
    pg.add_argument("--reviewer", default="assistant", help="签核人（默认 assistant）")
    pg.set_defaults(func=cmd_caption_gate)

    pru = sub.add_parser("run")
    pru.add_argument("video")
    pru.add_argument("--name")
    pru.add_argument("--plan", required=True)
    pru.add_argument("--out", help="导出 mp4 路径（默认与源视频同目录：<源文件名>_口播爆款.mp4）")
    pru.set_defaults(func=cmd_run)

    pi = sub.add_parser("inspect")
    pi.add_argument("--project", required=True)
    pi.set_defaults(func=cmd_inspect)

    pc = sub.add_parser("clear")
    pc.add_argument("--project", required=True)
    pc.add_argument("--track", required=True, choices=["贴纸包装", "封面标题", "画面特效", "背景音乐", "音效"])
    pc.add_argument("--yes", action="store_true")
    pc.set_defaults(func=cmd_clear)

    pv = sub.add_parser("verify")
    pv.add_argument("--file", required=True)
    pv.add_argument("--sheet")
    pv.set_defaults(func=cmd_verify)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except CCError as exc:
        print(f"[koubo][ERROR] {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())