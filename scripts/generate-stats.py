"""Generate the light and dark GitHub stats cards shown in the profile README.

Usage: GITHUB_TOKEN=... python3 scripts/generate-stats.py
"""

import json
import os
import urllib.request
from pathlib import Path

USER = "goldbergyoni"
EXTRA_REPOS = [("practicajs", "practica")]
TOP_REPOS_COUNT = 4
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "light": {"bg": "#ffffff", "border": "#d0d7de", "text": "#1f2328", "muted": "#656d76", "accent": "#0d9488", "track": "#eef2f4"},
    "dark": {"bg": "#0d1117", "border": "#30363d", "text": "#e6edf3", "muted": "#8d96a0", "accent": "#2dd4bf", "track": "#21262d"},
}

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def graphql(query, variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        body = json.load(response)
    if "errors" in body:
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_stats():
    query = """query($login: String!, $cursor: String) {
      user(login: $login) {
        followers { totalCount }
        repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
          nodes { name stargazerCount forkCount }
          pageInfo { hasNextPage endCursor }
        }
      }
    }"""
    repos, cursor = [], None
    while True:
        user = graphql(query, {"login": USER, "cursor": cursor})["user"]
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    extra_query = "query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { name stargazerCount forkCount } }"
    extras = [graphql(extra_query, {"owner": owner, "name": name})["repository"] for owner, name in EXTRA_REPOS]

    all_repos = repos + extras
    return {
        "stars": sum(r["stargazerCount"] for r in all_repos),
        "forks": sum(r["forkCount"] for r in all_repos),
        "followers": user["followers"]["totalCount"],
        "repos": len(repos),
        "top": sorted(all_repos, key=lambda r: -r["stargazerCount"])[:TOP_REPOS_COUNT],
    }


def short(n):
    return f"{n / 1000:.1f}K" if n >= 1000 else str(n)


def star_label(n):
    return f"{n / 1000:.1f}K" if n >= 10000 else f"{n:,}"


def render(stats, c):
    max_stars = stats["top"][0]["stargazerCount"]
    rows = ""
    for i, repo in enumerate(stats["top"]):
        y = 78 + i * 44
        width = max(6, round(340 * repo["stargazerCount"] / max_stars))
        rows += (
            f'<text x="420" y="{y}" class="l">{repo["name"]}</text>'
            f'<text x="760" y="{y}" class="l" text-anchor="end" font-weight="600">★ {star_label(repo["stargazerCount"])}</text>'
            f'<rect x="420" y="{y + 9}" width="340" height="6" rx="3" fill="{c["track"]}"/>'
            f'<rect x="420" y="{y + 9}" width="{width}" height="6" rx="3" fill="{c["accent"]}"/>\n'
        )
    total = f"{stats['stars'] // 1000}K+"
    small = [(40, short(stats["forks"]), "FORKS"), (160, short(stats["followers"]), "FOLLOWERS"), (280, str(stats["repos"]), "REPOS")]
    small_svg = "".join(
        f'<text x="{x}" y="190" font-size="26" font-weight="700">{value}</text><text x="{x}" y="214" class="m">{label}</text>'
        for x, value, label in small
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="250" viewBox="0 0 800 250" role="img" aria-label="GitHub stats: {stats['stars']:,} stars, {stats['forks']:,} forks, {stats['followers']:,} followers">
<style>text{{font-family:{FONT};fill:{c['text']}}} .l{{font-size:13px}} .m{{font-size:12px;fill:{c['muted']};letter-spacing:.06em}} .big{{fill:{c['accent']}}}</style>
<rect x="0.5" y="0.5" width="799" height="249" rx="14" fill="{c['bg']}" stroke="{c['border']}"/>
<text x="40" y="52" class="m">STARS ACROSS ALL REPOSITORIES</text>
<text x="38" y="118" font-size="64" font-weight="700" class="big">{total}</text>
<line x1="40" y1="150" x2="360" y2="150" stroke="{c['border']}"/>
{small_svg}
<line x1="390" y1="36" x2="390" y2="214" stroke="{c['border']}"/>
<text x="420" y="52" class="m">TOP REPOSITORIES</text>
{rows}</svg>
"""


def main():
    stats = fetch_stats()
    OUTPUT_DIR.mkdir(exist_ok=True)
    for theme, colors in THEMES.items():
        suffix = "" if theme == "light" else "-dark"
        (OUTPUT_DIR / f"github-stats{suffix}.svg").write_text(render(stats, colors))
    print(f"stars={stats['stars']} forks={stats['forks']} followers={stats['followers']} repos={stats['repos']}")


if __name__ == "__main__":
    main()
