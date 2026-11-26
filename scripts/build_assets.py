#!/usr/bin/env python3
"""
Generates the animated, self-hosted SVGs used by the profile README.

    python3 scripts/build_assets.py          # writes ./assets/*.svg

Everything is pure SVG + CSS/SMIL animation -- no JavaScript, no external
fonts, no third-party render services -- so it renders reliably inside
GitHub's <img> sandbox (camo proxy) and never gets rate-limited.

Each asset is produced in a `dark` and `light` flavour and wired into the
README with <picture> + prefers-color-scheme.

Edit the CONTENT section below to change what the hero / terminal say.
"""
from __future__ import annotations

import math
import os
import random
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

# --------------------------------------------------------------------------- #
# CONTENT                                                                     #
# --------------------------------------------------------------------------- #
NAME = "Avinash Kumar"
HANDLE = "avinasx"
GREETING = "// hello world, my name is"
TAGLINE = "Building intelligent systems \u2014 from APIs to actuators."
ROLES = [
    "Gen-AI Engineer / Architect",
    "Backend-oriented Full-Stack Dev",
    "Robotics Enthusiast",
    "Open to Collaborate",
]
CHIPS = ["Gen-AI", "Backend", "Full-Stack", "Cloud", "Robotics"]

# Terminal session: ("cmd", "text") lines are typed, ("out", [segments]) are
# printed. A segment is (text, colour-key).
SESSION = [
    ("cmd", "whoami"),
    ("out", [[("avinash", "fg"), ("  \u2192  ", "muted"),
              ("backend-oriented full-stack \u00b7 gen-ai engineer / architect", "cyan")]]),
    ("cmd", "cat ~/about.yaml"),
    ("out", [
        [("name:      ", "red"), ("Avinash Kumar Shudhanshu", "green")],
        [("aka:       ", "red"), ("bareMetal", "green"), ("          # stack overflow / unix.se", "muted")],
        [("role:      ", "red"), ("Gen-AI Engineer / Architect", "green")],
        [("stack:     ", "red"), ("[", "fg"), ("python, typescript, go, node, aws, k8s", "yellow"), ("]", "fg")],
        [("interests: ", "red"), ("[", "fg"), ("llms, backend-systems, cloud, robotics", "yellow"), ("]", "fg")],
        [("open_to:   ", "red"), ("collaborate", "purple"), (": ", "fg"), ("true", "blue")],
    ]),
    ("cmd", "./ping --collaborate"),
    ("out", [[("\u2714 ", "green"), ("connection established \u2014 say hi on LinkedIn!", "fg")]]),
    ("cmd", "clear"),
]

# --------------------------------------------------------------------------- #
# THEMES                                                                      #
# --------------------------------------------------------------------------- #
THEMES = {
    "dark": dict(
        bg0="#0d1117", bg1="#161b22", bg2="#1c2230", border="#30363d",
        fg="#e6edf3", muted="#8b949e", grid="#21262d",
        c1="#a371f7", c2="#58a6ff", c3="#39d0d8",
        green="#3fb950", cyan="#39c5cf", blue="#58a6ff", red="#ff7b72",
        yellow="#e3b341", purple="#d2a8ff", glow=0.22,
    ),
    "light": dict(
        bg0="#ffffff", bg1="#f6f8fa", bg2="#eef1f5", border="#d0d7de",
        fg="#1f2328", muted="#59636e", grid="#e6eaef",
        c1="#8250df", c2="#0969da", c3="#1b7c83",
        green="#1a7f37", cyan="#1b7c83", blue="#0969da", red="#cf222e",
        yellow="#9a6700", purple="#8250df", glow=0.14,
    ),
}

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"


# --------------------------------------------------------------------------- #
# helpers                                                                     #
# --------------------------------------------------------------------------- #
def f(x: float) -> str:
    """Compact float formatting."""
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def mono_text(x, y, text, fill, cw, size, extra=""):
    """Monospace text pinned to an exact width via textLength so that the
    character grid is deterministic regardless of which fallback font loads."""
    if not text:
        return ""
    return (
        f'<text x="{f(x)}" y="{f(y)}" fill="{fill}" font-size="{size}" class="mono" '
        f'textLength="{f(len(text) * cw)}" lengthAdjust="spacingAndGlyphs" '
        f'xml:space="preserve"{extra}>{escape(text)}</text>'
    )


def discrete(attr, values, times, total):
    """A looping SMIL <animate> with discrete (step) interpolation."""
    vals = ";".join(str(v) for v in values)
    kts = ";".join(f(min(max(t / total, 0), 1)) for t in times)
    return (
        f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kts}" '
        f'dur="{f(total)}s" repeatCount="indefinite" calcMode="discrete"/>'
    )


def write(name, svg):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"  wrote assets/{name}  ({len(svg) / 1024:.1f} KiB)")


# --------------------------------------------------------------------------- #
# HERO                                                                        #
# --------------------------------------------------------------------------- #
def build_hero(t: dict) -> str:
    W, H = 1200, 360
    rng = random.Random(7)
    parts = []

    # ---- rotating, typed role line -------------------------------------- #
    role_x, role_y, rsize = 70, 222, 22
    rcw = rsize * 0.6
    type_dt, del_dt, hold, gap = 0.065, 0.028, 2.2, 0.45
    t0 = 0.4
    schedule = []  # (role, char_on_times, char_off_times)
    cursor_ev = [(0, 0)]  # (time, column)
    now = t0
    for role in ROLES:
        on = []
        for i in range(len(role)):
            now += type_dt
            on.append(now)
            cursor_ev.append((now, i + 1))
        now += hold
        off = [0.0] * len(role)
        for i in reversed(range(len(role))):
            now += del_dt
            off[i] = now
            cursor_ev.append((now, i))
        now += gap
        schedule.append((role, on, off))
    T = now

    prompt_w = 2 * rcw
    role_svg = [mono_text(role_x, role_y, "\u276f", t["c3"], rcw, rsize, ' font-weight="700"')]
    for role, on, off in schedule:
        for i, ch in enumerate(role):
            if ch == " ":
                continue
            x = role_x + prompt_w + i * rcw
            anim = discrete("opacity", [0, 1, 0], [0, on[i], off[i]], T)
            role_svg.append(
                f'<text x="{f(x)}" y="{role_y}" fill="{t["fg"]}" font-size="{rsize}" class="mono" '
                f'textLength="{f(rcw)}" lengthAdjust="spacingAndGlyphs" opacity="0">'
                f'{escape(ch)}{anim}</text>'
            )
    cur_x = [f(role_x + prompt_w + c * rcw) for _, c in cursor_ev]
    role_svg.append(
        f'<rect x="{cur_x[0]}" y="{role_y - rsize * 0.82}" width="{f(rcw * 0.55)}" '
        f'height="{f(rsize * 1.02)}" fill="{t["c2"]}" class="blink">'
        + discrete("x", cur_x, [e[0] for e in cursor_ev], T)
        + "</rect>"
    )

    # ---- chips ---------------------------------------------------------- #
    chip_svg = []
    cx, cy, csize = 70, 296, 13
    ccw = csize * 0.6
    dots = [t["c1"], t["c2"], t["c3"], t["green"], t["red"]]
    for i, label in enumerate(CHIPS):
        w = len(label) * ccw + 40
        chip_svg.append(
            f'<g class="chip" style="animation-delay:{f(0.15 * i)}s">'
            f'<rect x="{f(cx)}" y="{cy - 15}" width="{f(w)}" height="30" rx="15" '
            f'fill="{t["bg1"]}" stroke="{t["border"]}"/>'
            f'<circle cx="{f(cx + 16)}" cy="{cy}" r="4" fill="{dots[i % len(dots)]}"/>'
            + mono_text(cx + 27, cy + 4.5, label, t["muted"], ccw, csize)
            + "</g>"
        )
        cx += w + 10

    # ---- constellation / neural net ------------------------------------- #
    nodes = []
    while len(nodes) < 26:
        p = (rng.uniform(720, 1170), rng.uniform(30, 330))
        if all(math.dist(p, q) > 52 for q in nodes):
            nodes.append(p)
    edges = set()
    for i, p in enumerate(nodes):
        near = sorted(range(len(nodes)), key=lambda j: math.dist(p, nodes[j]))[1:3]
        for j in near:
            edges.add(tuple(sorted((i, j))))
    net = []
    for k, (i, j) in enumerate(sorted(edges)):
        (x1, y1), (x2, y2) = nodes[i], nodes[j]
        net.append(
            f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" '
            f'stroke="{t["border"]}" stroke-width="1"/>'
        )
        if k % 3 == 0:  # travelling "signal" along a subset of edges
            ln = math.dist(nodes[i], nodes[j])
            dur = rng.uniform(2.2, 4.2)
            net.append(
                f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{t["c3"]}" '
                f'stroke-width="2" stroke-linecap="round" stroke-dasharray="6 {f(ln + 6)}">'
                f'<animate attributeName="stroke-dashoffset" values="{f(ln + 12)};0" '
                f'dur="{f(dur)}s" begin="{f(rng.uniform(0, 3))}s" repeatCount="indefinite"/></line>'
            )
    for x, y in nodes:
        r = rng.choice([2.2, 2.8, 3.4])
        d = rng.uniform(0, 3)
        net.append(
            f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="{t["c2"]}" class="pulse" '
            f'style="animation-delay:-{f(d)}s"/>'
        )

    # ---- robot arm ------------------------------------------------------ #
    ease = 'calcMode="spline" keyTimes="0;0.5;1" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"'
    arm = f"""
<g transform="translate(965 322)">
  <ellipse cx="0" cy="6" rx="92" ry="9" fill="{t['c2']}" opacity="0.10"/>
  <path d="M -200 -44 A 200 200 0 0 1 200 -44" fill="none" stroke="{t['border']}" stroke-dasharray="3 7"/>
  <rect x="-64" y="-14" width="128" height="18" rx="5" fill="{t['bg1']}" stroke="url(#arm)" stroke-width="2.5"/>
  <path d="M -38 -14 A 38 34 0 0 1 38 -14 Z" fill="{t['bg1']}" stroke="url(#arm)" stroke-width="2.5"/>
  <circle cx="-44" cy="-5" r="2.5" fill="{t['green']}" class="pulse"/>
  <circle cx="44" cy="-5" r="2.5" fill="{t['red']}" class="pulse" style="animation-delay:-1s"/>
  <g>
    <animateTransform attributeName="transform" type="rotate" values="-28 0 -44;18 0 -44;-28 0 -44" dur="7s" repeatCount="indefinite" {ease}/>
    <rect x="-10" y="-158" width="20" height="118" rx="10" fill="{t['bg1']}" stroke="url(#arm)" stroke-width="2.5"/>
    <line x1="0" y1="-140" x2="0" y2="-62" stroke="{t['border']}" stroke-width="2" stroke-dasharray="4 6"/>
    <g>
      <animateTransform attributeName="transform" type="rotate" values="62 0 -154;18 0 -154;62 0 -154" dur="7s" repeatCount="indefinite" {ease}/>
      <rect x="-8" y="-246" width="16" height="96" rx="8" fill="{t['bg1']}" stroke="url(#arm)" stroke-width="2.5"/>
      <g transform="translate(0 -250)">
        <rect x="-15" y="-10" width="30" height="14" rx="4" fill="{t['bg1']}" stroke="url(#arm)" stroke-width="2.5"/>
        <g><animateTransform attributeName="transform" type="translate" values="0 0;-5 0;0 0" dur="3.5s" repeatCount="indefinite" {ease}/>
          <path d="M -9 -10 L -11 -26 L -5 -30" fill="none" stroke="url(#arm)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>
        <g><animateTransform attributeName="transform" type="translate" values="0 0;5 0;0 0" dur="3.5s" repeatCount="indefinite" {ease}/>
          <path d="M 9 -10 L 11 -26 L 5 -30" fill="none" stroke="url(#arm)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>
        <circle cx="0" cy="-22" r="5" fill="{t['c3']}" filter="url(#soft)" class="pulse"/>
      </g>
      <circle cx="0" cy="-154" r="13" fill="{t['bg0']}" stroke="url(#arm)" stroke-width="2.5"/>
      <circle cx="0" cy="-154" r="4" fill="{t['c1']}" class="pulse"/>
    </g>
    <circle cx="0" cy="-44" r="15" fill="{t['bg0']}" stroke="url(#arm)" stroke-width="2.5"/>
    <circle cx="0" cy="-44" r="5" fill="{t['c2']}" class="pulse" style="animation-delay:-0.7s"/>
  </g>
</g>"""

    css = f"""
.mono {{ font-family: {MONO}; }}
.sans {{ font-family: {SANS}; }}
.blink {{ animation: blink 1s steps(1) infinite; }}
.pulse {{ animation: pulse 2.6s ease-in-out infinite; }}
.chip {{ animation: rise .7s cubic-bezier(.2,.7,.2,1) both; }}
.fade {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) both; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@keyframes pulse {{ 0%,100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
@keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{escape(NAME)} \u2014 {escape(ROLES[0])}</title>
<desc id="d">{escape(TAGLINE)} Roles: {escape(', '.join(ROLES))}.</desc>
<style>{css}</style>
<defs>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{t['bg0']}"/><stop offset="1" stop-color="{t['bg1']}"/>
  </linearGradient>
  <linearGradient id="brand" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="560" y2="0" spreadMethod="reflect">
    <stop offset="0" stop-color="{t['c1']}"/><stop offset=".5" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c3']}"/>
    <animate attributeName="x1" values="0;560;0" dur="10s" repeatCount="indefinite"/>
    <animate attributeName="x2" values="560;1120;560" dur="10s" repeatCount="indefinite"/>
  </linearGradient>
  <linearGradient id="arm" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{t['c3']}"/><stop offset="1" stop-color="{t['c1']}"/>
  </linearGradient>
  <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{t['c2']}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{t['c2']}" stop-opacity=".07"/>
    <stop offset="1" stop-color="{t['c2']}" stop-opacity="0"/>
  </linearGradient>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
    <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{t['grid']}" stroke-width="1"/>
  </pattern>
  <radialGradient id="vignette" cx="0.62" cy="0.5" r="0.75">
    <stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </radialGradient>
  <mask id="gridmask"><rect width="{W}" height="{H}" fill="url(#vignette)"/></mask>
  <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>
  <filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.5"/></filter>
</defs>

<g clip-path="url(#frame)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridmask)"/>

  <g filter="url(#blur)" opacity="{t['glow']}">
    <circle cx="260" cy="120" r="150" fill="{t['c1']}">
      <animate attributeName="cx" values="240;380;240" dur="16s" repeatCount="indefinite"/>
    </circle>
    <circle cx="950" cy="230" r="170" fill="{t['c3']}">
      <animate attributeName="cy" values="250;140;250" dur="13s" repeatCount="indefinite"/>
    </circle>
  </g>

  <g>{''.join(net)}</g>
  {arm}

  <rect x="0" y="-90" width="{W}" height="90" fill="url(#scan)">
    <animate attributeName="y" values="-90;{H}" dur="7s" repeatCount="indefinite"/>
  </rect>

  <g class="fade">{mono_text(70, 98, GREETING, t['muted'], 16 * 0.6, 16)}</g>
  <text x="66" y="172" class="sans fade" font-size="70" font-weight="800" letter-spacing="-1.5" fill="url(#brand)" style="animation-delay:.1s">{escape(NAME)}</text>
  <g>{''.join(role_svg)}</g>
  <text x="70" y="258" class="sans fade" font-size="18" fill="{t['muted']}" style="animation-delay:.25s">{escape(TAGLINE)}</text>
  <g>{''.join(chip_svg)}</g>
  {mono_text(W - 30 - len('@' + HANDLE) * 7.8, H - 22, '@' + HANDLE, t['muted'], 7.8, 13, ' opacity=".7"')}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{t['border']}"/>
</svg>
"""


# --------------------------------------------------------------------------- #
# TERMINAL                                                                    #
# --------------------------------------------------------------------------- #
PROMPT = [("\u279c", "green"), ("  ~ ", "cyan"), ("git:(", "blue"), ("main", "red"), (") ", "blue")]


def build_terminal(t: dict) -> str:
    W = 900
    size, cw, lh = 15, 9.0, 25
    padx, top = 26, 70
    rng = random.Random(42)

    prompt_len = sum(len(s) for s, _ in PROMPT)
    rows = []  # each: dict(kind, y_index, show_at, ...)
    events = []  # cursor (time, col, row)
    now, row = 0.8, 0
    for idx, (kind, payload) in enumerate(SESSION):
        if kind == "cmd":
            rows.append(dict(kind="prompt", row=row, at=now))
            events.append((now, prompt_len, row))
            now += 0.55
            chars = []
            for i, ch in enumerate(payload):
                now += 0.055 + rng.random() * 0.075
                chars.append((ch, now))
                events.append((now, prompt_len + i + 1, row))
            rows.append(dict(kind="typed", row=row, chars=chars))
            now += 0.45
            row += 1
        else:
            for seg in payload:
                now += 0.07
                rows.append(dict(kind="out", row=row, at=now, segs=seg))
                row += 1
                events.append((now, 0, row))
            # linger longer before the final `clear` so the full screen can be read
            next_is_clear = idx + 1 < len(SESSION) and SESSION[idx + 1] == ("cmd", "clear")
            now += 4.5 if next_is_clear else 1.2
    # the final command is `clear`: hold a beat, then the loop restarts (screen clears)
    T = now + 0.35
    n_rows = row

    H = top + n_rows * lh + 34
    body = []

    def y_of(r):
        return top + r * lh

    for r in rows:
        y = y_of(r["row"])
        if r["kind"] == "prompt":
            x, segs = padx, []
            for text, key in PROMPT:
                segs.append(mono_text(x, y, text, t[key], cw, size,
                                      ' font-weight="700"' if key in ("green", "cyan") else ""))
                x += len(text) * cw
            body.append(f'<g opacity="0">{"".join(segs)}{discrete("opacity", [0, 1], [0, r["at"]], T)}</g>')
        elif r["kind"] == "typed":
            for i, (ch, at) in enumerate(r["chars"]):
                if ch == " ":
                    continue
                x = padx + (prompt_len + i) * cw
                body.append(
                    f'<text x="{f(x)}" y="{y}" fill="{t["fg"]}" font-size="{size}" class="mono" '
                    f'textLength="{f(cw)}" lengthAdjust="spacingAndGlyphs" opacity="0">'
                    f'{escape(ch)}{discrete("opacity", [0, 1], [0, at], T)}</text>'
                )
        else:
            x, segs = padx, []
            for text, key in r["segs"]:
                segs.append(mono_text(x, y, text, t[key], cw, size))
                x += len(text) * cw
            body.append(f'<g opacity="0">{"".join(segs)}{discrete("opacity", [0, 1], [0, r["at"]], T)}</g>')

    cx = [f(padx + c * cw) for _, c, _ in events]
    cy = [f(y_of(r) - size * 0.85) for _, _, r in events]
    times = [e[0] for e in events]
    cursor = (
        f'<rect x="{cx[0]}" y="{cy[0]}" width="{cw}" height="{f(size * 1.2)}" fill="{t["fg"]}" opacity="0" class="blink">'
        f'{discrete("opacity", [0, 0.85], [0, times[0]], T)}'
        f'{discrete("x", cx, times, T)}{discrete("y", cy, times, T)}</rect>'
    )

    title = f"avinash@{HANDLE}: ~ \u2014 zsh \u2014 {W // 9}\u00d7{n_rows + 2}"
    tcw = 12 * 0.6
    css = f"""
.mono {{ font-family: {MONO}; }}
.blink {{ animation: blink 1.05s steps(1) infinite; }}
@keyframes blink {{ 50% {{ fill-opacity: 0; }} }}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Terminal session: whoami</title>
<desc id="d">An animated terminal that types out who Avinash is: Gen-AI Engineer / Architect, backend-oriented full-stack developer, robotics enthusiast, open to collaborate.</desc>
<style>{css}</style>
<defs>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['c1']}"/><stop offset=".5" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c3']}"/>
  </linearGradient>
  <clipPath id="win"><rect width="{W}" height="{H}" rx="12"/></clipPath>
</defs>
<g clip-path="url(#win)">
  <rect width="{W}" height="{H}" fill="{t['bg0']}"/>
  <rect width="{W}" height="40" fill="{t['bg1']}"/>
  <rect y="40" width="{W}" height="1" fill="{t['border']}"/>
  <rect y="0" width="{W}" height="2" fill="url(#bar)"/>
  <circle cx="22" cy="20" r="6.5" fill="#ff5f57"/>
  <circle cx="44" cy="20" r="6.5" fill="#febc2e"/>
  <circle cx="66" cy="20" r="6.5" fill="#28c840"/>
  {mono_text(W / 2 - len(title) * tcw / 2, 25, title, t['muted'], tcw, 12)}
  {''.join(body)}
  {cursor}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t['border']}"/>
</svg>
"""


# --------------------------------------------------------------------------- #
# DIVIDER + FOOTER                                                            #
# --------------------------------------------------------------------------- #
def build_divider(t: dict) -> str:
    W, H = 1200, 14
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="divider">
<defs>
  <linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">
    <stop offset="0" stop-color="{t['c1']}" stop-opacity="0"/>
    <stop offset=".2" stop-color="{t['c1']}"/><stop offset=".5" stop-color="{t['c2']}"/>
    <stop offset=".8" stop-color="{t['c3']}"/>
    <stop offset="1" stop-color="{t['c3']}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <mask id="m"><rect y="6" width="{W}" height="2" fill="#fff"/><circle cx="{W/2}" cy="7" r="4" fill="#fff"/></mask>
</defs>
<rect y="6" width="{W}" height="2" rx="1" fill="url(#g)" opacity=".75"/>
<circle cx="{W/2}" cy="7" r="4" fill="{t['bg0']}" stroke="url(#g)" stroke-width="2"/>
<g mask="url(#m)">
  <rect x="-200" y="0" width="200" height="{H}" fill="url(#shine)" opacity="{'.55' if t is THEMES['dark'] else '.9'}">
    <animate attributeName="x" values="-200;{W}" dur="4.5s" repeatCount="indefinite"/>
  </rect>
</g>
</svg>
"""


def build_footer(t: dict) -> str:
    W, H = 1200, 170

    def wave(amp, length, y, n=4):
        # one tile is `length` wide; draw enough tiles for a seamless translate loop
        d = f"M 0 {y}"
        x = 0
        while x < W + length * 2:
            d += f" q {length / 4} {-amp} {length / 2} 0 t {length / 2} 0"
            x += length
        d += f" V {H} H 0 Z"
        return d

    layers = [
        (14, 300, 96, t["c1"], 0.25, 14),
        (10, 400, 112, t["c2"], 0.35, 10),
        (8, 240, 128, t["c3"], 0.55, 7),
    ]
    paths = []
    for amp, length, y, col, op, dur in layers:
        paths.append(
            f'<path d="{wave(amp, length, y)}" fill="{col}" opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;-{length} 0" '
            f'dur="{dur}s" repeatCount="indefinite"/></path>'
        )
    cmd, comment = "$ exit ", " # thanks for scrolling \u2014 let's build something that thinks."
    mcw = 14 * 0.6
    x0 = W / 2 - (len(cmd) + len(comment)) * mcw / 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Thanks for visiting">
<style>.mono {{ font-family: {MONO}; }}</style>
<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity=".35"/>
</linearGradient><mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>
<g mask="url(#m)">{''.join(paths)}</g>
{mono_text(x0, 46, cmd, t['c3'], mcw, 14, ' font-weight="700"')}
{mono_text(x0 + len(cmd) * mcw, 46, comment, t['muted'], mcw, 14)}
<rect x="{f(x0 + (len(cmd) + len(comment)) * mcw + 4)}" y="34" width="{f(mcw)}" height="16" fill="{t['c3']}">
  <animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/>
</rect>
</svg>
"""


def main():
    print("Building profile assets ->", OUT)
    for name, theme in THEMES.items():
        write(f"hero-{name}.svg", build_hero(theme))
        write(f"terminal-{name}.svg", build_terminal(theme))
        write(f"divider-{name}.svg", build_divider(theme))
        write(f"footer-{name}.svg", build_footer(theme))


if __name__ == "__main__":
    main()
