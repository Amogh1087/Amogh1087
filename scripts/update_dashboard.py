#!/usr/bin/env python3
"""Regenerate assets/id-dashboard.svg from GitHub data, retaining last-good values."""
import datetime
import json
import os
import pathlib
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = "Amogh1087"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "id-dashboard.svg"
STATE = ROOT / "data" / "dashboard-state.json"


def get(url, body=None):
    headers = {"User-Agent": USER, "Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def attempt(name, fn):
    try:
        return fn()
    except Exception as exc:
        print(f"{name} unavailable; retaining last successful value: {exc}", file=sys.stderr)
        return None


def owned_nonfork_repos():
    repos, page = [], 1
    while True:
        batch = get(
            f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}"
        )
        repos.extend(batch)
        if len(batch) < 100:
            return [repo for repo in repos if not repo.get("fork", False)]
        page += 1


def contributions():
    query = (
        'query{user(login:"%s"){contributionsCollection'
        '{contributionCalendar{totalContributions}}}}' % USER
    )
    result = get("https://api.github.com/graphql", {"query": query})
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def languages(repos):
    totals = {}
    for repo in repos:
        values = get(repo["languages_url"])
        for language, byte_count in values.items():
            totals[language] = totals.get(language, 0) + byte_count
    size = sum(totals.values())
    if not size:
        return []
    return [
        (name, amount / size)
        for name, amount in sorted(totals.items(), key=lambda item: -item[1])[:4]
    ]


def collect():
    """Return only successful values; absent keys must retain cached values."""
    fresh = {}
    account = attempt("public repository count", lambda: get(f"https://api.github.com/users/{USER}"))
    if account is not None and "public_repos" in account:
        fresh["repos"] = account["public_repos"]

    contribution_total = attempt("contributions (past year)", contributions)
    if contribution_total is not None:
        fresh["contrib"] = contribution_total

    repos = attempt("owned repository list", owned_nonfork_repos)
    if repos is not None:
        fresh["stars"] = sum(repo.get("stargazers_count", 0) for repo in repos)
        language_data = attempt("language totals", lambda: languages(repos))
        if language_data is not None:
            fresh["langs"] = language_data
    return fresh


def load_state():
    if not STATE.exists():
        return {"stats": {"repos": None, "contrib": None, "stars": None, "langs": None}, "updated": ""}
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
        stats = state.get("stats", {})
        return {
            "stats": {
                "repos": stats.get("repos"),
                "contrib": stats.get("contrib"),
                "stars": stats.get("stars"),
                "langs": stats.get("langs"),
            },
            "updated": state.get("updated", ""),
        }
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read dashboard state {STATE}: {exc}") from exc


def text(x, y, value, size, fill="#f5f5f5", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(value))}</text>'


def ridge(k):
    import math
    points = []
    for x in range(-116, 117, 4):
        a = abs(x)
        y = -86 + k * 27 + 1.45 * a ** .98 + min(a / 26, 1) * 5 * math.sin(x / 8 + k * 1.7)
        if y <= 92:
            points.append(f"{x},{y:.1f}")
    return "M" + " L".join(points)


def render(stats, updated):
    bold, middle = 'font-weight="725"', 'text-anchor="middle"'
    body = text(84, 160, "Amogh Pitake", 54, extra=bold)
    body += text(84, 208, "Student", 32, "#ff4f8b")
    body += text(84, 262, "@Amogh1087", 32, "#2bd9ff")
    body += text(84, 304, "Pune, India", 28, "#d5d4e3")
    peak = "".join(
        f'<path d="{ridge(k)}" stroke="{"#ff4f8b" if k % 2 else "#2bd9ff"}" opacity="{1 - k * .15:.2f}"/>'
        for k in range(5)
    )
    body += f'<g transform="translate(610 250) scale(.8)" fill="none" stroke-width="3.5"><circle class="ring" r="132" stroke="url(#d-g)" stroke-dasharray="2 12" stroke-width="6"/>{peak}</g>'

    cards = [
        ("repos", "Public", "repositories"),
        ("contrib", "Contributions,", "past year"),
        ("stars", "Stars on", "own repos"),
    ]
    for index, (key, first, second) in enumerate(cards):
        x, value = 84 + index * 214, stats[key]
        body += f'<rect x="{x}" y="386" width="204" height="152" rx="18" fill="#0b0a17" stroke="#2bd9ff" stroke-opacity=".3"/>'
        shown = "Unavailable" if value is None else f"{value:,}"
        body += text(x + 102, 446, shown, 28 if value is None else 48,
                     "#9d9bb8" if value is None else "#f5f5f5", f"{bold} {middle}")
        body += text(x + 102, 486, first, 24, "#d5d4e3", middle)
        body += text(x + 102, 516, second, 24, "#d5d4e3", middle)

    body += text(84, 592, "Most-used languages", 30, extra=bold)
    if stats["langs"] is None:
        body += text(84, 636, "Unavailable", 26, "#9d9bb8")
    elif not stats["langs"]:
        body += text(84, 636, "No language data yet", 26, "#9d9bb8")
    else:
        x = 84.0
        shown_total = sum(percent for _, percent in stats["langs"])
        colors = ["#2bd9ff", "#ff4f8b", "#f5f5f5", "#8b7cff"]
        for index, (name, percent) in enumerate(stats["langs"]):
            width = 632 * percent / shown_total
            body += f'<rect x="{x:.1f}" y="612" width="{width:.1f}" height="14" fill="{colors[index]}"/>'
            x += width
            lx, ly = 84 + (index % 2) * 320, 664 + (index // 2) * 36
            body += f'<circle cx="{lx + 7}" cy="{ly - 8}" r="7" fill="{colors[index]}"/>'
            body += text(lx + 24, ly, f"{name} {percent:.1%}", 25)

    body += text(84, 728, "Stars and languages: own non-fork repos. May include team code.",
                 20, "#9d9bb8", 'textLength="632" lengthAdjust="spacingAndGlyphs"')
    x = 84
    for index, character in enumerate("31121321123112213211312211231121"):
        width = int(character) * 3
        if index % 2 == 0:
            body += f'<rect x="{x}" y="748" width="{width}" height="36" fill="#f5f5f5" opacity=".6"/>'
        x += width + 2
    footer = "Awaiting first update" if not updated else f"Stats updated {updated}"
    body += text(716, 772, footer, 22, "#9d9bb8", 'text-anchor="end"')

    def spoken(value):
        return "unavailable" if value is None else value
    languages_text = ", ".join(name for name, _ in (stats["langs"] or [])) or "unavailable"
    accessible = escape(
        f"Amogh Pitake, student, Pune, India. Public repositories: {spoken(stats['repos'])}. "
        f"Contributions, past year: {spoken(stats['contrib'])}. Stars: {spoken(stats['stars'])}. "
        f"Languages: {languages_text}."
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 860" width="800" height="860" role="img" aria-label="{accessible}">
<defs><linearGradient id="d-g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#2bd9ff"/><stop offset="1" stop-color="#ff4f8b"/></linearGradient>
<linearGradient id="d-m" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f5f5f5"/><stop offset=".25" stop-color="#4b4a6a"/><stop offset=".5" stop-color="#2bd9ff"/><stop offset=".75" stop-color="#4b4a6a"/><stop offset="1" stop-color="#ff4f8b"/></linearGradient>
<linearGradient id="d-f"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".14"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="d-c"><rect x="44" y="72" width="712" height="750" rx="30"/></clipPath></defs>
<style>text{{font-family:system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}}
.drop{{animation:d-drop 1.6s ease-out both}}
.swing{{transform-origin:400px 0;animation:d-swing 6s ease-in-out 1.6s infinite}}
.foil{{animation:d-foil 7s ease-in-out 2s infinite}}
.ring{{animation:d-spin 40s linear infinite}}
@keyframes d-drop{{0%{{transform:translateY(-60px)}}55%{{transform:translateY(18px)}}72%{{transform:translateY(-8px)}}86%{{transform:translateY(3px)}}100%{{transform:translateY(0)}}}}
@keyframes d-swing{{0%,50%,100%{{transform:rotate(0deg)}}25%{{transform:rotate(1.7deg)}}75%{{transform:rotate(-1.7deg)}}}}
@keyframes d-foil{{0%{{transform:translateX(0)}}45%,100%{{transform:translateX(1150px)}}}}
@keyframes d-spin{{to{{transform:rotate(360deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<g class="drop"><g class="swing">
<path d="M370 0h60v82h-60z" fill="#ff4f8b"/>
<rect x="44" y="72" width="712" height="750" rx="30" fill="#141228" stroke="url(#d-m)" stroke-width="6"/>
<rect x="350" y="62" width="100" height="30" rx="10" fill="url(#d-m)"/>
{body}
<g clip-path="url(#d-c)"><path class="foil" d="M-220 72h170l-130 750h-170z" fill="url(#d-f)"/></g>
</g></g></svg>'''


def main():
    previous = load_state()
    fresh = collect()
    if not fresh and all(value is None for value in previous["stats"].values()):
        sys.exit("No dashboard data retrieved; no previous values exist. Existing files were left unchanged.")

    merged = dict(previous["stats"])
    merged.update(fresh)
    changed = merged != previous["stats"]
    updated = datetime.date.today().strftime("%d %b %Y") if changed else previous["updated"]
    state = {"stats": merged, "updated": updated}

    STATE.parent.mkdir(parents=True, exist_ok=True)
    state_text = json.dumps(state, indent=2, sort_keys=True) + "\n"
    svg_text = render(merged, updated)

    state_changed = not STATE.exists() or STATE.read_text(encoding="utf-8") != state_text
    svg_changed = not OUT.exists() or OUT.read_text(encoding="utf-8") != svg_text
    if not state_changed and not svg_changed:
        print("No dashboard data changed; preserving values and update date.")
        return

    STATE.write_text(state_text, encoding="utf-8")
    OUT.write_text(svg_text, encoding="utf-8")
    print(json.dumps({"updated": updated, "fresh_fields": sorted(fresh), "stats": merged}, indent=2))
    if len(fresh) < 4:
        print(f"Retained last-good values for: {', '.join(sorted(set(merged) - set(fresh)))}")


if __name__ == "__main__":
    main()
