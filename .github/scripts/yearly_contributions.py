"""Generate an SVG bar chart of GitHub contributions per year.

Usage: GITHUB_TOKEN=... python yearly_contributions.py <username> <output.svg>
"""

import json
import os
import sys
import urllib.request

API = "https://api.github.com/graphql"


def query(token, q, variables=None):
    body = json.dumps({"query": q, "variables": variables or {}}).encode()
    req = urllib.request.Request(
        API,
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def yearly_totals(token, user):
    years = query(
        token,
        "query($u:String!){user(login:$u){contributionsCollection{contributionYears}}}",
        {"u": user},
    )["user"]["contributionsCollection"]["contributionYears"]
    totals = {}
    for year in sorted(years):
        c = query(
            token,
            """query($u:String!,$f:DateTime!,$t:DateTime!){
                 user(login:$u){contributionsCollection(from:$f,to:$t){
                   contributionCalendar{totalContributions}}}}""",
            {"u": user, "f": f"{year}-01-01T00:00:00Z", "t": f"{year}-12-31T23:59:59Z"},
        )
        totals[year] = c["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    return totals


def render(totals):
    width, height = 840, 320
    left, right, top, bottom = 56, 24, 78, 44
    plot_w, plot_h = width - left - right, height - top - bottom
    years = list(totals)
    peak = max(totals.values()) or 1
    step = 10 ** max(len(str(peak)) - 1, 0)
    axis_max = ((peak + step - 1) // step) * step or 1
    slot = plot_w / len(years)
    bar_w = min(56, slot * 0.6)
    total = sum(totals.values())

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contributions by year">',
        """<style>
  .bg{fill:#ffffff;stroke:#d0d7de}
  .title{font:600 18px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#1f2328}
  .sub{font:400 13px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#57606a}
  .lbl{font:500 12px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#57606a}
  .val{font:600 12px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#1f2328}
  .grid{stroke:#d0d7de;stroke-dasharray:3 4}
  .bar{transform-box:fill-box;transform-origin:bottom;animation:grow .9s ease-out both}
  .val{animation:fade .6s ease-out both}
  @keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
  @keyframes fade{from{opacity:0}to{opacity:1}}
  @media (prefers-color-scheme: dark){
    .bg{fill:#0d1117;stroke:#30363d}
    .title,.val{fill:#e6edf3}
    .sub,.lbl{fill:#8b949e}
    .grid{stroke:#30363d}
  }
</style>""",
        '<defs><linearGradient id="g" x1="0" y1="1" x2="0" y2="0">'
        '<stop offset="0" stop-color="#0A66C2"/><stop offset="1" stop-color="#58A6FF"/>'
        "</linearGradient></defs>",
        f'<rect class="bg" x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="10"/>',
        f'<text class="title" x="{left}" y="34">GitHub Contributions by Year</text>',
        f'<text class="sub" x="{left}" y="56">{total:,} contributions since {years[0]}</text>',
    ]
    for i in range(5):
        v = axis_max * i / 4
        y = top + plot_h - plot_h * i / 4
        out.append(f'<line class="grid" x1="{left}" x2="{width-right}" y1="{y:.1f}" y2="{y:.1f}"/>')
        out.append(f'<text class="lbl" x="{left-10}" y="{y+4:.1f}" text-anchor="end">{int(v):,}</text>')
    for idx, year in enumerate(years):
        v = totals[year]
        h = plot_h * v / axis_max
        cx = left + slot * idx + slot / 2
        x, y = cx - bar_w / 2, top + plot_h - h
        delay = idx * 0.08
        out.append(
            f'<rect class="bar" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y:.1f}" '
            f'width="{bar_w:.1f}" height="{h:.1f}" rx="4" fill="url(#g)"><title>{year}: {v:,}</title></rect>'
        )
        out.append(
            f'<text class="val" style="animation-delay:{delay+0.6:.2f}s" x="{cx:.1f}" y="{y-8:.1f}" '
            f'text-anchor="middle">{v:,}</text>'
        )
        out.append(f'<text class="lbl" x="{cx:.1f}" y="{height-18}" text-anchor="middle">{year}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    user, path = sys.argv[1], sys.argv[2]
    token = os.environ["GITHUB_TOKEN"]
    svg = render(yearly_totals(token, user))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
