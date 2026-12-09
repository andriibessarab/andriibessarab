"""Builds the profile README: a chip pinout (socials left, projects right) plus a
characteristics table with GitHub stats. The image is cut into strips so every pin
links somewhere. Edit SOCIALS / PROJECTS below; everything else is generated.

    python build.py          # real stats (needs GH_TOKEN env var)
    python build.py --fake   # sample numbers, no network
"""

import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

USER = "andriibessarab"

# (pin label, link). Top to bottom; both lists must have the same length.
SOCIALS = [
    ("RESUME", "https://andriibessarab.com/resumes/resume.pdf"),
    ("WEBSITE", "https://andriibessarab.com"),
    ("LINKEDIN", "https://www.linkedin.com/in/andriibessarab/"),
    ("EMAIL", "mailto:contact@andriibessarab.com"),
    ("NC", None),
    ("GND", None),
]
PROJECTS = [
    ("QUADRUPED-ROBOT", "quad-quad-bot"),
    ("DRONE-PROJECT", "drone-project"),
    ("SKEWBOT", "skewbot"),
    ("OPERATOR BOARD", "frc-team-4951-reefscape-operator-board-firmware"),
    ("GRABGAZE", "grabgaze"),
    ("SORTIFY", "sortify"),
]

ROOT = Path(__file__).parent
OUT = ROOT / "assets"

W = 900            # drawing width
SCALE = 840 / W    # rendered width on GitHub
PIN0, STEP = 85, 45
N = len(SOCIALS)
CHIP_TOP = PIN0 - 20
CHIP_BOT = PIN0 + STEP * (N - 1) + 20
TABLE_Y = CHIP_BOT + 45
H = TABLE_Y + 170

# Fixed colors per theme; GitHub picks the set matching its own theme via <picture>.
THEMES = {
    "dark": "--fg:#c9d1d9; --dim:#7d8590; --line:#30363d; --acc:#3fb950; --link:#4493f8;",
    "light": "--fg:#1f2328; --dim:#656d76; --line:#d0d7de; --acc:#1a7f37; --link:#0969da;",
}
STYLE = """<style>
    svg { %s }
    text { fill:var(--fg); font-size:14px; font-family:'JetBrains Mono', Consolas, Menlo, 'DejaVu Sans Mono', monospace; }
    .dim { fill:var(--dim); } .acc { fill:var(--acc); } .b { font-weight:700; } .s { font-size:12px; }
    .lnk { fill:var(--link); text-decoration:underline; }
    .ln { stroke:var(--line); stroke-width:1; } .pin { stroke:var(--fg); stroke-width:2; }
    .chip { fill:none; stroke:var(--fg); stroke-width:2; }
  </style>"""


# ---------- stats ----------

def api(url, token, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", f"bearer {token}")
    req.add_header("User-Agent", "profile-readme-build")
    with urllib.request.urlopen(req) as r:
        return r.status, (json.loads(r.read() or b"null"))


def real_stats():
    token = os.environ["GH_TOKEN"]
    q = """query($u:String!){ user(login:$u){ createdAt
          repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false, first:100){ totalCount nodes{ name } }
          contributionsCollection{ totalCommitContributions } } }"""
    _, d = api("https://api.github.com/graphql", token, {"query": q, "variables": {"u": USER}})
    u = d["data"]["user"]

    loc = 0
    for repo in u["repositories"]["nodes"]:
        url = f"https://api.github.com/repos/{USER}/{repo['name']}/stats/contributors"
        for _ in range(6):  # GitHub answers 202 while it computes the stats
            status, data = api(url, token)
            if status == 200:
                break
            time.sleep(5)
        for c in data or []:
            if (c.get("author") or {}).get("login", "").lower() == USER:
                loc += sum(w["a"] - w["d"] for w in c["weeks"])

    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    years = (dt.datetime.now(dt.timezone.utc) - created).days / 365.25
    return {
        "commits": f"{u['contributionsCollection']['totalCommitContributions']:,}",
        "repos": str(u["repositories"]["totalCount"]),
        "loc": f"{loc:,}",
        "uptime": f"{years:.1f}",
    }


FAKE = {"commits": "1,204", "repos": "24", "loc": "182,440", "uptime": "6.3"}


# ---------- drawing ----------

def drawing(stats):
    t = []
    a = t.append
    a(f'<text x="290" y="{CHIP_TOP - 13}" text-anchor="end" class="dim s">SOCIALS</text>')
    a(f'<text x="610" y="{CHIP_TOP - 13}" class="dim s">PROJECTS</text>')
    a(f'<path class="chip" d="M330 {CHIP_TOP} H436 A14 14 0 0 0 464 {CHIP_TOP} H570 V{CHIP_BOT} H330 Z"/>')
    a(f'<circle cx="366" cy="{PIN0}" r="4" class="acc"/>')
    mid = (CHIP_TOP + CHIP_BOT) / 2
    a(f'<text x="450" y="{mid}" text-anchor="middle" class="b lnk" style="font-size:18px">ANDRII-B1</text>')
    a(f'<text x="450" y="{mid + 22}" text-anchor="middle" class="dim s">MECHATRONICS · UWATERLOO</text>')

    for i, ((sl, slink), (pl, _)) in enumerate(zip(SOCIALS, PROJECTS)):
        y = PIN0 + STEP * i
        lcls = ' class="lnk"' if slink else ' class="dim"'
        a(f'<line x1="300" y1="{y}" x2="330" y2="{y}" class="pin"/>'
          f'<text x="340" y="{y + 5}" class="dim s">{i + 1}</text>'
          f'<text x="290" y="{y + 5}" text-anchor="end"{lcls}>{sl}</text>')
        a(f'<line x1="570" y1="{y}" x2="600" y2="{y}" class="pin"/>'
          f'<text x="560" y="{y + 5}" text-anchor="end" class="dim s">{2 * N - i}</text>'
          f'<text x="610" y="{y + 5}" class="lnk">{pl}</text>')

    y = TABLE_Y
    a(f'<text x="40" y="{y}" class="b">CHARACTERISTICS</text>')
    a(f'<line x1="40" y1="{y + 12}" x2="860" y2="{y + 12}" class="ln"/>')
    a(f'<text x="40" y="{y + 32}" class="dim s">PARAMETER</text><text x="440" y="{y + 32}" class="dim s">SYMBOL</text>'
      f'<text x="620" y="{y + 32}" class="dim s">VALUE</text><text x="760" y="{y + 32}" class="dim s">UNIT</text>')
    a(f'<line x1="40" y1="{y + 42}" x2="860" y2="{y + 42}" class="ln"/>')
    rows = [
        ("Commits, last 12 months", "N_COMMIT", stats["commits"], "—"),
        ("Public repositories", "N_REPO", stats["repos"], "—"),
        ("Lines of code", "LOC", stats["loc"], "lines"),
        ("Uptime, on GitHub", "t_UP", stats["uptime"], "years"),
    ]
    for k, (p, s, v, unit) in enumerate(rows):
        ry = y + 64 + 24 * k
        a(f'<text x="40" y="{ry}">{p}</text><text x="440" y="{ry}" class="dim">{s}</text>'
          f'<text x="620" y="{ry}" class="acc">{v}</text><text x="760" y="{ry}" class="dim">{unit}</text>')
    a(f'<line x1="40" y1="{y + 152}" x2="860" y2="{y + 152}" class="ln"/>')
    return "\n  ".join(t)


def svg(body, theme, x, y, w, h):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * SCALE:.0f}" height="{h * SCALE:.0f}" '
            f'viewBox="{x} {y} {w} {h}">\n  {STYLE % THEMES[theme]}\n  {body}\n</svg>\n')


def build(stats):
    body = drawing(stats)
    v = hashlib.sha1(body.encode()).hexdigest()[:8]  # in file names: GitHub's redirect drops query strings
    for theme in THEMES:
        (OUT / theme).mkdir(parents=True, exist_ok=True)
        for old in (OUT / theme).glob("*.svg"):  # drop last build's files
            old.unlink()

    def piece(name, x, y, w, h, link=None):
        for theme in THEMES:
            (OUT / theme / f"{name}-{v}.svg").write_text(svg(body, theme, x, y, w, h), encoding="utf-8")
        html = (f'<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/{name}-{v}.svg">'
                f'<img src="assets/dark/{name}-{v}.svg" width="{w / W * 100:.3f}%" align="top"></picture>')
        return f'<a href="{link}">{html}</a>' if link else html

    piece("full", 0, 0, W, H)
    profile = f"https://github.com/{USER}"
    top_h = PIN0 - STEP // 2
    rows_bot = PIN0 + STEP * N - STEP // 2
    lines = ['<h6 align="center">', piece("top", 0, 0, W, top_h) + "<br>"]

    # each pin row is cut in three: socials pin | chip body | projects pin
    cols = [(0, 295), (295, 310), (605, 295)]  # cut in empty space
    for i, ((_, slink), (_, repo)) in enumerate(zip(SOCIALS, PROJECTS)):
        y = PIN0 + STEP * i - STEP // 2
        links = (slink, profile, f"{profile}/{repo}")
        lines.append("".join(piece(f"{c}{i}", x, y, w, STEP, link)
                             for c, (x, w), link in zip("lcr", cols, links)) + "<br>")

    lines.append(piece("bottom", 0, rows_bot, W, H - rows_bot))
    lines.append("</h6>")
    lines.append("")
    lines.append("![](https://komarev.com/ghpvc/?username=andriibessarab&color=blue)")
    (ROOT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build(FAKE if "--fake" in sys.argv else real_stats())
