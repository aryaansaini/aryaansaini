"""Builds github-metrics.svg: About Me + Stats + Languages + Heatmap + Tech Stack in one card.
Uses only the Python standard library. Needs env var GH_TOKEN (classic PAT with repo + read:org)."""
import base64, datetime as dt, json, os, sys, urllib.request
from html import escape

LOGIN = "aryaansaini"
OUT = "github-metrics.svg"

ABOUT = [
    "B.Tech CSE, class of 2026",
    "Building AI-powered multi-agent systems (Gemini, MCP)",
    "3+ projects: Django, DRF, MySQL, OpenCV, Gemini API",
    "Exploring Agentic AI, LLMs and Generative AI",
    "Ask me about Python, Django, REST APIs, AI agents",
]
QUOTE = "I don't just learn technologies, I build products with them."
TAGLINE = "Python, Django & AI Agents"

STACK = [
    ("BACKEND", [("Python", "#3776AB"), ("Django", "#2BA977"), ("DRF", "#ff1709"), ("Flask", "#9aa5ce"), ("JWT", "#d63aff")]),
    ("AI", [("Gemini", "#8E75B2"), ("Google ADK", "#4285F4"), ("MCP", "#9aa5ce"), ("AI Agents", "#7B6CF6"), ("LLMs", "#8B5CF6"), ("Prompt Engineering", "#7B61FF")]),
    ("WEB & DATA", [("JavaScript", "#F7DF1E"), ("React", "#61DAFB"), ("HTML5", "#E34F26"), ("CSS3", "#1572B6"), ("MySQL", "#4479A1"), ("PostgreSQL", "#4F8FCB"), ("SQLite", "#3d9bd1"), ("Oracle", "#F80000")]),
    ("TOOLS", [("OpenCV", "#5C3EE8"), ("Google Cloud", "#4285F4"), ("Git", "#F05033"), ("GitHub", "#9aa5ce"), ("GitHub Actions", "#2088FF"), ("CI/CD", "#2496ED"), ("Postman", "#FF6C37"), ("Linux", "#FCC624")]),
]

C = dict(bg="#1a1b27", panel="#24283b", border="#2f334d", text="#c0caf5", mid="#9aa5ce",
         muted="#565f89", blue="#7aa2f7", purple="#bb9af7")
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"

QUERY = """
query($login:String!){ user(login:$login){
  name login createdAt avatarUrl followers{totalCount}
  repositories(ownerAffiliations:OWNER, isFork:false, first:100){
    totalCount
    nodes{ stargazerCount languages(first:8, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } }
  }
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions
    totalIssueContributions totalPullRequestReviewContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date } } }
  }
}}
"""


def fetch():
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-card"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if "errors" in data or not data.get("data", {}).get("user"):
        print(json.dumps(data, indent=2)[:2000])
        sys.exit(1)
    return data["data"]["user"]


def token_info():
    """Returns (login, scopes list or None) from the REST API; prints diagnostics for the Action log."""
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request("https://api.github.com/user", headers={
        "Authorization": f"bearer {token}", "User-Agent": "profile-card"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            scopes = r.headers.get("X-OAuth-Scopes")
            login = json.load(r).get("login")
    except Exception as exc:
        print("token check failed:", exc)
        return None, None
    lst = [x.strip() for x in scopes.split(",") if x.strip()] if scopes is not None else None
    print("token owner:", login, "| scopes:", lst if lst is not None else "(fine-grained token: no scopes header)")
    return login, lst


def avatar_b64(url):
    try:
        with urllib.request.urlopen(url + ("&" if "?" in url else "?") + "s=120", timeout=30) as r:
            return "data:image/png;base64," + base64.b64encode(r.read()).decode()
    except Exception as exc:  # fall back to initials
        print("avatar fetch failed:", exc)
        return None


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today may not have contributions yet
        i -= 1
    cur = 0
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    return cur, longest


def short(n):
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}"


def build(user, avatar, scopes=None):
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    hidden = cc.get("restrictedContributionsCount", 0)
    parts = (cc["totalCommitContributions"] + cc["totalPullRequestContributions"]
             + cc["totalIssueContributions"] + cc["totalPullRequestReviewContributions"] + hidden)
    total_contrib = max(cal["totalContributions"], parts)
    last30 = sum(d["contributionCount"] for d in days[-30:])
    print(f"calendar={cal['totalContributions']} parts={parts} restricted={hidden} last30={last30}")
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]
            langs.setdefault(n["name"], [0, n["color"] or "#8b949e"])[0] += e["size"]
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
    total = sum(v[0] for _, v in top) or 1
    name = user["name"] or user["login"]
    today = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")

    W, H, X0, X1 = 920, 648, 24, 480
    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">')
    a(f'<title>{escape(name)} - GitHub profile card</title>')
    a('<defs><clipPath id="av"><circle cx="52" cy="46" r="28"/></clipPath>'
      f'<clipPath id="lb"><rect x="{X0}" y="308" width="432" height="10" rx="5"/></clipPath></defs>')
    a(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{C["bg"]}" stroke="{C["border"]}"/>')

    # header
    if avatar:
        a(f'<image href="{avatar}" x="24" y="18" width="56" height="56" clip-path="url(#av)"/>')
    else:
        a(f'<circle cx="52" cy="46" r="28" fill="{C["panel"]}"/>'
          f'<text x="52" y="55" text-anchor="middle" font-size="26" font-weight="700" fill="{C["blue"]}">{escape(name[:1])}</text>')
    a(f'<circle cx="52" cy="46" r="28.5" fill="none" stroke="{C["blue"]}" stroke-width="1.5"/>')
    a(f'<text x="96" y="42" font-size="24" font-weight="700" fill="{C["blue"]}">{escape(name)}</text>')
    a(f'<text x="96" y="63" font-size="13" fill="{C["mid"]}">@{escape(user["login"])}  |  {escape(TAGLINE)}</text>')
    a(f'<text x="{W-24}" y="36" text-anchor="end" font-size="10" fill="{C["muted"]}">Joined {user["createdAt"][:4]}  |  {user["followers"]["totalCount"]} followers</text>')
    a(f'<text x="{W-24}" y="52" text-anchor="end" font-size="10" fill="{C["muted"]}">Updated {today}</text>')
    a(f'<line x1="24" y1="90" x2="{W-24}" y2="90" stroke="{C["border"]}"/>')

    def head(x, y, t):
        a(f'<text x="{x}" y="{y}" font-size="11" font-weight="700" letter-spacing="1.6" fill="{C["purple"]}">{t}</text>')

    # about
    head(X0, 114, "ABOUT")
    for i, line in enumerate(ABOUT):
        y = 140 + i * 23
        a(f'<circle cx="{X0+4}" cy="{y-4}" r="2.5" fill="{C["blue"]}"/>')
        a(f'<text x="{X0+16}" y="{y}" font-size="13" fill="{C["text"]}">{escape(line)}</text>')
    a(f'<text x="{X0}" y="266" font-size="12" font-style="italic" fill="{C["muted"]}">"{escape(QUOTE)}"</text>')

    # stats grid
    head(X1, 114, "STATS")
    stats = [
        (short(total_contrib), "Contributions (1y)"), (short(cc["totalCommitContributions"]), "Commits"),
        (short(cc["totalPullRequestContributions"]), "Pull requests"), (short(cc["totalPullRequestReviewContributions"]), "PR reviews"),
        (short(user["repositories"]["totalCount"]), "Repositories"), (short(stars), "Stars"),
        (f"{cur}d", "Current streak"), (f"{longest}d", "Longest (1y)"),
    ]
    for i, (v, lab) in enumerate(stats):
        x = X1 + (i % 4) * 106
        y = 126 + (i // 4) * 66
        a(f'<rect x="{x}" y="{y}" width="98" height="58" rx="8" fill="{C["panel"]}" stroke="{C["border"]}"/>')
        a(f'<text x="{x+49}" y="{y+27}" text-anchor="middle" font-size="22" font-weight="700" fill="{C["text"]}">{v}</text>')
        a(f'<text x="{x+49}" y="{y+45}" text-anchor="middle" font-size="10" fill="{C["muted"]}">{escape(lab)}</text>')

    # languages
    head(X0, 296, "TOP LANGUAGES")
    x = X0
    a('<g clip-path="url(#lb)">')
    for n, (size, col) in top:
        w = 432 * size / total
        a(f'<rect x="{x:.1f}" y="308" width="{w+0.5:.1f}" height="10" fill="{col}"/>')
        x += w
    a('</g>')
    for i, (n, (size, col)) in enumerate(top):
        lx = X0 + (i % 2) * 216
        ly = 342 + (i // 2) * 22
        a(f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{col}"/>')
        a(f'<text x="{lx+16}" y="{ly}" font-size="12" fill="{C["text"]}">{escape(n)}</text>'
          f'<text x="{lx+200}" y="{ly}" text-anchor="end" font-size="12" fill="{C["muted"]}">{size*100/total:.1f}%</text>')

    # last 30 days highlight
    a(f'<text x="{X0}" y="428" font-size="26" font-weight="700" fill="{C["text"]}">{last30}</text>')
    a(f'<text x="{X0+14+len(str(last30))*15}" y="428" font-size="12" fill="{C["mid"]}">contributions in the last 30 days</text>')

    # heatmap (last 20 weeks, larger cells)
    head(X1, 296, "ACTIVITY (LAST 20 WEEKS)")
    weeks = cal["weeks"][-20:]
    mx = max([d["contributionCount"] for w in weeks for d in w["contributionDays"]] + [1])
    scale = ["#24283b", "#1f4d33", "#2e7d46", "#3fb950", "#7ee787"]
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            c = d["contributionCount"]
            r = c / mx
            lvl = 0 if c == 0 else 1 if r <= 0.25 else 2 if r <= 0.5 else 3 if r <= 0.75 else 4
            a(f'<rect x="{X1+wi*21}" y="{308+di*19}" width="17" height="17" rx="3" fill="{scale[lvl]}"/>')
    for i, col in enumerate(scale):
        a(f'<rect x="{X1+300+i*16}" y="448" width="12" height="12" rx="2" fill="{col}"/>')
    a(f'<text x="{X1+292}" y="458" text-anchor="end" font-size="10" fill="{C["muted"]}">Less</text>')
    a(f'<text x="{X1+376}" y="458" text-anchor="start" font-size="10" fill="{C["muted"]}">More</text>')

    # tech stack
    a(f'<line x1="24" y1="478" x2="{W-24}" y2="478" stroke="{C["border"]}"/>')
    head(X0, 502, "TECH STACK")
    for r, (label, items) in enumerate(STACK):
        y = 516 + r * 28
        a(f'<text x="{X0}" y="{y+15}" font-size="10" font-weight="700" letter-spacing="1" fill="{C["muted"]}">{escape(label)}</text>')
        x = 120
        for text, col in items:
            w = int(len(text) * 6.9) + 22
            a(f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="11" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-opacity="0.7"/>')
            a(f'<text x="{x+w/2}" y="{y+15}" text-anchor="middle" font-size="11.5" fill="{C["text"]}">{escape(text)}</text>')
            x += w + 8

    missing = (scopes is None and bool(os.environ.get("GH_TOKEN"))) or (scopes is not None and "repo" not in scopes)
    if missing:
        a(f'<text x="{W-24}" y="{H-14}" text-anchor="end" font-size="10" fill="#e0af68">Token has no classic "repo" scope: private data may be missing</text>')
    else:
        note = "Includes private contributions (counts only)" + (f" - {hidden} extra hidden by GitHub" if hidden else "")
        a(f'<text x="{W-24}" y="{H-14}" text-anchor="end" font-size="10" fill="{C["muted"]}">{escape(note)}</text>')
    a('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    _, scopes = token_info()
    u = fetch()
    svg = build(u, avatar_b64(u["avatarUrl"]), scopes)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", OUT, len(svg), "bytes")
