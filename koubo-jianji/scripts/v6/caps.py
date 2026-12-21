import sys, json, time, os
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import koubo_cut as k

def cards_of(pid):
    res = k.read_all_captions(pid)
    return res

def show(pid):
    res = cards_of(pid)
    cards = res.get("cards") or []
    tr = k.caption_track_of(res) or {}
    es = tr.get("effectiveStyle") or {}
    print(f"rev={res.get('revision')} cards={len(cards)} track={tr.get('id')} preset={es.get('preset')} font={es.get('fontFamily')}/{es.get('fontWeight')}/{es.get('fontSize')} color={es.get('color')} strokeW={es.get('strokeWidth')} shadow={es.get('textShadow')}")
    for i, c in enumerate(cards, 1):
        s = (c.get("start") or 0) / 1e6
        e = (c.get("end") or 0) / 1e6
        spans = ""
        if c.get("textStyleRanges"):
            spans = " | spans=" + ",".join(f"{r.get('selectedText')}@{r.get('style',{}).get('color')}x{r.get('style',{}).get('fontSizeScale')}" for r in c["textStyleRanges"])
        print(f"{i:2d} [{s:6.2f},{e:6.2f}] {c.get('text')}{spans}")
    return res

def batch(pid, edits):
    res = cards_of(pid)
    rev = res.get("revision")
    payload = {"projectId": pid, "action": "batch", "revision": rev, "edits": edits}
    out = k.cc("edit_captions", payload, timeout_ms=180000)
    print("batch ok:", json.dumps(out, ensure_ascii=False)[:400])

def spans(pid, spec):
    """spec: list of {index, spans:[{text, style}]}"""
    res = cards_of(pid)
    cards = res.get("cards") or []
    for item in spec:
        idx = item["index"]
        c = cards[idx - 1]
        payload = {"projectId": pid, "action": "set_card_span_style", "cardId": c["id"], "spans": item["spans"]}
        out = k.cc("edit_captions", payload, timeout_ms=120000)
        print(f"span card{idx} '{c.get('text')}' -> {item['spans'][0]['text']} : {json.dumps(out, ensure_ascii=False)[:160]}")

def plan(pid, plan_items):
    """plan_items: [{"from":[1], "text":"..."}] ; from = 1-based raw card indices merged into one card."""
    res = cards_of(pid)
    cards = res.get("cards") or []
    edits = []
    used = []
    for pi in plan_items:
        idxs = pi["from"]
        used.extend(idxs)
        ids = [cards[i - 1]["id"] for i in idxs]
        if len(idxs) > 1:
            edits.append({"action": "merge_cards", "cardIds": ids})
        combined = "".join(cards[i - 1].get("text") or "" for i in idxs)
        if pi.get("text") is not None and pi["text"] != combined:
            edits.append({"action": "set_card_text", "cardId": ids[0], "text": pi["text"]})
    if sorted(used) != list(range(1, len(cards) + 1)):
        print("WARN: coverage mismatch, used=", sorted(used), "cards=", len(cards))
    print(f"plan: {len(plan_items)} final cards from {len(cards)} raw; {len(edits)} batch edits")
    batch(pid, edits)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "list":
        show(sys.argv[2])
    elif cmd == "plan":
        items = json.load(open(sys.argv[3], encoding="utf-8"))
        plan(sys.argv[2], items)
    elif cmd == "batch":
        edits = json.load(open(sys.argv[3], encoding="utf-8"))
        batch(sys.argv[2], edits)
        show(sys.argv[2])
    elif cmd == "spans":
        spec = json.load(open(sys.argv[3], encoding="utf-8"))
        spans(sys.argv[2], spec)
        show(sys.argv[2])