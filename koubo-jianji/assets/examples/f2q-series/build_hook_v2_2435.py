# -*- coding: utf-8 -*-
"""IMG_2435 v2 开头实拍钩子：透明 MG，顶部压暗 + 白/黄大字钩子，不遮脸，约 2.27s 淡出。"""
import base64
import os

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_BLACK_SRC = r"D:\@kaifa\ChatCut\.agent\zhineng_2435\fonts\_NotoSansSC-Black-doc-static.ttf"
FONT_MED_SRC = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
OUT_HTML = os.path.join(BASE, "mg_hook_v2_2435.html")

ALL_TEXT = "F2Q · 清仓样车有磕碰？先查三样 Clearance cars: any damage? 0123456789 /-"

from fontTools import subset
from fontTools.ttLib import TTFont


def subset_b64(src, text):
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.notdef_outline = True
    opts.recalc_bounds = True
    opts.recalc_timestamp = False
    font = TTFont(src)
    s = subset.Subsetter(options=opts)
    s.populate(text="".join(sorted(set(text))))
    s.subset(font)
    from io import BytesIO
    buf = BytesIO()
    font.save(buf)
    font.close()
    return base64.b64encode(buf.getvalue()).decode("ascii")


b64_black = subset_b64(FONT_BLACK_SRC, ALL_TEXT)
b64_med = subset_b64(FONT_MED_SRC, ALL_TEXT)

HTML = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body { margin: 0; padding: 0; width: 1080px; height: 1920px; overflow: hidden; background: transparent; }
</style>
</head>
<body>
<script type="module">
export default function mount({ root }) {
  const DURATION = 2.2666667; // 68f
  const FPS = 30;
  const FONT_BLACK = "__FONT_BLACK__";
  const FONT_MED = "__FONT_MED__";

  if (!document.getElementById("hkFonts")) {
    const st = document.createElement("style");
    st.id = "hkFonts";
    st.textContent = `
      @font-face { font-family: "HkBlack"; src: url(data:font/ttf;base64,${FONT_BLACK}) format("truetype"); font-weight: 900; font-style: normal; }
      @font-face { font-family: "HkMed"; src: url(data:font/ttf;base64,${FONT_MED}) format("truetype"); font-weight: 500; font-style: normal; }
    `;
    document.head.appendChild(st);
  }
  if (!document.getElementById("hkCss")) {
    const st = document.createElement("style");
    st.id = "hkCss";
    st.textContent = `
      .hk-stage { position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; background:transparent; pointer-events:none; }
      .hk-scrim { position:absolute; left:0; top:0; width:1080px; height:560px; opacity:0;
        background:
          radial-gradient(ellipse 760px 360px at 22% 4%, rgba(3,5,7,.86) 0%, rgba(3,5,7,.64) 48%, rgba(3,5,7,0) 100%),
          linear-gradient(to bottom, rgba(3,5,7,.78) 0%, rgba(3,5,7,.46) 52%, rgba(3,5,7,0) 100%); }
      .hk-lock { position:absolute; left:0; top:0; width:1080px; height:480px; will-change:transform; }
      .hk-kick { position:absolute; left:88px; top:116px; display:flex; align-items:center; gap:14px;
        font-family:"HkMed","Noto Sans SC",sans-serif; font-weight:500; font-size:30px; line-height:1;
        letter-spacing:6px; color:#FFE61A; opacity:0; will-change:transform,opacity;
        text-shadow:0 2px 10px rgba(0,0,0,.75); }
      .hk-kbar { display:inline-block; width:38px; height:2px; background:#FFE61A; border-radius:2px; box-shadow:0 1px 6px rgba(0,0,0,.5); }
      .hk-l1 { position:absolute; left:84px; top:170px; font-family:"HkBlack","Noto Sans SC",sans-serif; font-weight:900;
        font-size:68px; line-height:1; color:#FFFFFF; letter-spacing:2px; white-space:nowrap;
        opacity:0; transform-origin:0% 58%; will-change:transform,opacity;
        text-shadow:0 4px 18px rgba(0,0,0,.82), 0 1px 3px rgba(0,0,0,.65); }
      .hk-l2 { position:absolute; left:80px; top:258px; font-family:"HkBlack","Noto Sans SC",sans-serif; font-weight:900;
        font-size:122px; line-height:1; color:#FFE61A; letter-spacing:3px; white-space:nowrap;
        opacity:0; transform-origin:0% 58%; will-change:transform,opacity;
        text-shadow:0 5px 22px rgba(0,0,0,.85), 0 2px 4px rgba(0,0,0,.65); }
      .hk-rule { position:absolute; left:88px; top:404px; height:3px; width:0;
        background:linear-gradient(90deg, #FFE61A 0%, rgba(255,230,26,.55) 62%, rgba(255,230,26,0) 100%);
        opacity:0; }
    `;
    document.head.appendChild(st);
  }

  root.innerHTML = `
    <div class="hk-stage">
      <div class="hk-scrim" id="hkScrim"></div>
      <div class="hk-lock" id="hkLock">
        <div class="hk-kick" id="hkKick"><span class="hk-kbar"></span>F2Q · 清仓样车</div>
        <div class="hk-l1" id="hkL1">清仓样车有磕碰？</div>
        <div class="hk-l2" id="hkL2">先查三样</div>
        <div class="hk-rule" id="hkRule"></div>
      </div>
    </div>`;

  const scrim = root.querySelector("#hkScrim");
  const lock = root.querySelector("#hkLock");
  const kick = root.querySelector("#hkKick");
  const l1 = root.querySelector("#hkL1");
  const l2 = root.querySelector("#hkL2");
  const rule = root.querySelector("#hkRule");

  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  const seg = (t, a, b) => clamp01((t - a) / (b - a));
  const easeOutQuart = (p) => 1 - Math.pow(1 - p, 4);
  const easeOutCubic = (p) => 1 - Math.pow(1 - p, 3);
  const easeInCubic = (p) => p * p * p;

  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const exitP = easeInCubic(seg(t, DURATION - 0.30, DURATION));

    scrim.style.opacity = String(clamp01(seg(t, 0.0, 0.10)) * (1 - exitP));
    lock.style.transform = `translateY(${(-8 * exitP).toFixed(2)}px)`;

    const pk = easeOutQuart(seg(t, 0.0, 0.22));
    kick.style.opacity = String(clamp01(seg(t, 0.0, 0.10)) * (1 - exitP));
    kick.style.transform = `translateX(${((1 - pk) * -18).toFixed(2)}px)`;

    const p1 = easeOutQuart(seg(t, 0.02, 0.30));
    l1.style.opacity = String(clamp01(seg(t, 0.02, 0.10)) * (1 - exitP));
    l1.style.transform = `translateY(${((1 - p1) * 26).toFixed(2)}px) scale(${(1.08 - 0.08 * p1).toFixed(4)})`;

    const p2 = easeOutQuart(seg(t, 0.06, 0.42));
    l2.style.opacity = String(clamp01(seg(t, 0.06, 0.14)) * (1 - exitP));
    l2.style.transform = `translateY(${((1 - p2) * 22).toFixed(2)}px) scale(${(1.28 - 0.28 * p2).toFixed(4)})`;

    const rp = easeOutQuart(seg(t, 0.28, 0.60));
    rule.style.width = `${(430 * rp).toFixed(1)}px`;
    rule.style.opacity = String(0.95 * (1 - exitP));
  }

  render({ timeSeconds: 0 });
  return { update() {}, render, dispose() {} };
}
</script>
</body>
</html>
""".replace("__FONT_BLACK__", b64_black).replace("__FONT_MED__", b64_med)

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(HTML)
print("wrote", OUT_HTML, os.path.getsize(OUT_HTML))