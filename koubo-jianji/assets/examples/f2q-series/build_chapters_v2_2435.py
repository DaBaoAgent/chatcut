# -*- coding: utf-8 -*-
"""IMG_2435 v2：章节角标 + 手绘圈注 + 结尾黑底波点品牌结束卡（全屏动效，替代定格帧）。
- 0-72f 开头实拍由独立 hook MG 承担，本层在 0-72f 不显示角标；
- 72-160f 清仓样车；160-465f 三段章节；465-522f 3点复盘；522-590f 黑底波点结束卡（关注佳康顺）。
"""
import base64
import math
import os

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_BLACK_SRC = r"D:\@kaifa\ChatCut\.agent\zhineng_2435\fonts\_NotoSansSC-Black-doc-static.ttf"
FONT_MED_SRC = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
OUT_HTML = os.path.join(BASE, "mg_chapters_v2_2435.html")

ALL_TEXT = ("0123456789清仓样车磕碰车单放检查三样没问题才卖关注佳康顺选车不踩坑先点都放心"
            "·-/. F2QVOLWEKANUDGJYHIBXSCMRTPABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")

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


def ring_path(cx, cy, rx, ry):
    n = 8
    a0 = -2.35
    mods = [1.0, 1.02, 0.985, 1.015, 1.005, 0.99, 1.02, 0.995]
    pts = []
    for i in range(n):
        ang = a0 + i * 2 * math.pi / n
        r = mods[i]
        pts.append((cx + rx * r * math.cos(ang), cy + ry * r * math.sin(ang)))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


RING = {"cx": 618, "cy": 934, "rx": 134, "ry": 102, "start": 316, "end": 343}
RING_D = ring_path(RING["cx"], RING["cy"], RING["rx"], RING["ry"])
RING_START = RING["start"]
RING_END = RING["end"]
RING_DRAW = RING_START + 15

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
  const DURATION = 19.6667;
  const FPS = 30;
  const FONT_BLACK = "__FONT_BLACK__";
  const FONT_MED = "__FONT_MED__";

  if (!document.getElementById("chFonts")) {
    const st = document.createElement("style");
    st.id = "chFonts";
    st.textContent = `
      @font-face { font-family: "ChBlack"; src: url(data:font/ttf;base64,${FONT_BLACK}) format("truetype"); font-weight: 900; font-style: normal; }
      @font-face { font-family: "ChMed"; src: url(data:font/ttf;base64,${FONT_MED}) format("truetype"); font-weight: 500; font-style: normal; }
    `;
    document.head.appendChild(st);
  }
  if (!document.getElementById("chCss")) {
    const st = document.createElement("style");
    st.id = "chCss";
    st.textContent = `
      .ch-stage { position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; background:transparent; pointer-events:none; }
      .ch-scrim { position:absolute; left:0; top:0; width:1080px; height:560px; opacity:0;
        background:
          radial-gradient(ellipse 820px 400px at 0% 4%, rgba(0,0,0,.82) 0%, rgba(0,0,0,.58) 46%, rgba(0,0,0,0) 100%),
          linear-gradient(to bottom, rgba(0,0,0,.40) 0%, rgba(0,0,0,.18) 55%, rgba(0,0,0,0) 100%); }
      .ch-rail { position:absolute; left:58px; top:222px; opacity:0; will-change:transform, opacity; }
      .ch-top { display:flex; align-items:center; gap:16px; }
      .ch-num { font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900; font-size:46px; line-height:1; color:#FFE61A;
        letter-spacing:1px; text-shadow:0 3px 12px rgba(0,0,0,.80); }
      .ch-line { width:52px; height:2px; background:rgba(255,255,255,.82); box-shadow:0 1px 5px rgba(0,0,0,.55); }
      .ch-lab { font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900; font-size:46px; line-height:1; color:#FFFFFF;
        letter-spacing:4px; text-shadow:0 3px 12px rgba(0,0,0,.82), 0 1px 2px rgba(0,0,0,.75); }
      .ch-en { margin-top:10px; font-family:"ChMed","Noto Sans SC",sans-serif; font-weight:500; font-size:18px; line-height:1;
        color:rgba(255,255,255,.85); letter-spacing:5px; text-shadow:0 2px 8px rgba(0,0,0,.80); }
      .ch-prog { position:relative; margin-top:16px; width:220px; height:2px; background:rgba(255,255,255,.22); overflow:hidden; }
      .ch-prog > i { position:absolute; left:0; top:0; height:100%; width:0%; background:#FFE61A; }
      .ch-rail.intro .ch-num { display:none; }
      .ch-rail.intro .ch-line { width:32px; background:#FFE61A; }
      .ch-rail.intro .ch-lab { font-size:44px; }
      .ch-rail.intro .ch-en { font-size:18px; letter-spacing:5px; }
      .ch-recap { position:absolute; left:58px; top:222px; opacity:0; will-change:transform, opacity; }
      .rc-head { font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900; font-size:46px; line-height:1; color:#FFFFFF;
        letter-spacing:4px; text-shadow:0 3px 12px rgba(0,0,0,.82), 0 1px 2px rgba(0,0,0,.75); }
      .rc-head b { font-weight:900; color:#FFE61A; font-size:54px; margin-right:10px; }
      .rc-row { margin-top:18px; display:flex; align-items:baseline; gap:26px; white-space:nowrap; }
      .rc-item { font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900; font-size:31px; color:rgba(255,255,255,.95);
        letter-spacing:2px; opacity:0; will-change:transform, opacity; text-shadow:0 3px 10px rgba(0,0,0,.85), 0 1px 2px rgba(0,0,0,.75); }
      .rc-item i { font-style:normal; color:#FFE61A; font-size:21px; margin-right:6px; letter-spacing:1px; }
      .rc-item .tick { width:25px; height:25px; margin-left:9px; vertical-align:-1px; opacity:0;
        transform:scale(.35) rotate(-12deg); transform-origin:center; filter:drop-shadow(0 2px 4px rgba(0,0,0,.60)); }
      .rc-item .tick path { fill:none; stroke:#FFE61A; stroke-width:4.8; stroke-linecap:round; stroke-linejoin:round; }
      .ch-ring { position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:visible; opacity:0;
        filter:drop-shadow(0 3px 6px rgba(0,0,0,.62)); }
      .ch-ring path { fill:none; stroke-linecap:round; stroke-linejoin:round; }
      .ch-ring .sh { stroke:rgba(0,0,0,.42); stroke-width:11px; }
      .ch-ring .fg { stroke:#FFFDF4; stroke-width:6.5px; }

      /* 结尾黑底波点品牌结束卡 */
      .ch-endcard { position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; background:#050607; display:none; }
      .ec-bg { position:absolute; left:0; top:0; width:1080px; height:1920px; transform-origin:54% 46%; will-change:transform; }
      .ec-glow { position:absolute; right:-300px; top:-220px; width:1180px; height:1360px; border-radius:50%;
        background: radial-gradient(closest-side, rgba(255,214,120,.24), rgba(230,178,74,.14) 40%, rgba(62,176,156,.065) 66%, rgba(0,0,0,0) 100%);
        filter:blur(14px); will-change:transform, opacity; }
      .ec-vignette { position:absolute; left:0; top:0; width:1080px; height:1920px;
        background: linear-gradient(90deg, rgba(5,6,7,.58) 0%, rgba(5,6,7,.36) 44%, rgba(5,6,7,0) 72%),
                    linear-gradient(to bottom, rgba(5,6,7,.25) 0%, rgba(5,6,7,0) 24%, rgba(5,6,7,0) 78%, rgba(5,6,7,.35) 100%); }
      .ec-inner { position:absolute; left:0; top:0; width:1080px; height:1920px; }
      .ec-kick { position:absolute; left:88px; top:772px; display:flex; align-items:center; gap:16px;
        font-family:"ChMed","Noto Sans SC",sans-serif; font-weight:500; font-size:36px; line-height:1;
        letter-spacing:5px; color:#FFE61A; opacity:0; will-change:transform,opacity;
        text-shadow:0 2px 10px rgba(0,0,0,.65); }
      .ec-kbar { display:inline-block; width:42px; height:2px; background:#FFE61A; border-radius:2px; }
      .ec-cta { position:absolute; left:80px; top:836px; font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900;
        font-size:156px; line-height:1; color:#FFFFFF; letter-spacing:4px; white-space:nowrap;
        opacity:0; transform-origin:0% 58%; will-change:transform,opacity;
        text-shadow:0 7px 28px rgba(0,0,0,.62), 0 2px 4px rgba(0,0,0,.45); }
      .ec-sub { position:absolute; left:84px; top:1026px; font-family:"ChBlack","Noto Sans SC",sans-serif; font-weight:900;
        font-size:90px; line-height:1; color:#FFE61A; letter-spacing:2px; white-space:nowrap;
        opacity:0; will-change:transform,opacity; text-shadow:0 5px 20px rgba(0,0,0,.55); }
      .ec-rule { position:absolute; left:88px; top:1164px; height:3px; width:0;
        background:linear-gradient(90deg, #FFE61A 0%, rgba(255,230,26,.58) 60%, rgba(255,230,26,0) 100%); opacity:.95; }
      .ec-en { position:absolute; left:90px; top:1198px; font-family:"ChMed","Noto Sans SC",sans-serif; font-weight:500;
        font-size:27px; line-height:1; letter-spacing:5px; color:rgba(255,255,255,.78); white-space:nowrap;
        opacity:0; will-change:transform,opacity; }
      .ec-list { position:absolute; left:88px; top:1512px; display:flex; align-items:center; gap:18px; white-space:nowrap; }
      .ec-item { display:flex; align-items:center; gap:10px; font-family:"ChMed","Noto Sans SC",sans-serif; font-weight:500;
        font-size:36px; line-height:1; letter-spacing:2px; color:rgba(255,255,255,.88); opacity:0; will-change:transform,opacity; }
      .ec-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#FFE61A; box-shadow:0 0 10px rgba(255,230,26,.55); }
      .ec-sep { font-family:"ChMed","Noto Sans SC",sans-serif; font-size:28px; color:rgba(255,230,26,.55); opacity:0; }
    `;
    document.head.appendChild(st);
  }

  root.innerHTML = `
    <div class="ch-stage">
      <div class="ch-scrim" id="chScrim"></div>
      <div class="ch-rail" id="chRail">
        <div class="ch-top"><span class="ch-num" id="chNum">01</span><span class="ch-line"></span><span class="ch-lab" id="chLab">轮胎</span></div>
        <div class="ch-en" id="chEn">TIRE</div>
        <div class="ch-prog"><i id="chProg"></i></div>
      </div>
      <div class="ch-recap" id="chRecap">
        <div class="rc-head"><b>3</b>点都放心</div>
        <div class="rc-row">
          <span class="rc-item"><i>01</i>磕碰车单放<svg class="tick" viewBox="0 0 24 24"><path d="M4 12.8 L9.6 18.2 L20 5.8"/></svg></span>
          <span class="rc-item"><i>02</i>检查三样<svg class="tick" viewBox="0 0 24 24"><path d="M4 12.8 L9.6 18.2 L20 5.8"/></svg></span>
          <span class="rc-item"><i>03</i>没问题才卖<svg class="tick" viewBox="0 0 24 24"><path d="M4 12.8 L9.6 18.2 L20 5.8"/></svg></span>
        </div>
      </div>
      <svg class="ch-ring" id="chRing" viewBox="0 0 1080 1920">
        <path class="sh" id="ringSh" d="__RING_D__"/>
        <path class="fg" id="ringFg" d="__RING_D__"/>
      </svg>
      <div class="ch-endcard" id="chEnd">
        <canvas class="ec-bg" id="ecBg" width="1080" height="1920"></canvas>
        <div class="ec-glow" id="ecGlow"></div>
        <div class="ec-vignette"></div>
        <div class="ec-inner">
          <div class="ec-kick" id="ecKick"><span class="ec-kbar"></span>清仓样车 · 先查三样</div>
          <div class="ec-cta" id="ecCta">关注佳康顺</div>
          <div class="ec-sub" id="ecSub">F2Q · 选车不踩坑</div>
          <div class="ec-rule" id="ecRule"></div>
          <div class="ec-en" id="ecEn">FOLLOW JIAKANGSHUN · F2Q BUYING GUIDE</div>
          <div class="ec-list" id="ecList">
            <span class="ec-item"><span class="ec-dot"></span>磕碰车单放</span>
            <span class="ec-sep">/</span>
            <span class="ec-item"><span class="ec-dot"></span>检查三样</span>
            <span class="ec-sep">/</span>
            <span class="ec-item"><span class="ec-dot"></span>没问题才卖</span>
          </div>
        </div>
      </div>
    </div>`;

  const scrim = root.querySelector("#chScrim");
  const rail = root.querySelector("#chRail");
  const num = root.querySelector("#chNum");
  const lab = root.querySelector("#chLab");
  const en = root.querySelector("#chEn");
  const prog = root.querySelector("#chProg");
  const recap = root.querySelector("#chRecap");
  const rcItems = Array.from(root.querySelectorAll(".rc-item"));
  const ring = root.querySelector("#chRing");
  const ringSh = root.querySelector("#ringSh");
  const ringFg = root.querySelector("#ringFg");

  const endRoot = root.querySelector("#chEnd");
  const ecBg = root.querySelector("#ecBg");
  const ecGlow = root.querySelector("#ecGlow");
  const ecKick = root.querySelector("#ecKick");
  const ecCta = root.querySelector("#ecCta");
  const ecSub = root.querySelector("#ecSub");
  const ecRule = root.querySelector("#ecRule");
  const ecEn = root.querySelector("#ecEn");
  const ecItems = Array.from(root.querySelectorAll(".ec-item"));
  const ecSeps = Array.from(root.querySelectorAll(".ec-sep"));

  // 结尾波点：黑底 + 暖色/金色/青绿半调渐变，右侧亮左侧压暗保证文字可读
  function drawEndDots() {
    if (!ecBg || !ecBg.getContext) return;
    const ctx = ecBg.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, 1080, 1920);
    ctx.fillStyle = "#050607";
    ctx.fillRect(0, 0, 1080, 1920);
    const mix = (a, b, t) => a + (b - a) * t;
    const palette = (x) => {
      const warm = [255, 208, 198], gold = [230, 178, 74], teal = [62, 176, 156];
      if (x <= 520) {
        const t = Math.max(0, Math.min(1, x / 520));
        return [mix(warm[0], gold[0], t), mix(warm[1], gold[1], t), mix(warm[2], gold[2], t)];
      }
      const t = Math.max(0, Math.min(1, (x - 520) / 520));
      return [mix(gold[0], teal[0], t), mix(gold[1], teal[1], t), mix(gold[2], teal[2], t)];
    };
    const step = 66;
    let idx = 0;
    for (let row = 0; row < 30; row++) {
      for (let col = 0; col < 17; col++) {
        const x = 22 + col * step;
        const y = 26 + row * step;
        const g1 = Math.exp(-(((x - 780) * (x - 780) + (y - 360) * (y - 360)) / (2 * 370 * 370)));
        const g2 = Math.exp(-(((x - 980) * (x - 980) + (y - 860) * (y - 860)) / (2 * 330 * 330)));
        const g3 = Math.exp(-(((x - 900) * (x - 900) + (y - 1520) * (y - 1520)) / (2 * 320 * 320)));
        let lit = 0.07 + 1.10 * g1 + 0.86 * g2 + 0.50 * g3;
        // 左侧文字区压暗，右侧保留波点光感
        const leftMask = 0.36 + 0.64 * Math.max(0, Math.min(1, (x - 330) / 450));
        lit *= leftMask;
        if (y > 1650) lit *= 0.72;
        lit = Math.max(0, Math.min(1, lit));
        const v = palette(x);
        const base = [29, 39, 47];
        const r = Math.round(mix(base[0], v[0], lit));
        const g = Math.round(mix(base[1], v[1], lit));
        const b = Math.round(mix(base[2], v[2], lit));
        const alpha = 0.30 + 0.70 * lit;
        const rad = 11.4 + 0.7 * Math.sin(idx * 1.7);
        ctx.beginPath();
        ctx.fillStyle = `rgba(${r},${g},${b},${alpha.toFixed(3)})`;
        ctx.arc(x, y, rad, 0, Math.PI * 2);
        ctx.fill();
        idx++;
      }
    }
  }
  drawEndDots();

  const SECTIONS = [
    { start: 72, end: 160, num: "", lab: "清仓样车", en: "CLEARANCE CHECK", endTag: false, intro: true },
    { start: 160, end: 245, num: "01", lab: "磕碰车单放", en: "NO DAMAGED CARS", endTag: false },
    { start: 245, end: 420, num: "02", lab: "检查三样", en: "3-POINT CHECK", endTag: false },
    { start: 420, end: 465, num: "03", lab: "没问题才卖", en: "PASSED TO SELL", endTag: false }
  ];
  const EC_START = 522;
  const RECAP_START = 465, RECAP_END = 522;

  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  const seg = (t, a, b) => clamp01((t - a) / (b - a));
  const easeOutQuart = (p) => 1 - Math.pow(1 - p, 4);
  const easeInOutCubic = (p) => p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;

  let ringLen = 780;
  try {
    if (ringFg.getTotalLength) ringLen = ringFg.getTotalLength() || 780;
  } catch (e) { ringLen = 780; }
  ringFg.style.strokeDasharray = `${ringLen.toFixed(1)}`;
  ringSh.style.strokeDasharray = `${ringLen.toFixed(1)}`;
  ringFg.style.strokeDashoffset = `${ringLen.toFixed(1)}`;
  ringSh.style.strokeDashoffset = `${ringLen.toFixed(1)}`;

  let activeIdx = -2;
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const lf = t * FPS;

    // 章节标题轨
    let sec = null, idx = -1;
    for (let i = 0; i < SECTIONS.length; i++) {
      const s = SECTIONS[i];
      if (lf >= s.start && lf < s.end) { sec = s; idx = i; break; }
    }
    let railAlpha = 0, railSlide = 0, progP = 0;
    if (sec) {
      const local = lf - sec.start;
      const total = sec.end - sec.start;
      const fadeIn = sec.endTag ? 7 : 5;
      const fadeOut = sec.endTag ? 0 : 6;
      const inP = clamp01(local / fadeIn);
      const outP = fadeOut > 0 ? clamp01((lf - (sec.end - fadeOut)) / fadeOut) : 0;
      railAlpha = easeOutQuart(inP) * (1 - outP);
      railSlide = (1 - easeOutQuart(clamp01(local / 8))) * 30;
      progP = clamp01(local / Math.max(1, total - 4));
    }
    if (idx !== activeIdx) {
      activeIdx = idx;
      if (sec) {
        num.textContent = sec.num;
        lab.textContent = sec.lab;
        en.textContent = sec.en;
        rail.classList.toggle("end", !!sec.endTag);
        rail.classList.toggle("intro", !!sec.intro);
      }
    }
    rail.style.opacity = String(railAlpha);
    rail.style.transform = `translateX(${(-railSlide).toFixed(2)}px)`;
    prog.style.width = `${(progP * 100).toFixed(2)}%`;

    // 结尾前三点复核：3 点都放心，逐项点亮
    let recapAlpha = 0;
    const inRecap = lf >= RECAP_START && lf < RECAP_END;
    if (inRecap) {
      const local = lf - RECAP_START;
      const inP = easeOutQuart(clamp01(local / 5));
      const outP = clamp01((lf - (RECAP_END - 6)) / 6);
      recapAlpha = inP * (1 - outP);
      recap.style.opacity = String(recapAlpha);
      recap.style.transform = `translateX(${(-(1 - easeOutQuart(clamp01(local / 7))) * 30).toFixed(2)}px)`;
      rcItems.forEach((el, i) => {
        const s = RECAP_START + 2 + i * 7;
        const p = easeOutQuart(clamp01((lf - s) / 6));
        el.style.opacity = String(clamp01((lf - s) / 4));
        el.style.transform = `translateY(${((1 - p) * 10).toFixed(2)}px)`;
        const tick = el.querySelector(".tick");
        if (tick) {
          const tp = easeOutQuart(clamp01((lf - (s + 4)) / 5));
          tick.style.opacity = String(clamp01(tp * 1.6));
          tick.style.transform = `scale(${(0.35 + 0.65 * tp).toFixed(3)}) rotate(${(-12 * (1 - tp)).toFixed(1)}deg)`;
        }
      });
    } else {
      recap.style.opacity = "0";
    }
    scrim.style.opacity = String(Math.max(railAlpha, recapAlpha) * 0.92);

    // 手绘细线圈注：车把控制旋钮/油门区域
    const rStart = __RING_START__, rEnd = __RING_END__, rDraw = __RING_DRAW__;
    const inRing = lf >= rStart && lf < rEnd;
    if (inRing) {
      const dp = easeInOutCubic(clamp01((lf - rStart) / (rDraw - rStart)));
      const alpha = clamp01((lf - rStart) / 2) * (1 - clamp01((lf - (rEnd - 4)) / 4));
      const dash = ringLen * (1 - dp);
      ringFg.style.strokeDashoffset = `${dash.toFixed(1)}`;
      ringSh.style.strokeDashoffset = `${dash.toFixed(1)}`;
      ring.style.opacity = String(alpha);
    } else {
      ring.style.opacity = "0";
    }

    // 结尾黑底波点品牌卡（522-590f）
    const inEnd = lf >= EC_START;
    if (inEnd) {
      endRoot.style.display = "block";
      const local = Math.max(0, (lf - EC_START) / FPS);
      const ecDur = Math.max(0.1, DURATION - EC_START / FPS);
      const p = clamp01(local / ecDur);

      // 波点慢速推近 + 缓慢平移：直到最后一帧仍有细微运动，停不住
      const bgIn = easeOutQuart(clamp01(local / 0.85));
      const bgScale = 1.085 - 0.045 * bgIn + 0.018 * p + 0.0035 * Math.sin(local * 2.1);
      const bgX = 10 - 22 * p + 5 * Math.sin(local * 1.2 + 0.4);
      const bgY = -8 + 16 * p + 4 * Math.cos(local * 1.0 + 0.2);
      ecBg.style.transform = `translate(${bgX.toFixed(2)}px, ${bgY.toFixed(2)}px) scale(${bgScale.toFixed(4)})`;

      // 右侧暖金/青绿光晕呼吸
      const glX = 26 * Math.sin(local * 1.45 + 0.5);
      const glY = 20 * Math.cos(local * 1.15 + 0.2);
      const glS = 1.02 + 0.05 * p + 0.022 * Math.sin(local * 1.7 + 0.6);
      ecGlow.style.transform = `translate(${glX.toFixed(2)}px, ${glY.toFixed(2)}px) scale(${glS.toFixed(3)})`;
      ecGlow.style.opacity = String((0.90 + 0.10 * Math.sin(local * 1.9)).toFixed(3));

      const kp = easeOutQuart(clamp01(local / 0.22));
      ecKick.style.opacity = String(clamp01(local / 0.10));
      ecKick.style.transform = `translateX(${((1 - kp) * -22).toFixed(2)}px)`;

      const cp = easeOutQuart(clamp01((local - 0.05) / 0.37));
      ecCta.style.opacity = String(clamp01((local - 0.05) / 0.14));
      ecCta.style.transform = `translateY(${((1 - cp) * 38).toFixed(2)}px) scale(${(1.075 - 0.075 * cp).toFixed(4)})`;

      const sp = easeOutQuart(clamp01((local - 0.16) / 0.32));
      ecSub.style.opacity = String(clamp01((local - 0.16) / 0.12));
      ecSub.style.transform = `translateY(${((1 - sp) * 26).toFixed(2)}px)`;

      const rp2 = easeOutQuart(clamp01((local - 0.26) / 0.36));
      ecRule.style.width = `${(700 * rp2).toFixed(1)}px`;

      const ep = easeOutQuart(clamp01((local - 0.36) / 0.30));
      ecEn.style.opacity = String(clamp01((local - 0.36) / 0.12) * 0.95);
      ecEn.style.transform = `translateY(${((1 - ep) * 14).toFixed(2)}px)`;

      ecItems.forEach((el, i) => {
        const s = 0.46 + i * 0.09;
        const ip = easeOutQuart(clamp01((local - s) / 0.22));
        el.style.opacity = String(clamp01((local - s) / 0.10));
        el.style.transform = `translateY(${((1 - ip) * 16).toFixed(2)}px)`;
      });
      ecSeps.forEach((el, i) => {
        const s = 0.46 + i * 0.09 + 0.05;
        el.style.opacity = String(clamp01((local - s) / 0.08) * 0.8);
      });
    } else {
      endRoot.style.display = "none";
    }
  }

  render({ timeSeconds: 0 });
  return { update() {}, render, dispose() {} };
}
</script>
</body>
</html>
""".replace("__FONT_BLACK__", b64_black).replace("__FONT_MED__", b64_med) \
   .replace("__RING_D__", RING_D) \
   .replace("__RING_START__", str(RING_START)).replace("__RING_END__", str(RING_END)).replace("__RING_DRAW__", str(RING_DRAW))

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(HTML)
print("wrote", OUT_HTML, os.path.getsize(OUT_HTML), "ring", RING_D[:60])