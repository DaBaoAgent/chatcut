# -*- coding: utf-8 -*-
"""生成 30~33 四条口播的纯图形贴纸 MG（透明底 HTML，1080x1920 竖屏叠层用）。
产物已随技能放在 assets/mg/v6/；本脚本留档：改稿后可重生成。输出目录可用 CHATCUT_OUT_ROOT 覆盖。"""
import os

OUT = os.path.join(os.environ.get("CHATCUT_OUT_ROOT", r"D:\@kaifa\ChatCut"), ".agent", "mg_30_33")
os.makedirs(OUT, exist_ok=True)


def w(name, html):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("wrote", p, len(html))


COMMON_JS = r"""
  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  const seg = (t, a, b) => clamp01((t - a) / (b - a));
  const easeOutCubic = (p) => 1 - Math.pow(1 - p, 3);
  const easeOutBack = (p, s) => {
    const c = s === undefined ? 1.70158 : s;
    const q = p - 1;
    return 1 + (c + 1) * q * q * q + c * q * q;
  };
  const easeInOutSine = (p) => -(Math.cos(Math.PI * p) - 1) / 2;
"""


def emoji_html(W, H, fs, body_spans, duration, render_js):
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: {W}px; height: {H}px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; overflow: hidden; }}
  .emo {{ position: absolute; font-family: "Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif; line-height: 1; }}
  #main {{ left: {int((W - fs) / 2)}px; top: {int((H - fs * 1.17) / 2)}px; font-size: {fs}px; transform-origin: 50% 58%; filter: drop-shadow(0 5px 5px rgba(0,0,0,0.20)); }}
</style>
</head>
<body>
<div id="stage">
{body_spans}
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const main = root.querySelector('#main');
  const DURATION = {duration}; // {int(round(duration * 30))} frames @30fps
{COMMON_JS}
{render_js}
  render({{ timeSeconds: 0 }});
  return {{
    update() {{}},
    render,
    dispose() {{}}
  }};
}}
</script>
</body>
</html>
"""


# ---------- emoji 贴纸 ----------
def gen_emoji(name, emoji, fs, motion, duration):
    W = int(fs * 1.25) + 24
    H = int(fs * 1.17) + 28
    spans = f'  <span class="emo" id="main">{emoji}</span>'
    if motion == "pop":
        js = r"""
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.30);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.8));
    const rot = -16 + 16 * easeOutCubic(p) + Math.sin(t * 4.2 + 0.6) * 4.5 * seg(t, 0.32, 0.55);
    const bob = Math.sin(t * 4.6) * 6 * seg(t, 0.3, 0.55);
    main.style.opacity = String(clamp01(seg(t, 0.0, 0.08)));
    main.style.transform = 'translateY(' + bob.toFixed(2) + 'px) rotate(' + rot.toFixed(2) + 'deg) scale(' + s.toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.22, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }"""
    elif motion == "press":
        js = r"""
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.28);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.6));
    const press = seg(t, 0.30, 0.42) * (1 - seg(t, 0.52, 0.62)) + seg(t, 0.62, 0.74) * (1 - seg(t, 0.84, 0.94));
    const rot = 12 - 16 * easeOutCubic(p);
    main.style.opacity = String(clamp01(seg(t, 0.0, 0.08)));
    main.style.transform = 'translateY(' + (press * 16).toFixed(2) + 'px) rotate(' + (rot - press * 4).toFixed(2) + 'deg) scale(' + (s * (1 - press * 0.05)).toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.20, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }"""
    elif motion == "twinkle":
        js = r"""
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.26);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.6));
    const tw = 1 + 0.13 * Math.sin(t * 12.5) * seg(t, 0.25, 0.4);
    const rot = Math.sin(t * 5.2) * 10;
    main.style.opacity = String(clamp01(seg(t, 0.0, 0.08)));
    main.style.transform = 'rotate(' + rot.toFixed(2) + 'deg) scale(' + (s * tw).toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.20, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }"""
    elif motion == "sway":
        js = r"""
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.30);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.6));
    const rot = Math.sin(t * 3.0) * 14 * seg(t, 0.25, 0.45);
    const dx = Math.sin(t * 2.6 + 0.4) * 12 * seg(t, 0.25, 0.45);
    const dy = Math.sin(t * 3.6) * 8 * seg(t, 0.25, 0.45);
    main.style.opacity = String(clamp01(seg(t, 0.0, 0.08)));
    main.style.transform = 'translate(' + dx.toFixed(2) + 'px,' + dy.toFixed(2) + 'px) rotate(' + rot.toFixed(2) + 'deg) scale(' + s.toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.22, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }"""
    elif motion == "heavy":
        js = r"""
  function render({ timeSeconds }) {
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.42);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 1.5));
    const squash = Math.sin(t * 7.0 + 0.4) * seg(t, 0.4, 0.6);
    const bob = Math.abs(Math.sin(t * 3.5)) * 10 * seg(t, 0.4, 0.6);
    const rot = Math.sin(t * 3.2) * 5 * seg(t, 0.4, 0.6);
    main.style.opacity = String(clamp01(seg(t, 0.0, 0.10)));
    main.style.transform = 'translateY(' + (-bob).toFixed(2) + 'px) rotate(' + rot.toFixed(2) + 'deg) scale(' + (s * (1 + 0.035 * squash)).toFixed(4) + ',' + (s * (1 - 0.045 * squash)).toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.22, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }"""
    else:
        raise ValueError(motion)
    w(name, emoji_html(W, H, fs, spans, round(duration, 4), js))


gen_emoji("s_basket.html", "🧺", 128, "pop", 1.6)
gen_emoji("s_hand.html", "✋", 112, "press", 1.5)
gen_emoji("s_sparkle.html", "✨", 112, "twinkle", 1.3)
gen_emoji("s_leaf.html", "🍃", 112, "sway", 1.5)
gen_emoji("s_grandpa.html", "👴", 132, "pop", 1.8)
gen_emoji("s_elephant.html", "🐘", 132, "heavy", 1.9)

# ---------- 问号组 240x250 ----------
w("s_qmarks.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 240px; height: 250px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 240px; height: 250px; overflow: hidden; }}
  .emo {{ position: absolute; font-family: "Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif; line-height: 1; transform-origin: 50% 55%; filter: drop-shadow(0 5px 5px rgba(0,0,0,0.20)); }}
  #q1 {{ left: 30px; top: 78px; font-size: 132px; }}
  #q2 {{ left: 146px; top: 6px; font-size: 68px; }}
  #q3 {{ left: 176px; top: 132px; font-size: 52px; }}
</style>
</head>
<body>
<div id="stage">
  <span class="emo" id="q1">❓</span>
  <span class="emo" id="q2">❓</span>
  <span class="emo" id="q3">❓</span>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const qs = [root.querySelector('#q1'), root.querySelector('#q2'), root.querySelector('#q3')];
  const base = [1.0, 1.0, 1.0];
  const DURATION = 1.8; // 54 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const delays = [0.0, 0.14, 0.26];
    const dirs = [1, -1, 1];
    for (let i = 0; i < 3; i++) {{
      const d = delays[i];
      const p = seg(t, d, d + 0.30);
      const s = Math.max(0.01, (0.2 + 0.8 * easeOutBack(p, 2.8)) * base[i]);
      const bob = Math.sin(t * 4.0 + i * 1.3) * 9 * seg(t, d + 0.25, d + 0.5);
      const rot = dirs[i] * (18 - 18 * easeOutCubic(p)) + Math.sin(t * 3.6 + i * 0.8) * 7 * seg(t, d + 0.25, d + 0.5);
      qs[i].style.opacity = String(clamp01(seg(t, d, d + 0.08)));
      qs[i].style.transform = 'translateY(' + bob.toFixed(2) + 'px) rotate(' + rot.toFixed(2) + 'deg) scale(' + s.toFixed(4) + ')';
    }}
    const fade = seg(t, DURATION - 0.22, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 脚印 240x200 ----------
w("s_footsteps.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 240px; height: 200px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 240px; height: 200px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 240px; height: 200px; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 240 200" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <g id="foot">
        <ellipse cx="0" cy="-8" rx="19" ry="29" fill="#ffe94a" stroke="#fffdf4" stroke-width="4.5"/>
        <ellipse cx="0" cy="24" rx="14" ry="13" fill="#ffe94a" stroke="#fffdf4" stroke-width="4.5"/>
        <circle cx="-13" cy="-42" r="8.5" fill="#ffe94a" stroke="#fffdf4" stroke-width="3.5"/>
        <circle cx="-2" cy="-49" r="6" fill="#ffe94a" stroke="#fffdf4" stroke-width="3.5"/>
        <circle cx="8" cy="-48" r="5.4" fill="#ffe94a" stroke="#fffdf4" stroke-width="3.5"/>
        <circle cx="17" cy="-43" r="4.8" fill="#ffe94a" stroke="#fffdf4" stroke-width="3.5"/>
        <circle cx="24" cy="-36" r="4.2" fill="#ffe94a" stroke="#fffdf4" stroke-width="3.5"/>
      </g>
    </defs>
    <g id="f1"><use href="#foot" transform="translate(72 86) rotate(-14)"/></g>
    <g id="f2"><use href="#foot" transform="translate(166 128) rotate(12)"/></g>
    <g id="f3"><use href="#foot" transform="translate(52 158) rotate(-10) scale(0.72)" opacity="0.9"/></g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const f1 = root.querySelector('#f1');
  const f2 = root.querySelector('#f2');
  const f3 = root.querySelector('#f3');
  const DURATION = 1.9; // 57 frames @30fps
{COMMON_JS}
  function step(el, t, delay, cx, cy) {{
    const p = seg(t, delay, delay + 0.28);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.8)) * (1 + 0.05 * Math.sin(t * 9.0 + delay * 9));
    const sink = (1 - easeOutCubic(seg(t, delay, delay + 0.16))) * -16;
    el.style.opacity = String(clamp01(seg(t, delay, delay + 0.07)));
    el.style.transform = 'translate(' + cx + 'px,' + (cy + sink).toFixed(2) + 'px) scale(' + s.toFixed(4) + ')';
    el.style.transformOrigin = '0 0';
  }}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    step(f1, t, 0.02, 0, 0);
    step(f2, t, 0.42, 0, 0);
    step(f3, t, 0.84, 0, 0);
    const fade = seg(t, DURATION - 0.22, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 轮椅 230x230 ----------
w("s_wheelchair.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 230px; height: 230px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 230px; height: 230px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 230px; height: 230px; transform-origin: 50% 50%; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 230 230" xmlns="http://www.w3.org/2000/svg">
    <g id="wc">
      <g id="wheel">
        <circle cx="126" cy="138" r="54" fill="none" stroke="#2b3a55" stroke-width="10"/>
        <g id="spokes" stroke="#2b3a55" stroke-width="5" stroke-linecap="round">
          <line x1="126" y1="90" x2="126" y2="186"/>
          <line x1="78" y1="138" x2="174" y2="138"/>
          <line x1="92" y1="104" x2="160" y2="172"/>
          <line x1="160" y1="104" x2="92" y2="172"/>
        </g>
        <circle cx="126" cy="138" r="10" fill="#35e6bd" stroke="#fffdf4" stroke-width="3"/>
      </g>
      <g fill="none" stroke="#ff5c4f" stroke-width="11" stroke-linecap="round" stroke-linejoin="round">
        <path d="M150 44 L150 112"/>
        <path d="M150 44 L178 44"/>
        <path d="M84 112 L154 112"/>
        <path d="M84 112 L48 164"/>
        <path d="M48 164 L100 164"/>
      </g>
      <circle cx="48" cy="182" r="21" fill="none" stroke="#2b3a55" stroke-width="8.5"/>
      <circle cx="48" cy="182" r="5" fill="#ffe94a"/>
    </g>
    <g id="st1" transform="translate(190 52) scale(1.15)">
      <path d="M0 -13 L3.4 -3.4 L13 0 L3.4 3.4 L0 13 L-3.4 3.4 L-13 0 L-3.4 -3.4 Z" fill="#ffe94a" stroke="#fffdf4" stroke-width="2.5" stroke-linejoin="round"/>
    </g>
    <g id="st2" transform="translate(28 68) scale(0.8)">
      <path d="M0 -13 L3.4 -3.4 L13 0 L3.4 3.4 L0 13 L-3.4 3.4 L-13 0 L-3.4 -3.4 Z" fill="#ffe94a" stroke="#fffdf4" stroke-width="2.5" stroke-linejoin="round"/>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const svg = root.querySelector('#svg');
  const spokes = root.querySelector('#spokes');
  const st1 = root.querySelector('#st1');
  const st2 = root.querySelector('#st2');
  const DURATION = 1.9; // 57 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.32);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.4));
    const bob = Math.sin(t * 4.4) * 6 * seg(t, 0.32, 0.55);
    const rot = -8 + 8 * easeOutCubic(p) + Math.sin(t * 4.0) * 2.5 * seg(t, 0.32, 0.55);
    svg.style.opacity = String(clamp01(seg(t, 0.0, 0.08)));
    svg.style.transform = 'translateY(' + bob.toFixed(2) + 'px) rotate(' + rot.toFixed(2) + 'deg) scale(' + (s * 0.9).toFixed(4) + ')';
    const deg = t * 210;
    spokes.setAttribute('transform', 'rotate(' + deg.toFixed(2) + ' 126 138)');
    const tw = 0.75 + 0.35 * (0.5 + 0.5 * Math.sin(t * 10.0));
    st1.setAttribute('transform', 'translate(190 52) scale(' + (1.15 * tw).toFixed(3) + ') rotate(' + (Math.sin(t * 5.0) * 20).toFixed(1) + ')');
    st2.setAttribute('transform', 'translate(28 68) scale(' + (0.8 * (1.5 - tw)).toFixed(3) + ') rotate(' + (Math.sin(t * 5.0 + 1.2) * 20).toFixed(1) + ')');
    const fade = seg(t, DURATION - 0.22, DURATION);
    root.querySelector('#stage').style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 原地掉头 旋转双箭头 220x220 ----------
w("s_u_turn.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 220px; height: 220px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 220px; height: 220px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 220px; height: 220px; transform-origin: 50% 50%; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 220 220" xmlns="http://www.w3.org/2000/svg">
    <g id="under" fill="none" stroke="#ffffff" stroke-width="27" stroke-linecap="round" stroke-linejoin="round" opacity="0.9">
      <path id="uArcA" d=""></path>
      <path id="uArcB" d=""></path>
      <path id="uHeadA" d=""></path>
      <path id="uHeadB" d=""></path>
    </g>
    <g id="spin" fill="none" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="arcA" d="" stroke="#35e6bd"></path>
      <path id="arcB" d="" stroke="#ffe94a"></path>
      <path id="headA" d="" stroke="#35e6bd"></path>
      <path id="headB" d="" stroke="#ffe94a"></path>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const svg = root.querySelector('#svg');
  const DURATION = 1.8; // 54 frames @30fps
  const cx = 110, cy = 110, R = 62;
  const rad = Math.PI / 180;
  const pt = (a) => [cx + R * Math.cos(a * rad), cy + R * Math.sin(a * rad)];
  function arcPath(a0, a1) {{
    let d = '';
    const n = Math.max(8, Math.round(Math.abs(a1 - a0) / 1.5));
    for (let i = 0; i <= n; i++) {{
      const u = i / n;
      const a = a0 + (a1 - a0) * u;
      const r = R + 1.0 * Math.sin(a * 2.2 + 1.1);
      const x = cx + r * Math.cos(a * rad), y = cy + r * Math.sin(a * rad);
      d += (i === 0 ? 'M' : 'L') + x.toFixed(2) + ' ' + y.toFixed(2);
    }}
    return d;
  }}
  function headPath(aEnd, dirDeg) {{
    const [ex, ey] = pt(aEnd);
    const d1 = (dirDeg + 142) * rad, d2 = (dirDeg - 142) * rad, len = 30;
    const p1 = [ex + len * Math.cos(d1), ey + len * Math.sin(d1)];
    const p2 = [ex + len * Math.cos(d2), ey + len * Math.sin(d2)];
    return 'M' + p1[0].toFixed(2) + ' ' + p1[1].toFixed(2) + 'L' + ex.toFixed(2) + ' ' + ey.toFixed(2) + 'L' + p2[0].toFixed(2) + ' ' + p2[1].toFixed(2);
  }}
  const dA = arcPath(196, 344), hA = headPath(344, 344 + 90);
  const dB = arcPath(16, 164), hB = headPath(164, 164 + 90);
  for (const id of ['#arcA', '#uArcA']) root.querySelector(id).setAttribute('d', dA);
  for (const id of ['#headA', '#uHeadA']) root.querySelector(id).setAttribute('d', hA);
  for (const id of ['#arcB', '#uArcB']) root.querySelector(id).setAttribute('d', dB);
  for (const id of ['#headB', '#uHeadB']) root.querySelector(id).setAttribute('d', hB);
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const pIn = seg(t, 0.0, 0.28);
    const s = (0.3 + 0.7 * easeOutBack(pIn, 2.4)) * (1 + 0.04 * Math.sin(t * 7.0) * seg(t, 0.3, 0.5));
    const rot = -70 + 70 * easeOutCubic(pIn) + 400 * easeOutCubic(seg(t, 0.20, DURATION - 0.10));
    svg.style.opacity = String(clamp01(seg(t, 0.0, 0.06)));
    svg.style.transform = 'rotate(' + rot.toFixed(2) + 'deg) scale(' + Math.max(0.01, s * 0.86).toFixed(4) + ')';
    const fade = seg(t, DURATION - 0.22, DURATION);
    root.querySelector('#stage').style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 狭小过道 200x200 ----------
w("s_narrow.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 200px; height: 200px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 200px; height: 200px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 200px; height: 200px; transform-origin: 50% 52%; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">
    <g id="walls">
      <rect x="14" y="34" width="28" height="132" rx="11" fill="#ff5c4f" stroke="#fffdf4" stroke-width="5"/>
      <rect x="158" y="34" width="28" height="132" rx="11" fill="#ff5c4f" stroke="#fffdf4" stroke-width="5"/>
    </g>
    <g id="arrL" fill="none" stroke="#35e6bd" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
      <path d="M56 100 L112 100"/><path d="M96 82 L114 100 L96 118"/>
    </g>
    <g id="arrR" fill="none" stroke="#ffe94a" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
      <path d="M144 100 L88 100"/><path d="M104 82 L86 100 L104 118"/>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const svg = root.querySelector('#svg');
  const arrL = root.querySelector('#arrL');
  const arrR = root.querySelector('#arrR');
  const DURATION = 1.5; // 45 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.26);
    const s = Math.max(0.01, 0.25 + 0.75 * easeOutBack(p, 2.6));
    svg.style.opacity = String(clamp01(seg(t, 0.0, 0.07)));
    svg.style.transform = 'scale(' + (s * 0.92).toFixed(4) + ')';
    const q = easeInOutSine(seg(t, 0.18, 0.52));
    const hold = seg(t, 0.52, DURATION - 0.2);
    const push = q * 14 * (1 - 0.25 * Math.sin(hold * 14.0) * 0.5);
    arrL.setAttribute('transform', 'translate(' + push.toFixed(2) + ' 0)');
    arrR.setAttribute('transform', 'translate(' + (-push).toFixed(2) + ' 0)');
    const fade = seg(t, DURATION - 0.2, DURATION);
    root.querySelector('#stage').style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 顺滑 波浪速度线 240x180 ----------
w("s_smooth.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 240px; height: 180px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 240px; height: 180px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 240px; height: 180px; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 240 180" xmlns="http://www.w3.org/2000/svg">
    <g fill="none" stroke-linecap="round">
      <path id="w1" stroke="#ffffff" stroke-width="24" opacity="0.85"/>
      <path id="w1c" stroke="#35e6bd" stroke-width="12"/>
      <path id="w2" stroke="#ffffff" stroke-width="24" opacity="0.85"/>
      <path id="w2c" stroke="#ff9f1a" stroke-width="12"/>
      <path id="w3" stroke="#ffffff" stroke-width="24" opacity="0.85"/>
      <path id="w3c" stroke="#35e6bd" stroke-width="12"/>
    </g>
    <g id="st1" transform="translate(208 36)">
      <path d="M0 -12 L3 -3 L12 0 L3 3 L0 12 L-3 3 L-12 0 L-3 -3 Z" fill="#ffe94a" stroke="#fffdf4" stroke-width="2.5" stroke-linejoin="round"/>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const lines = [
    ['#w1', '#w1c', 56, 15, 78, 0.0, 12],
    ['#w2', '#w2c', 98, 13, 86, 1.3, 30],
    ['#w3', '#w3c', 138, 14, 70, 2.5, 18]
  ];
  const DURATION = 1.5; // 45 frames @30fps
  function wave(y0, amp, wl, phase, x0, x1) {{
    let d = '';
    for (let x = x0; x <= x1; x += 4) {{
      const y = y0 + amp * Math.sin((x / wl) * Math.PI * 2 + phase);
      d += (x === x0 ? 'M' : 'L') + x + ' ' + y.toFixed(2);
    }}
    return d;
  }}
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    for (const [idU, idC, y0, amp, wl, ph, len] of lines) {{
      const flow = t * 2.1;
      const d = wave(y0, amp, wl, ph + flow, 14 - ((t * 160) % 16), 226);
      root.querySelector(idU).setAttribute('d', d);
      root.querySelector(idC).setAttribute('d', d);
    }}
    const p = seg(t, 0.0, 0.26);
    const s = Math.max(0.01, 0.3 + 0.7 * easeOutBack(p, 2.4));
    root.querySelector('#svg').style.opacity = String(clamp01(seg(t, 0.0, 0.10)));
    root.querySelector('#svg').style.transformOrigin = '50% 50%';
    root.querySelector('#svg').style.transform = 'translateX(' + ((1 - easeOutCubic(p)) * 26).toFixed(2) + 'px) scale(' + (s * 0.92).toFixed(4) + ')';
    const st = root.querySelector('#st1');
    const tw = 0.7 + 0.4 * (0.5 + 0.5 * Math.sin(t * 11.0));
    st.setAttribute('transform', 'translate(208 36) scale(' + tw.toFixed(3) + ') rotate(' + (Math.sin(t * 5) * 20).toFixed(1) + ')');
    const fade = seg(t, DURATION - 0.2, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 转弯箭头 200x190 ----------
w("s_turn.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 200px; height: 190px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 200px; height: 190px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 200px; height: 190px; transform-origin: 50% 55%; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg">
    <g fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M56 156 Q56 66 138 66" stroke="#ffffff" stroke-width="26" opacity="0.88"/>
      <path d="M56 156 Q56 66 138 66" stroke="#ffe94a" stroke-width="13"/>
    </g>
    <g id="head">
      <path d="M136 38 L182 66 L136 94 Z" fill="#ffe94a" stroke="#fffdf4" stroke-width="6" stroke-linejoin="round"/>
    </g>
    <circle cx="56" cy="156" r="13" fill="#35e6bd" stroke="#fffdf4" stroke-width="4.5"/>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const svg = root.querySelector('#svg');
  const head = root.querySelector('#head');
  const DURATION = 1.6; // 48 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.28);
    const s = Math.max(0.01, 0.25 + 0.75 * easeOutBack(p, 2.4));
    svg.style.opacity = String(clamp01(seg(t, 0.0, 0.07)));
    svg.style.transform = 'rotate(' + (-6 + 6 * easeOutCubic(p)).toFixed(2) + 'deg) scale(' + (s * 0.88).toFixed(4) + ')';
    const nudge = Math.sin(Math.max(0, t - 0.3) * 9.0) * 7 * seg(t, 0.3, 0.45);
    head.setAttribute('transform', 'translate(' + nudge.toFixed(2) + ' 0)');
    const fade = seg(t, DURATION - 0.2, DURATION);
    root.querySelector('#stage').style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 太阳 190x190 ----------
w("s_sun.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 190px; height: 190px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 190px; height: 190px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 190px; height: 190px; transform-origin: 50% 50%; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 190 190" xmlns="http://www.w3.org/2000/svg">
    <g id="sun">
      <g id="rays" stroke="#ff9f1a" stroke-width="11" stroke-linecap="round"></g>
      <circle cx="95" cy="95" r="38" fill="#ffe94a" stroke="#ff9f1a" stroke-width="7"/>
      <circle cx="80" cy="88" r="4.5" fill="#7a4a00"/>
      <circle cx="110" cy="88" r="4.5" fill="#7a4a00"/>
      <path d="M80 108 Q95 120 110 108" fill="none" stroke="#7a4a00" stroke-width="4.5" stroke-linecap="round"/>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const svg = root.querySelector('#svg');
  const rays = root.querySelector('#rays');
  const sun = root.querySelector('#sun');
  let rhtml = '';
  for (let i = 0; i < 8; i++) {{
    const a = i * Math.PI / 4;
    const x1 = 95 + 50 * Math.cos(a), y1 = 95 + 50 * Math.sin(a);
    const x2 = 95 + 66 * Math.cos(a), y2 = 95 + 66 * Math.sin(a);
    rhtml += '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '"/>';
  }}
  rays.innerHTML = rhtml;
  const DURATION = 1.8; // 54 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const p = seg(t, 0.0, 0.30);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.6)) * (1 + 0.045 * Math.sin(t * 7.5));
    svg.style.opacity = String(clamp01(seg(t, 0.0, 0.07)));
    svg.style.transform = 'scale(' + (s * 0.86).toFixed(4) + ')';
    rays.setAttribute('transform', 'rotate(' + (t * 70).toFixed(2) + ' 95 95)');
    const fade = seg(t, DURATION - 0.22, DURATION);
    root.querySelector('#stage').style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 汗滴 140x180 ----------
w("s_sweat.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 140px; height: 180px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 140px; height: 180px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 140px; height: 180px; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 140 180" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <g id="drop">
        <path d="M0 -30 C 14 -8 22 4 22 14 A 22 22 0 1 1 -22 14 C -22 4 -14 -8 0 -30 Z" fill="#3fb6ff" stroke="#fffdf4" stroke-width="4.5" stroke-linejoin="round"/>
        <ellipse cx="-8" cy="12" rx="5" ry="8" fill="#d6f2ff" opacity="0.9"/>
      </g>
    </defs>
    <g id="d1"><use href="#drop" transform="translate(64 86)"/></g>
    <g id="d2"><use href="#drop" transform="translate(108 46) scale(0.56)"/></g>
    <g id="d3"><use href="#drop" transform="translate(28 42) scale(0.5)"/></g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const d1 = root.querySelector('#d1');
  const d2 = root.querySelector('#d2');
  const d3 = root.querySelector('#d3');
  const DURATION = 1.5; // 45 frames @30fps
{COMMON_JS}
  function drip(el, t, delay, x, y) {{
    const p = seg(t, delay, delay + 0.26);
    const s = Math.max(0.01, 0.2 + 0.8 * easeOutBack(p, 2.6));
    const fall = Math.sin(Math.max(0, t - delay) * 7.0) * 9 * seg(t, delay + 0.2, delay + 0.4);
    el.style.opacity = String(clamp01(seg(t, delay, delay + 0.07)));
    el.style.transform = 'translate(' + x + 'px,' + (y + fall).toFixed(2) + 'px) scale(' + s.toFixed(4) + ')';
  }}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    drip(d1, t, 0.0, 0, 0);
    drip(d2, t, 0.14, 0, 0);
    drip(d3, t, 0.26, 0, 0);
    const fade = seg(t, DURATION - 0.2, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

# ---------- 透风 230x190 ----------
w("s_breeze.html", f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: 230px; height: 190px; overflow: hidden; background: transparent; }}
  #stage {{ position: absolute; left: 0; top: 0; width: 230px; height: 190px; overflow: hidden; }}
  #svg {{ position: absolute; left: 0; top: 0; width: 230px; height: 190px; }}
</style>
</head>
<body>
<div id="stage">
  <svg id="svg" viewBox="0 0 230 190" xmlns="http://www.w3.org/2000/svg">
    <g fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g id="w1">
        <path d="M14 58 H146 C 172 58 172 24 146 24 C 132 24 127 38 132 48" stroke="#ffffff" stroke-width="22" opacity="0.85"/>
        <path d="M14 58 H146 C 172 58 172 24 146 24 C 132 24 127 38 132 48" stroke="#35e6bd" stroke-width="11"/>
      </g>
      <g id="w2">
        <path d="M40 102 H188 C 214 102 214 140 188 140 C 173 140 168 126 174 116" stroke="#ffffff" stroke-width="22" opacity="0.85"/>
        <path d="M40 102 H188 C 214 102 214 140 188 140 C 173 140 168 126 174 116" stroke="#ff9f1a" stroke-width="11"/>
      </g>
      <g id="w3">
        <path d="M10 148 H128 C 150 148 150 174 130 174 C 119 174 115 164 119 156" stroke="#ffffff" stroke-width="22" opacity="0.85"/>
        <path d="M10 148 H128 C 150 148 150 174 130 174 C 119 174 115 164 119 156" stroke="#35e6bd" stroke-width="11"/>
      </g>
    </g>
  </svg>
</div>
<script type="module">
export default function mount({{ root, props }}) {{
  const stage = root.querySelector('#stage');
  const ws = [root.querySelector('#w1'), root.querySelector('#w2'), root.querySelector('#w3')];
  const DURATION = 1.5; // 45 frames @30fps
{COMMON_JS}
  function render({{ timeSeconds }}) {{
    const t = Math.max(0, Math.min(DURATION, timeSeconds));
    const delays = [0.0, 0.12, 0.24];
    for (let i = 0; i < 3; i++) {{
      const d = delays[i];
      const p = seg(t, d, d + 0.26);
      const slide = (1 - easeOutCubic(p)) * -34 + Math.sin(Math.max(0, t - d) * 5.0 + i) * 6 * seg(t, d + 0.2, d + 0.4);
      ws[i].style.opacity = String(clamp01(seg(t, d, d + 0.08)));
      ws[i].style.transform = 'translate(' + slide.toFixed(2) + 'px,0)';
    }}
    const fade = seg(t, DURATION - 0.2, DURATION);
    stage.style.opacity = String(clamp01(1 - fade));
  }}
  render({{ timeSeconds: 0 }});
  return {{ update() {{}}, render, dispose() {{}} }};
}}
</script>
</body>
</html>""")

print("done")