"""oss-prs.svg: open-source PR stats, PRs per project, and an Open / Merged tab
view that switches by itself (README images can't be clicked). Data from fetch_prs.py."""
from datetime import date

from common import BORDER, FG, GREEN, MUTED, PANEL, PURPLE, esc, load, window, write_svg

W, H = 860, 486
OPEN_C, MERGED_C = GREEN, PURPLE
CH12 = 7.2  # monospace advance at 12px
ROWS = 7
CYCLE = 16  # seconds for one Open -> Merged -> Open loop


def short_repo(repo):
    owner, name = repo.split("/")
    return name if owner.lower() == "apache" else repo


def clip(s, n):
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def stats(prs, x, y):
    merged, open_ = prs["merged"], prs["open"]
    projects = len({p["repo"] for p in merged + open_})
    first = min((p["date"] for p in merged + open_), default=None)
    since = date.fromisoformat(first).strftime("%b %Y") if first else "—"
    return f"""
<g class="fin" style="animation-delay:.3s">
  <text x="{x}" y="{y}" font-size="11" fill="{MUTED}">merged pull requests</text>
  <text x="{x}" y="{y + 48}" font-size="52" font-weight="800" fill="url(#mGrad)">{len(merged)}</text>
</g>
<g class="fin" style="animation-delay:.55s">
  <text x="{x}" y="{y + 86}" font-size="20" font-weight="800" fill="{OPEN_C}">{len(open_)}<tspan font-size="11" font-weight="400" fill="{MUTED}" dx="6">open now</tspan></text>
  <text x="{x + 120}" y="{y + 86}" font-size="20" font-weight="800" fill="{FG}">{projects}<tspan font-size="11" font-weight="400" fill="{MUTED}" dx="6">projects</tspan></text>
  <text x="{x}" y="{y + 110}" font-size="11" fill="{MUTED}">contributing since <tspan fill="{FG}">{since}</tspan></text>
</g>"""


def project_bars(prs, x, y, width):
    counts = {}
    for kind in ("merged", "open"):
        for p in prs[kind]:
            counts.setdefault(p["repo"], {"merged": 0, "open": 0})[kind] += 1
    top = sorted(counts.items(), key=lambda kv: -(kv[1]["merged"] + kv[1]["open"]))[:5]
    peak = max((c["merged"] + c["open"] for _, c in top), default=1)
    label_w, num_w = 210, 44
    bar_w = width - label_w - num_w
    out = [f'<g class="fin" style="animation-delay:.4s"><text x="{x}" y="{y}" font-size="11" fill="{MUTED}">by project</text>'
           f'<text x="{x + width}" y="{y}" font-size="11" fill="{MUTED}" text-anchor="end">'
           f'<tspan fill="{MERGED_C}">&#9632;</tspan> merged  <tspan fill="{OPEN_C}">&#9632;</tspan> open</text></g>']
    for k, (repo, c) in enumerate(top):
        ry = y + 26 + k * 24
        mw = bar_w * c["merged"] / peak
        ow = bar_w * c["open"] / peak
        d = 0.7 + k * 0.15
        out.append(
            f'<g class="fin" style="animation-delay:{d - 0.2:.2f}s">'
            f'<text x="{x}" y="{ry}" font-size="12" fill="{FG}">{esc(clip(short_repo(repo), 28))}</text>'
            f'<rect x="{x + label_w}" y="{ry - 9}" width="{bar_w}" height="8" rx="4" fill="{PANEL}"/>'
            f'<text x="{x + width}" y="{ry}" font-size="12" font-weight="700" fill="{FG}" text-anchor="end">{c["merged"] + c["open"]}</text></g>'
            f'<rect x="{x + label_w}" y="{ry - 9}" width="0" height="8" rx="4" fill="url(#mGrad)">'
            f'<animate attributeName="width" from="0" to="{mw:.1f}" begin="{d:.2f}s" dur="1s" fill="freeze" calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></rect>'
        )
        if ow:
            out.append(
                f'<rect x="{x + label_w + mw:.1f}" y="{ry - 9}" width="0" height="8" rx="4" fill="{OPEN_C}">'
                f'<animate attributeName="width" from="0" to="{ow:.1f}" begin="{d + 1:.2f}s" dur=".5s" fill="freeze"/></rect>'
            )
    return "".join(out)


def title_svg(title, n):
    t = clip(title, n)
    key, sep, rest = t.partition(": ")
    if sep and key.replace("-", "").isalnum() and "-" in key and key.split("-")[0].isupper():
        return f'<tspan fill="{MUTED}">{esc(key)}</tspan> {esc(rest)}'
    return esc(t)


def pr_rows(prs, color, verb, x, y, right):
    if not prs:
        return f'<text x="{x}" y="{y + 30}" font-size="12" fill="{MUTED}">nothing {verb.lower()} right now · next one is cooking</text>'
    out = []
    title_x = x + 268
    title_chars = int((right - 92 - title_x) / CH12)
    for k, p in enumerate(prs[:ROWS]):
        ry = y + k * 24
        draft = "draft · " if p.get("draft") else ""
        out.append(
            f'<g><circle cx="{x + 4}" cy="{ry - 4}" r="4" fill="{color}"/>'
            f'<text x="{x + 16}" y="{ry}" font-size="12" fill="{FG}">{esc(clip(short_repo(p["repo"]), 24))}</text>'
            f'<text x="{x + 204}" y="{ry}" font-size="12" fill="{MUTED}">#{p["number"]}</text>'
            f'<text x="{title_x}" y="{ry}" font-size="12" fill="{FG}">{title_svg(draft + p["title"], title_chars)}</text>'
            f'<text x="{right}" y="{ry}" font-size="11" fill="{MUTED}" text-anchor="end">{date.fromisoformat(p["date"]).strftime("%d %b")}</text></g>'
        )
    more = len(prs) - ROWS
    if more > 0:
        out.append(f'<text x="{x + 16}" y="{y + ROWS * 24 + 4}" font-size="11" fill="{MUTED}">+ {more} more {verb.lower()} · <tspan fill="{color}">github.com/pulls</tspan></text>')
    return "".join(out)


def tabs(prs, x, y, right):
    tw, th = 150, 28
    specs = [("open", "Open", OPEN_C), ("merged", "Merged", MERGED_C)]
    out = [f'<line x1="{x}" y1="{y + th}" x2="{right}" y2="{y + th}" stroke="{BORDER}"/>']
    for k, (key, label, color) in enumerate(specs):
        tx = x + k * (tw + 8)
        out.append(
            f'<g class="tab{k}"><rect x="{tx}" y="{y}" width="{tw}" height="{th}" rx="6" fill="{PANEL}"/>'
            f'<rect x="{tx}" y="{y + th - 3}" width="{tw}" height="3" fill="{color}"/></g>'
            f'<text x="{tx + 16}" y="{y + 18}" font-size="12" fill="{FG}"><tspan fill="{color}">&#9679;</tspan> {label}'
            f'<tspan dx="8" fill="{MUTED}">{len(prs[key])}</tspan></text>'
        )
    # progress line under the active tab: shows the auto-switch timer
    out.append(f'<rect class="timer" x="{x}" y="{y + th + 1}" width="{right - x}" height="1" fill="{MUTED}" opacity=".35"/>')
    rows_y = y + th + 30
    out.append(f'<g class="pane0">{pr_rows(prs["open"], OPEN_C, "Open", x, rows_y, right)}</g>')
    out.append(f'<g class="pane1">{pr_rows(prs["merged"], MERGED_C, "Merged", x, rows_y, right)}</g>')
    return "".join(out)


def main():
    prs = load("prs.json")
    if not prs:
        print("no data/prs.json, skipping oss-prs.svg (run fetch_prs.py)")
        return
    # Start on Merged when nothing is open, so the card never opens on an empty tab.
    first = 0 if prs["open"] else 1
    a, b = ("on", "off") if first == 0 else ("off", "on")
    defs = f"""
<linearGradient id="mGrad" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{PURPLE}"/><stop offset="1" stop-color="#ff7b9c"/></linearGradient>
<style>
  .fin {{ opacity: 0; animation: fin .6s ease-out forwards; }}
  @keyframes fin {{ to {{ opacity: 1; }} }}
  .tab0, .pane0 {{ animation: {a} {CYCLE}s infinite; }}
  .tab1, .pane1 {{ animation: {b} {CYCLE}s infinite; }}
  @keyframes on  {{ 0%, 46% {{ opacity: 1; }} 50%, 96% {{ opacity: 0; }} 100% {{ opacity: 1; }} }}
  @keyframes off {{ 0%, 46% {{ opacity: 0; }} 50%, 96% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
  .timer {{ transform-box: fill-box; transform-origin: 0 50%; animation: tick {CYCLE / 2}s linear infinite; }}
  @keyframes tick {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
</style>"""
    body = f"""
<text x="36" y="62" font-size="13" fill="{FG}"><tspan fill="{PURPLE}">$</tspan> gh pr list --author @me --upstream</text>
<text x="{W - 36}" y="62" font-size="11" fill="{MUTED}" text-anchor="end">open source</text>
{stats(prs, 36, 100)}
<line x1="290" y1="90" x2="290" y2="214" stroke="{BORDER}"/>
{project_bars(prs, 318, 100, W - 36 - 318)}
{tabs(prs, 36, 236, W - 36)}
"""
    write_svg("oss-prs.svg", window(W, H, "open-source.sh", body, defs))


if __name__ == "__main__":
    main()
