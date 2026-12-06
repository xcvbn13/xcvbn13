#!/usr/bin/env python3
"""Generate assets/stats.svg from public GitHub data. Stdlib only."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"
USER = os.environ.get("GH_USER", "xcvbn13")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_COLORS = {
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572A5",
    "Java": "#b07219", "C++": "#f34b7d", "C": "#8a8a8a", "C#": "#178600",
    "Go": "#00ADD8", "Rust": "#dea584", "Ruby": "#c23b2e", "PHP": "#7a86b8",
    "Shell": "#89e051", "HTML": "#e34c26", "CSS": "#663399", "Kotlin": "#A97BFF",
    "Swift": "#F05138", "Dart": "#00B4AB", "Vue": "#41b883", "Lua": "#5a5ae6",
}
DEFAULT_COLOR = "#8a8a8a"


def fmt(n):
    n = int(n)
    if n >= 1_000_000:
        return f"{n / 1e6:.1f}M".replace(".0M", "M")
    if n >= 1000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return str(n)


def _get(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    user = _get(f"{API}/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = _get(f"{API}/users/{USER}/repos?per_page=100&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    return user, repos


def summarize(user, repos):
    owned = [r for r in repos if not r.get("fork")]
    counts = {}
    for r in owned:
        lang = r.get("language")
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    total = sum(counts.values()) or 1
    langs = [
        (name, pct) for name, n in sorted(counts.items(), key=lambda x: -x[1])[:5]
        for pct in [n / total * 100]
    ]
    return {
        "repos": user.get("public_repos", len(owned)),
        "stars": sum(r.get("stargazers_count", 0) for r in owned),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "langs": langs,
    }


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(s):
    W, H = 820, 214
    cells = [
        ("Repositories", fmt(s["repos"])),
        ("Stars", fmt(s["stars"])),
        ("Followers", fmt(s["followers"])),
        ("Following", fmt(s["following"])),
    ]
    left = []
    for i, (label, value) in enumerate(cells):
        x = 28 + i * 118
        left.append(
            f'<text x="{x}" y="96" fill="#f0f0f0" font-size="26" font-weight="600">{value}</text>'
            f'<text x="{x}" y="116" fill="#9a9a9a" font-size="11">{label}</text>'
        )

    rows = []
    for i, (name, pct) in enumerate(s["langs"]):
        y = 64 + i * 28
        color = LANG_COLORS.get(name, DEFAULT_COLOR)
        w = max(2, round(292 * pct / 100))
        rows.append(
            f'<text x="486" y="{y}" fill="#e0e0e0" font-size="12">{esc(name)}</text>'
            f'<text x="792" y="{y}" fill="#9a9a9a" font-size="12" text-anchor="end">{pct:.0f}%</text>'
            f'<rect x="486" y="{y + 6}" width="292" height="5" rx="2.5" fill="#2a2a2a"/>'
            f'<rect x="486" y="{y + 6}" width="{w}" height="5" rx="2.5" fill="{color}"/>'
        )
    if not rows:
        rows.append('<text x="486" y="64" fill="#9a9a9a" font-size="12">No language data</text>')

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="GitHub statistics for {esc(USER)}">'
        f'<rect width="{W}" height="{H}" rx="12" fill="#161616"/>'
        f'<text x="28" y="36" fill="#9a9a9a" font-size="11" letter-spacing="1.5">GITHUB STATISTICS</text>'
        f'<text x="486" y="36" fill="#9a9a9a" font-size="11" letter-spacing="1.5">TOP LANGUAGES</text>'
        f'<line x1="462" y1="24" x2="462" y2="{H - 24}" stroke="#2a2a2a" stroke-width="1"/>'
        + "".join(left)
        + "".join(rows)
        + f'<text x="28" y="{H - 14}" fill="#5f5f5f" font-size="10">updated {stamp}</text>'
        + "</svg>"
    )


def main():
    if "--selftest" in sys.argv:
        sample = {
            "public_repos": 25, "followers": 12, "following": 8,
            "repos": [
                {"fork": False, "stargazers_count": 40, "language": "JavaScript"},
                {"fork": False, "stargazers_count": 5, "language": "Python"},
                {"fork": True, "stargazers_count": 999, "language": "C"},
                {"fork": False, "stargazers_count": 1, "language": "Python"},
            ],
        }
        s = summarize(sample, sample["repos"])
        assert s["stars"] == 46, s["stars"]          # forks excluded
        assert s["langs"][0][0] == "Python", s["langs"]
        assert abs(s["langs"][0][1] - 66.66) < 0.1, s["langs"]
        assert "46" in svg(s) and "Python" in svg(s)
        print("selftest OK")
        return

    user, repos = fetch()
    s = summarize(user, repos)
    out = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg(s))
    print(f"wrote {out}: {s}")


if __name__ == "__main__":
    main()
