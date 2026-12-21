# -*- coding: utf-8 -*-
"""30~33 包装工具：换明快封面 / 美颜 / BGM 副歌 / 加纯图形贴纸 / 改贴纸位置 / 字幕重点词高亮。"""
import sys, json, os, glob, re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
SKILL_DIR = Path(__file__).resolve().parents[2]          # v6/ops.py -> 技能根目录
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import koubo_cut as k

ROOT = str(k.ROOT)                                       # 跟 koubo_cut 同一套根目录解析（CHATCUT_OUT_ROOT 可覆盖）
A = os.path.join(ROOT, ".agent")
MG = str(SKILL_DIR / "assets" / "mg" / "v6")             # 纯图形贴纸/明快封面 HTML 都在技能里
MG29 = MG
COVER_HTML = os.path.join(MG, "v4_cover_title.html")


def tl_path(pid):
    st = json.load(open(os.path.join(A, "koubo-states", pid + ".json"), encoding="utf-8"))
    return os.path.join(ROOT, pid, "project.chatcutproject", "timelines", st["timelineId"] + ".json"), st


def tl(pid):
    p, st = tl_path(pid)
    return json.load(open(p, encoding="utf-8")), st


def short(i):
    return i[:10]


def cmd_info(pid):
    j, st = tl(pid)
    print("pid", pid, "frames", j.get("durationFrames"))
    print("tracks:")
    for t in j.get("tracks", []):
        print("  ", short(t["id"]), t["type"], t.get("name"))
    print("video:", [(short(v["id"]), v["startFrame"], v["durationFrames"], v.get("appearance", {}).get("beauty", {}).get("enabled")) for v in j.get("videoItems", [])])
    print("mg:")
    for m in j.get("motionGraphicItems", []):
        tr = m.get("transform", {})
        print("  ", short(m["id"]), "start", m["startFrame"], "dur", m["durationFrames"], "asset", m["assetId"][:8], "tr", short(m["trackId"]), "box", tr.get("left"), tr.get("top"), tr.get("width"), tr.get("height"), "props", json.dumps(m.get("propertyOverrides"), ensure_ascii=False)[:120] if m.get("propertyOverrides") else "")
    print("audio:")
    for a in j.get("audioItems", []):
        print("  ", short(a["id"]), "start", a["startFrame"], "dur", a["durationFrames"], "srcIn", round(a.get("sourceIn", 0) / 1000, 1), "ms vol", a.get("volume", {}).get("level"), "tr", short(a["trackId"]))
    print("effects:", [(short(e.get("id", "")), e.get("assetId"), e.get("startFrame"), e.get("durationFrames")) for e in j.get("pixelEffectItems", [])])


def push_mg(pid, file_path, name, w, h, dur_frames, fps=30, props=None):
    payload = {"projectId": pid, "filePath": file_path, "type": "motion-graphic", "name": name,
               "width": w, "height": h, "duration": int(round(dur_frames / float(fps) * 1_000_000))}
    if props:
        payload["properties"] = props
    res = k.cc("push_asset", payload, timeout_ms=240000)
    aid = res.get("assetId")
    if not aid:
        cands = res.get("results") or res.get("assets") or []
        if cands and isinstance(cands, list):
            aid = cands[0].get("assetId") or cands[0].get("id")
    if not aid:
        raise RuntimeError("push_asset 无 assetId: " + json.dumps(res, ensure_ascii=False)[:500])
    return aid


def cmd_cover(pid, kicker, line1, line2):
    props = [
        {"label": "角标文字", "defaultValue": kicker, "type": "text", "key": "kicker"},
        {"label": "标题第一行", "defaultValue": line1, "type": "text", "key": "line1"},
        {"label": "标题第二行", "defaultValue": line2, "type": "text", "key": "line2"},
        {"label": "标题字体", "defaultValue": "Xinqingnian Ti", "type": "font", "key": "titleFont"},
    ]
    j, _ = tl(pid)
    cover = [m for m in j["motionGraphicItems"] if m["startFrame"] == 0 and m["durationFrames"] == 120][0]
    aid = push_mg(pid, COVER_HTML, "封面标题_明快", 1080, 1920, 120, props=props)
    out = k.cc("edit_item", {"projectId": pid, "updates": [{"id": cover["id"], "assetId": aid}]}, timeout_ms=120000)
    print("cover swapped", short(cover["id"]), "->", aid[:8], json.dumps(out, ensure_ascii=False)[:200])


def cmd_beauty(pid):
    j, _ = tl(pid)
    v = j["videoItems"][0]
    upd = {"id": v["id"], "beauty": {"enabled": True, "values": {"磨皮": 35, "美白": 20, "匀肤": 25, "祛黑眼圈": 20, "祛法令纹": 12, "亮眼": 15}}}
    out = k.cc("edit_item", {"projectId": pid, "updates": [upd]}, timeout_ms=120000)
    print("beauty", short(v["id"]), json.dumps(out, ensure_ascii=False)[:300])


def cmd_bgmsrc(pid, micros=32500000):
    j, _ = tl(pid)
    bgm = [a for a in j["audioItems"] if a["durationFrames"] >= 300 and a["durationFrames"] == j["durationFrames"] and a["trackId"] != j["videoItems"][0]["trackId"]]
    # BGM: the audio item whose track name is 背景音乐
    bt = [t["id"] for t in j["tracks"] if t.get("name") == "背景音乐"][0]
    bgm = [a for a in j["audioItems"] if a["trackId"] == bt][0]
    old = bgm.get("sourceIn")
    out = k.cc("edit_item", {"projectId": pid, "updates": [{"id": bgm["id"], "sourceIn": int(micros)}]}, timeout_ms=120000)
    print("bgm", short(bgm["id"]), "sourceIn", old, "->", micros, json.dumps(out, ensure_ascii=False)[:200])


def cmd_stickers(pid, specfile):
    j, _ = tl(pid)
    st_track = [t["id"] for t in j["tracks"] if t.get("name") == "贴纸包装"][0]
    spec = json.load(open(specfile, encoding="utf-8"))
    adds = []
    log = []
    for s in spec:
        fp = s["file"] if os.path.isabs(s["file"]) else os.path.join(MG, s["file"])
        if not os.path.exists(fp):
            fp = os.path.join(MG29, os.path.basename(s["file"]))
        aid = push_mg(pid, fp, s["name"], s["cw"], s["ch"], s["durationFrames"])
        adds.append({"type": "motion-graphic", "trackId": st_track, "assetId": aid, "startFrame": int(s["startFrame"]),
                     "durationFrames": int(s["durationFrames"]), "left": int(s["left"]), "top": int(s["top"]),
                     "width": int(s["width"]), "height": int(s["height"])})
        log.append({"name": s["name"], "assetId": aid, "startFrame": s["startFrame"], "left": s["left"], "top": s["top"], "width": s["width"], "height": s["height"], "durationFrames": s["durationFrames"]})
    out = k.cc("edit_item", {"projectId": pid, "adds": adds}, timeout_ms=300000)
    print("added", len(adds), "stickers:", json.dumps(out, ensure_ascii=False)[:300])
    os.makedirs(os.path.join(A, "v30_33"), exist_ok=True)
    json.dump(log, open(os.path.join(A, "v30_33", "added_" + pid[:8] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def cmd_updates(pid, jf):
    body = json.load(open(jf, encoding="utf-8"))
    body["projectId"] = pid
    out = k.cc("edit_item", body, timeout_ms=120000)
    print("updates ok:", json.dumps(out, ensure_ascii=False)[:300])


def cmd_cover_track(pid):
    """把封面标题 MG 从 贴纸包装 轨挪到独立的 封面标题 轨，腾出 0-120f 给早段贴纸。"""
    j, _ = tl(pid)
    cover = [m for m in j["motionGraphicItems"] if m["startFrame"] == 0 and m["durationFrames"] == 120 and m.get("trackId") != "x"][0]
    trk = [t for t in j.get("tracks", []) if t.get("name") == "封面标题"]
    if trk:
        tid = trk[0]["id"]
    else:
        out = k.cc("edit_track", {"projectId": pid, "action": "create", "type": "video", "name": "封面标题"}, timeout_ms=60000)
        print("create track:", json.dumps(out, ensure_ascii=False)[:500])
        tid = out.get("trackId") or (out.get("track") or {}).get("id") or out.get("id")
        if not tid:
            j2, _ = tl(pid)
            trk = [t for t in j2.get("tracks", []) if t.get("name") == "封面标题"]
            tid = trk[0]["id"] if trk else None
    if not tid:
        raise RuntimeError("找不到封面标题轨道")
    out = k.cc("edit_item", {"projectId": pid, "updates": [{"id": cover["id"], "trackId": tid}]}, timeout_ms=120000)
    print("moved cover", short(cover["id"]), "->", tid, json.dumps(out, ensure_ascii=False)[:200])


def cmd_inspect(pid, module="beauty"):
    j, _ = tl(pid)
    v = j["videoItems"][0]
    out = k.cc("inspect_item", {"projectId": pid, "itemId": v["id"], "module": module, "includeInlineData": False}, timeout_ms=120000)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "inspect":
        cmd_inspect(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "beauty")
    if cmd == "info":
        cmd_info(sys.argv[2])
    elif cmd == "cover":
        cmd_cover(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif cmd == "beauty":
        cmd_beauty(sys.argv[2])
    elif cmd == "bgmsrc":
        cmd_bgmsrc(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 32500000)
    elif cmd == "stickers":
        cmd_stickers(sys.argv[2], sys.argv[3])
    elif cmd == "updates":
        cmd_updates(sys.argv[2], sys.argv[3])
    elif cmd == "covertrack":
        cmd_cover_track(sys.argv[2])