#!/usr/bin/env python3
"""
Renders a neofetch-style GitHub stats card as SVG (dark + light).

    GITHUB_TOKEN=... python3 scripts/profile_card.py --user avinasx --out dist
    python3 scripts/profile_card.py --sample --out dist     # offline preview

Runs in GitHub Actions (see .github/workflows/profile-assets.yml) with the
built-in GITHUB_TOKEN -- no third-party stats service, no rate limits.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"

# language bar: top N languages by bytes + these, always (when present in public repos)
TOP_LANGS = 6
PINNED_LANGS = ["Go", "Rust"]

THEMES = {
    "dark": dict(bg0="#0d1117", bg1="#161b22", border="#30363d", fg="#e6edf3", muted="#8b949e",
                 c1="#a371f7", c2="#58a6ff", c3="#39d0d8", key="#ff7b72", ok="#3fb950"),
    "light": dict(bg0="#ffffff", bg1="#f6f8fa", border="#d0d7de", fg="#1f2328", muted="#59636e",
                  c1="#8250df", c2="#0969da", c3="#1b7c83", key="#cf222e", ok="#1a7f37"),
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    name login createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount forkCount
        languages(first: 25, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions
      totalIssueContributions totalPullRequestReviewContributions
      contributionCalendar { totalContributions }
    }
  }
}"""

ROBOT = [
    "        o        ",
    "        |        ",
    "  .-----+-----.  ",
    "  | .-.   .-. |  ",
    "  | |o|   |o| |  ",
    "  | '-'   '-' |  ",
    "  |   \\___/   |  ",
    "  '-----------'  ",
    " _|  [=====]  |_ ",
    "| |  [=====]  | |",
    "  '-----------'  ",
    "    |_|   |_|    ",
]

SAMPLE = {
    "name": "Avinash Kumar Shudhanshu", "login": "avinasx", "createdAt": "2016-12-01T00:00:00Z",
    "followers": {"totalCount": 42},
    "repositories": {"totalCount": 37, "nodes": [
        {"stargazerCount": 18, "forkCount": 4, "languages": {"edges": [
            {"size": 900, "node": {"name": "Python", "color": "#3572A5"}},
            {"size": 500, "node": {"name": "TypeScript", "color": "#3178c6"}},
            {"size": 300, "node": {"name": "JavaScript", "color": "#f1e05a"}},
            {"size": 180, "node": {"name": "Go", "color": "#00ADD8"}},
            {"size": 90, "node": {"name": "Shell", "color": "#89e051"}},
            {"size": 60, "node": {"name": "C++", "color": "#f34b7d"}}]}}]},
    "contributionsCollection": {"totalCommitContributions": 812, "totalPullRequestContributions": 64,
                                "totalIssueContributions": 21, "totalPullRequestReviewContributions": 30,
                                "contributionCalendar": {"totalContributions": 1024}},
}


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def uptime(created: str) -> str:
    start = datetime.fromisoformat(created.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    months = (now.year - start.year) * 12 + now.month - start.month - (now.day < start.day)
    y, m = divmod(max(months, 0), 12)
    return f"{y} year{'s' * (y != 1)}, {m} month{'s' * (m != 1)}"


def summarise(u: dict) -> dict:
    langs: dict[str, list] = {}
    stars = forks = 0
    for repo in u["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        forks += repo["forkCount"]
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or "#8b949e"])[0] += e["size"]
    total = sum(v[0] for v in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:TOP_LANGS]
    # pinned languages are always shown (with their real share), even if outside the top N
    for name in PINNED_LANGS:
        if name in langs and all(name != n for n, _ in top):
            top.append((name, langs[name]))
    top.sort(key=lambda kv: -kv[1][0])
    cc = u["contributionsCollection"]
    return dict(
        login=u["login"], name=u.get("name") or u["login"], uptime=uptime(u["createdAt"]),
        repos=u["repositories"]["totalCount"], stars=stars, forks=forks,
        followers=u["followers"]["totalCount"],
        commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
        issues=cc["totalIssueContributions"], reviews=cc["totalPullRequestReviewContributions"],
        contribs=cc["contributionCalendar"]["totalContributions"],
        langs=[(n, v[1], v[0] / total) for n, v in top],
    )


def mono(x, y, text, fill, cw, size, extra=""):
    if not text:
        return ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" class="m" '
            f'textLength="{len(text) * cw:.1f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve"{extra}>'
            f'{escape(text)}</text>')


def render(s: dict, t: dict) -> str:
    W, H = 900, 340
    size, cw, lh = 14, 8.4, 23
    parts = []

    # ascii robot (left)
    ax, ay = 34, 74
    for i, line in enumerate(ROBOT):
        parts.append(f'<g class="in" style="animation-delay:{i * 0.04:.2f}s">'
                     + mono(ax, ay + i * 21, line, "url(#brand)", cw, size, ' font-weight="700"') + "</g>")
    # antenna LED + eyes glow
    parts.append(f'<circle cx="{ax + 8.5 * cw:.1f}" cy="{ay - 5:.1f}" r="6" fill="{t["c3"]}" opacity=".35" class="pulse"/>')

    # info (right)
    ix, iy = 222, 56
    head = f"{s['login']}@github"
    rows = [
        [(s["login"], t["c2"]), ("@", t["fg"]), ("github", t["c2"])],
        [("-" * len(head), t["muted"])],
        [("Uptime", t["key"]), (": ", t["fg"]), (s["uptime"], t["fg"]), ("  (on GitHub)", t["muted"])],
        [("Repos", t["key"]), (": ", t["fg"]), (f"{s['repos']:,} public", t["fg"]),
         ("  \u2502  ", t["muted"]), ("Stars", t["key"]), (": ", t["fg"]), (f"{s['stars']:,}", t["fg"]),
         ("  \u2502  ", t["muted"]), ("Forks", t["key"]), (": ", t["fg"]), (f"{s['forks']:,}", t["fg"])],
        [("Followers", t["key"]), (": ", t["fg"]), (f"{s['followers']:,}", t["fg"])],
        [("Commits", t["key"]), (": ", t["fg"]), (f"{s['commits']:,}", t["fg"]), ("  (last 12 months)", t["muted"])],
        [("PRs", t["key"]), (": ", t["fg"]), (f"{s['prs']:,}", t["fg"]),
         ("  \u2502  ", t["muted"]), ("Reviews", t["key"]), (": ", t["fg"]), (f"{s['reviews']:,}", t["fg"]),
         ("  \u2502  ", t["muted"]), ("Issues", t["key"]), (": ", t["fg"]), (f"{s['issues']:,}", t["fg"])],
        [("Contributions", t["key"]), (": ", t["fg"]), (f"{s['contribs']:,}", t["ok"]), ("  (last 12 months)", t["muted"])],
    ]
    for r, segs in enumerate(rows):
        x = ix
        g = []
        for text, col in segs:
            g.append(mono(x, iy + r * lh, text, col, cw, size, ' font-weight="700"' if r == 0 else ""))
            x += len(text) * cw
        parts.append(f'<g class="in" style="animation-delay:{0.3 + r * 0.09:.2f}s">{"".join(g)}</g>')

    # language bar
    by = iy + len(rows) * lh - 6
    bw = W - ix - 40
    x = ix
    bar = []
    for name, col, frac in s["langs"]:
        w = max(bw * frac, 3)
        bar.append(f'<rect x="{x:.1f}" y="{by}" width="{w:.1f}" height="10" fill="{col}"/>')
        x += w
    parts.append(f'<g class="in" style="animation-delay:1.3s"><clipPath id="bar"><rect x="{ix}" y="{by}" width="{bw}" height="10" rx="5"/></clipPath>'
                 f'<g clip-path="url(#bar)">{"".join(bar)}</g></g>')
    # legend
    lx, ly = ix, by + 30
    legend = []
    for name, col, frac in s["langs"]:
        label = f"{name} {frac * 100:.1f}%"
        item_w = 15 + len(label) * 7.2
        if lx + item_w > W - 30:  # wrap to a second row
            lx, ly = ix, ly + 20
        legend.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{col}"/>'
                      + mono(lx + 15, ly, label, t["muted"], 7.2, 12))
        lx += item_w + 22
    parts.append(f'<g class="in" style="animation-delay:1.45s">{"".join(legend)}</g>')

    # neofetch palette blocks
    pal = [t["key"], "#f0883e", "#e3b341", t["ok"], t["c3"], t["c2"], t["c1"], t["muted"]]
    px, py = ix, ly + 22
    blocks = "".join(f'<rect x="{px + i * 30}" y="{py}" width="26" height="14" rx="3" fill="{c}"/>' for i, c in enumerate(pal))
    parts.append(f'<g class="in" style="animation-delay:1.6s">{blocks}</g>')

    stamp = datetime.now(timezone.utc).strftime("updated %Y-%m-%d %H:%M UTC \u00b7 rendered by github actions")
    parts.append(mono(W - 24 - len(stamp) * 6.6, H - 16, stamp, t["muted"], 6.6, 11, ' opacity=".8"'))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(s['login'])} GitHub stats: {s['repos']} repos, {s['stars']} stars, {s['contribs']} contributions in the last year</title>
<style>
.m {{ font-family: {MONO}; }}
.in {{ animation: in .6s cubic-bezier(.2,.7,.2,1) both; }}
.pulse {{ animation: pulse 1.8s ease-in-out infinite; }}
@keyframes in {{ from {{ opacity: 0; transform: translateX(-8px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes pulse {{ 0%,100% {{ opacity: .15; }} 50% {{ opacity: .8; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<defs>
  <linearGradient id="brand" gradientUnits="userSpaceOnUse" x1="0" y1="60" x2="0" y2="330">
    <stop offset="0" stop-color="{t['c3']}"/><stop offset=".5" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c1']}"/>
  </linearGradient>
  <linearGradient id="top" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['c1']}"/><stop offset=".5" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c3']}"/>
  </linearGradient>
  <clipPath id="win"><rect width="{W}" height="{H}" rx="12"/></clipPath>
</defs>
<g clip-path="url(#win)">
  <rect width="{W}" height="{H}" fill="{t['bg0']}"/>
  <rect width="{W}" height="2" fill="url(#top)"/>
  <rect x="200" y="36" width="1" height="{H - 72}" fill="{t['border']}"/>
  {''.join(parts)}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t['border']}"/>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "avinasx"))
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample", action="store_true", help="render with sample data (offline)")
    a = ap.parse_args()

    if a.sample:
        data = SAMPLE
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("GITHUB_TOKEN is required (or pass --sample)")
        data = fetch(a.user, token)

    stats = summarise(data)
    os.makedirs(a.out, exist_ok=True)
    for name, theme in THEMES.items():
        path = os.path.join(a.out, f"profile-card-{name}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render(stats, theme))
        print("wrote", path)


if __name__ == "__main__":
    main()
