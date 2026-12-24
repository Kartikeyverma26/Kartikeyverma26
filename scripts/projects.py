"""Refresh only the project block in Readme.md using public GitHub metadata."""
import html
import json
import subprocess
from pathlib import Path

START = "<!-- projects:start -->"
END = "<!-- projects:end -->"


def repositories(owner):
    pages = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp",
        f"users/{owner}/repos?type=owner&per_page=100",
    ]))
    return [r for page in pages for r in page
            if r["owner"]["login"].lower() == owner.lower()
            and r["visibility"] == "public" and not r["fork"]
            and not r["archived"] and not r["disabled"]
            and r["name"].lower() != owner.lower() and r["pushed_at"]]


def render(cfg, repos):
    if not repos:
        raise ValueError("No public repositories returned. Keeping the existing README.")
    by_id = {r["id"]: r for r in repos}
    names = {}
    cards = []
    for project in cfg["projects"]:
        repo = by_id.get(project["id"])
        if not repo:
            continue
        names[repo["id"]] = project["name"]
        alt = html.escape(project["name"] + " - " + project["description"])
        card = project["card"]
        if not Path(card).is_file():
            raise FileNotFoundError(card)
        cards.append(f'  <a href="{repo["html_url"]}"><img src="{card}" width="49%" alt="{alt}"></a>')

    lines = [START]
    if cards:
        lines += ['<p align="center">',
                  '  <img src="assets/header-work.svg" width="100%" alt="Featured work">',
                  '</p>', '', '<p align="center">', *cards, '</p>', '']
    latest = sorted(repos, key=lambda r: (r["pushed_at"], r["id"]), reverse=True)[:6]
    labels = [names.get(r["id"], r["name"]) for r in latest]
    recent_panel(latest, labels)
    alt = html.escape("Recent pushes to " + ", ".join(labels))
    url = f'https://github.com/{cfg["username"]}?tab=repositories&amp;sort=updated'
    lines += ['<p align="center">',
              f'  <a href="{url}"><img src="profile/recent.svg" width="100%" alt="{alt}"></a>',
              '</p>', END]
    return "\n".join(lines)


def recent_panel(repos, labels):
    # Reuse the profile banner's embedded fonts, background and animated edge.
    banner = Path("assets/header-work.svg").read_text(encoding="utf-8")
    opening, rest = banner.split("<style>", 1)
    opening = opening.split('aria-label=')[0] + 'aria-label="Recent pushes">'
    opening = opening.replace("1200 64", "1200 228").replace('height="64"', 'height="228"')
    header, edge = rest.split('<rect y="61"', 1)
    header = header.replace('height="64"', 'height="228"').replace("~/featured-work", "~/recent-pushes")
    header = header.replace("Things I&#x27;ve built", "Last push in UTC")
    parts = [opening, "<style>", header]
    for i, (repo, label) in enumerate(zip(repos, labels)):
        x, y = 34 + 386 * (i % 3), 88 + 76 * (i // 3)
        short = label if len(label) <= 26 else label[:25] + "?"
        stamp = repo["pushed_at"][:16].replace("T", "  ")
        lang = (repo["language"] or "Other")[:18]
        parts.extend([
            f'<text x="{x}" y="{y}" class="sg" fill="#fff" font-size="23">{html.escape(short)}</text>',
            f'<circle cx="{x+5}" cy="{y+22}" r="4" fill="#d7ff3c"/>',
            f'<text x="{x+18}" y="{y+27}" class="in" fill="#b4b4d0" font-size="15">'
            f'{html.escape(lang)} &#183; {stamp}</text>',
        ])
    parts += ['<rect y="225"', edge.replace('height="62.5"', 'height="226.5"')]
    Path("profile/recent.svg").write_text("".join(parts), encoding="utf-8")


def main():
    path = Path("Readme.md")
    original = path.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1 or original.index(END) < original.index(START):
        raise ValueError("Missing or ambiguous README markers")
    cfg = json.loads(Path("profile.json").read_text(encoding="utf-8"))
    block = render(cfg, repositories(cfg["username"]))
    updated = original.split(START)[0] + block + original.split(END)[1]
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        print("Updated featured links and recent repositories.")
    else:
        print("README already current.")


if __name__ == "__main__":
    main()
