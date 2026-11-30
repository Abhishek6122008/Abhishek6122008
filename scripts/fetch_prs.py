"""Merged + open PRs to other people's public repos -> data/prs.json, and the
"Open-source PRs" section of README.md (between the OSS-PRS markers).
Uses GITHUB_TOKEN when present (CI) to avoid the anonymous search limit."""
import os
import re
from collections import Counter

import requests

from common import ROOT, save
from config import USERNAME

API = "https://api.github.com"
START = "<!-- OSS-PRS:START -->"
END = "<!-- OSS-PRS:END -->"


def search(s, state):
    q = f"author:{USERNAME} type:pr is:public -user:{USERNAME} {state}"
    items, page = [], 1
    while True:
        r = s.get(f"{API}/search/issues", params={"q": q, "per_page": 100, "page": page, "sort": "created", "order": "desc"}, timeout=30)
        r.raise_for_status()
        batch = r.json()["items"]
        items += batch
        if len(batch) < 100 or page == 10:
            return items
        page += 1


def slim(it, date_key):
    repo = "/".join(it["repository_url"].split("/")[-2:])
    date = (it.get("pull_request") or {}).get(date_key) or it.get(date_key) or it["created_at"]
    return {"repo": repo, "number": it["number"], "title": it["title"], "url": it["html_url"],
            "draft": it.get("draft", False), "date": date[:10]}


def md_title(t):
    return t.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def table(prs, date_label):
    if not prs:
        return "_Nothing here right now._\n"
    rows = ["| Project | Pull request | " + date_label + " |", "|---|---|---|"]
    for p in prs:
        draft = " _(draft)_" if p["draft"] else ""
        rows.append(f"| [{p['repo']}](https://github.com/{p['repo']}) | [#{p['number']}]({p['url']}) {md_title(p['title'])}{draft} | {p['date']} |")
    return "\n".join(rows) + "\n"


def render(merged, open_):
    projects = Counter(p["repo"] for p in merged + open_)
    top = " · ".join(f"**{r.split('/')[1]}** {n}" for r, n in projects.most_common(6))
    return f"""{START}
### 🌍 Open-source pull requests

<p>
  <img alt="Merged PRs" src="https://img.shields.io/badge/merged-{len(merged)}-8957e5?style=flat-square&logo=git-merge&logoColor=white" />
  <img alt="Open PRs" src="https://img.shields.io/badge/open-{len(open_)}-238636?style=flat-square&logo=github&logoColor=white" />
  <img alt="Projects" src="https://img.shields.io/badge/projects-{len(projects)}-1f6feb?style=flat-square" />
</p>

{top}

<details open>
<summary><b>🟢 Open ({len(open_)})</b></summary>

{table(open_, "Opened")}
</details>

<details>
<summary><b>🟣 Merged ({len(merged)})</b></summary>

{table(merged, "Merged")}
</details>

<sub>Updated daily by a GitHub Action.</sub>
{END}"""


def main():
    s = requests.Session()
    s.headers["Accept"] = "application/vnd.github+json"
    if os.environ.get("GITHUB_TOKEN"):
        s.headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    merged = sorted((slim(i, "merged_at") for i in search(s, "is:merged")), key=lambda p: p["date"], reverse=True)
    open_ = sorted((slim(i, "created_at") for i in search(s, "is:open")), key=lambda p: p["date"], reverse=True)
    save("prs.json", {"merged": merged, "open": open_})

    path = os.path.join(ROOT, "README.md")
    with open(path, encoding="utf-8") as f:
        readme = f.read()
    block = render(merged, open_)
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, readme, flags=re.S)
    if new == readme and START not in readme:
        raise SystemExit("README.md has no OSS-PRS markers")
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"{len(merged)} merged, {len(open_)} open PRs")


if __name__ == "__main__":
    main()
