"""Merged + open PRs to other people's public repos -> data/prs.json (drawn by render_oss_prs_svg.py).
Uses GITHUB_TOKEN when present (CI) to avoid the anonymous search limit."""
import os

import requests

from common import save
from config import USERNAME

API = "https://api.github.com"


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


def main():
    s = requests.Session()
    s.headers["Accept"] = "application/vnd.github+json"
    if os.environ.get("GITHUB_TOKEN"):
        s.headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    merged = sorted((slim(i, "merged_at") for i in search(s, "is:merged")), key=lambda p: p["date"], reverse=True)
    open_ = sorted((slim(i, "created_at") for i in search(s, "is:open")), key=lambda p: p["date"], reverse=True)
    save("prs.json", {"merged": merged, "open": open_})

    print(f"{len(merged)} merged, {len(open_)} open PRs")


if __name__ == "__main__":
    main()
