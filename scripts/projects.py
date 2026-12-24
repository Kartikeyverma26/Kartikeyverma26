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
    lines += ["## Recently updated repositories", "",
              "| Project | Primary language | Last push (UTC) |",
              "| --- | --- | --- |"]
    latest = sorted(repos, key=lambda r: (r["pushed_at"], r["id"]), reverse=True)
    for repo in latest[:6]:
        name = html.escape(names.get(repo["id"], repo["name"]))
        pushed = repo["pushed_at"][:16].replace("T", " ")
        language = html.escape(repo["language"] or "Other")
        lines.append(f'| <a href="{repo["html_url"]}">{name}</a> | {language} | {pushed} |')
    return "\n".join([*lines, "", END])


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
