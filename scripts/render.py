"""Render a "Most Used Languages" card for a GitHub profile README."""

import json
import os
import urllib.request
from html import escape
from textwrap import dedent, indent

USERNAME = "john-fotis"
EXCLUDE_REPOS = {
    "john-fotis",
    "john-fotis.github.io",
    "github-readme-stats",
    "MyProject",
    "Database-design-and-usage",
    "Vaccination-Monitor-Lockdown-1",
    "Vaccination-Monitor-Lockdown-2",
    "Vaccination-Monitor-Lockdown-3",
    "OOP1",
    "OOP2",
    "OOP3",
    "OOP4",
    "OS1",
    "OS2",
    "Parallel-Programming",
    "MIPS-Pipeline-Analysis",
    "MIPS-Cache-Analysis",
    "Civil-Protection",
    "MQTT-Project",
    "Indoor-Path-Loss-Analysis",
}
TOP_N = 6

# Colors as defined by GitHub Linguist.
LANG_COLORS = {
    "YAML": "#cb171e",
    "Go": "#00ADD8",
    "Shell": "#89e051",
    "Python": "#3572A5",
    "HCL": "#844FBA",
    "Dockerfile": "#384d54",
    "C++": "#f34b7d",
    "C": "#555555",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Jinja": "#a52a22",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Makefile": "#427819",
}
DEFAULT_COLOR = "#858585"

# Card layout, in SVG units.
WIDTH = 300
PADDING = 25
BAR_WIDTH = WIDTH - 2 * PADDING
COLUMN_GAP = 150
ROW_GAP = 25

STYLE = dedent(
    """\
    .header {
      font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #e683d9;
      animation: fadeIn 0.8s ease-in-out forwards;
    }
    @supports (-moz-appearance: auto) { .header { font-size: 15.5px; } }
    .lang-name { font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: #e5eef5; }
    .stagger { opacity: 0; animation: fadeIn 0.3s ease-in-out forwards; }
    #rect-mask rect { animation: slideIn 1s ease-in-out forwards; }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes slideIn { from { width: 0; } }
    """
)


def gh_get(url: str):
    """Return the decoded JSON of a GitHub API GET request.

    Uses the GITHUB_TOKEN environment variable, when set, to authenticate.
    """
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def fetch_language_totals() -> dict[str, int]:
    """Sum the bytes per language over the user's own, non-excluded repositories."""
    totals: dict[str, int] = {}
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?per_page=100&type=owner&page={page}"
        )
        repos = gh_get(url)
        if not repos:
            return totals
        for repo in repos:
            if repo.get("fork") or repo["name"] in EXCLUDE_REPOS:
                continue
            for lang, size in gh_get(repo["languages_url"]).items():
                totals[lang] = totals.get(lang, 0) + size
        page += 1


def render_bar(langs: list[tuple[str, int]], total: int) -> str:
    """Return the stacked progress bar, clipped to rounded ends by a mask."""
    lines = [
        '<mask id="rect-mask">',
        f'  <rect x="0" y="0" width="{BAR_WIDTH}" height="8" rx="5" fill="white"/>',
        "</mask>",
    ]
    offset = 0.0
    for lang, size in langs:
        share = round(size / total * BAR_WIDTH, 2)
        # Widen small segments as the original does; the next one paints over the excess.
        width = share + 10 if share < 10 else share
        color = LANG_COLORS.get(lang, DEFAULT_COLOR)
        lines.append(
            f'<rect mask="url(#rect-mask)" x="{offset:.2f}" y="0" '
            f'width="{width:.2f}" height="8" fill="{color}"/>'
        )
        offset += share
    return "\n".join(lines)


def render_legend(langs: list[tuple[str, int]], total: int, rows: int) -> str:
    """Return the two-column legend, filled top to bottom, then left to right."""
    lines = []
    for idx, (lang, size) in enumerate(langs):
        col, row = divmod(idx, rows)
        color = LANG_COLORS.get(lang, DEFAULT_COLOR)
        lines += [
            f'<g transform="translate({col * COLUMN_GAP}, {row * ROW_GAP})">',
            f'  <g class="stagger" style="animation-delay: {(row + 3) * 150}ms">',
            f'    <circle cx="5" cy="6" r="5" fill="{color}"/>',
            f'    <text x="15" y="10" class="lang-name">{escape(lang)} {size / total:.2%}</text>',
            "  </g>",
            "</g>",
        ]
    return "\n".join(lines)


def render_svg(totals: dict[str, int], out_path: str = "assets/languages.svg") -> None:
    """Write the card for the TOP_N largest languages to out_path."""
    langs = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:TOP_N]
    total = sum(size for _, size in langs) or 1
    rows = (len(langs) + 1) // 2
    height = 90 + rows * ROW_GAP

    lines = [
        f'<svg width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" fill="none"',
        '     xmlns="http://www.w3.org/2000/svg">',
        "  <style>",
        indent(STYLE.rstrip(), " " * 4),
        "  </style>",
        f'  <rect x="0.375" y="0.375" rx="3.75" width="{WIDTH - 0.75}" height="{height - 0.75}"'
        ' fill="#193549" stroke="#e1e4e8" stroke-width="0.75"/>',
        f'  <text x="{PADDING}" y="35" class="header">Most Used Languages</text>',
        f'  <g transform="translate({PADDING}, 55)">',
        indent(render_bar(langs, total), " " * 4),
        '    <g transform="translate(0, 25)">',
        indent(render_legend(langs, total, rows), " " * 6),
        "    </g>",
        "  </g>",
        "</svg>",
    ]
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    render_svg(fetch_language_totals())
