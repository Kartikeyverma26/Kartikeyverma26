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
    cards = []
    featured = sorted(cfg["projects"], reverse=True,
                      key=lambda item: by_id.get(item["id"], {}).get("pushed_at", ""))
    for project in featured:
        repo = by_id.get(project["id"])
        if not repo:
            continue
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
    if 1505425997 in by_id:
        lines += ['<p align="center">',
                  '  <a href="https://myportfolio-silk-nine-11.vercel.app/">'
                  '<img src="assets/portfolio.svg" width="100%" '
                  'alt="Open my portfolio and try the interactive project demos."></a>',
                  '</p>']
    return "\n".join([*lines, END])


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
        print("Updated featured links and project order.")
    else:
        print("README already current.")


if __name__ == "__main__":
    main()
