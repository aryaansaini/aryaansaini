"""Builds github-metrics.svg: About Me + Stats + Languages + Activity + Tech Stack in one card.
Standard library only. Env: GH_TOKEN (classic PAT with `repo` + `read:org` for full private data)."""
import base64, datetime as dt, json, os, re, sys, urllib.request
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
    ("BACKEND", [("Python", "#3776AB"), ("Django", "#2BA977"), ("DRF", "#ff4d4d"), ("Flask", "#9aa5ce"), ("JWT", "#d63aff")]),
    ("AI", [("Gemini", "#8E75B2"), ("Google ADK", "#4285F4"), ("MCP", "#9aa5ce"), ("AI Agents", "#7B6CF6"), ("LLMs", "#8B5CF6"), ("Prompt Engineering", "#7B61FF")]),
    ("WEB & DATA", [("JavaScript", "#F7DF1E"), ("React", "#61DAFB"), ("HTML5", "#E34F26"), ("CSS3", "#1572B6"), ("MySQL", "#4479A1"), ("PostgreSQL", "#4F8FCB"), ("SQLite", "#3d9bd1"), ("Oracle", "#F80000")]),
    ("TOOLS", [("OpenCV", "#5C3EE8"), ("Google Cloud", "#4285F4"), ("Git", "#F05033"), ("GitHub", "#9aa5ce"), ("GitHub Actions", "#2088FF"), ("CI/CD", "#2496ED"), ("Postman", "#FF6C37"), ("Linux", "#FCC624")]),
]

C = dict(bg="#1a1b27", bg2="#14151f", panel="#20222f", tile="#242738", border="#2f334d", text="#c0caf5",
         mid="#9aa5ce", muted="#6b739c", blue="#7aa2f7", purple="#bb9af7")
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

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
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-card"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if "errors" in data or not data.get("data", {}).get("user"):
        print(json.dumps(data, indent=2)[:2000])
        sys.exit(1)
    return data["data"]["user"]


def token_info():
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request("https://api.github.com/user", headers={
        "Authorization": f"bearer {token}", "User-Agent": "profile-card"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            scopes = r.headers.get("X-OAuth-Scopes")
            login = json.load(r).get("login")
    except Exception as exc:
        print("token check failed:", exc)
        return None
    lst = [x.strip() for x in scopes.split(",") if x.strip()] if scopes is not None else None
    print("token owner:", login, "| scopes:", lst if lst is not None else "(fine-grained token: no scopes header)")
    return lst


def scrape_calendar():
    """Public contribution calendar (needs no token). Includes private counts if the profile opts in."""
    try:
        req = urllib.request.Request(f"https://github.com/users/{LOGIN}/contributions",
                                     headers={"User-Agent": "Mozilla/5.0 (profile-card)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
        tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html))
        days = []
        for tag in re.findall(r"<td\b[^>]*data-date=\"[^\"]+\"[^>]*>", html):
            at = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            m = re.match(r"(\d+) contribution", tips.get(at.get("id", ""), ""))
            days.append({"date": at["data-date"], "contributionCount": int(m.group(1)) if m else 0})
        if not days:
            return None
        days.sort(key=lambda d: d["date"])
        weeks, cur = [], []
        for d in days:
            wd = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday = 0
            if wd == 0 and cur:
                weeks.append({"contributionDays": cur})
                cur = []
            cur.append(d)
        if cur:
            weeks.append({"contributionDays": cur})
        total = sum(d["contributionCount"] for d in days)
        print("scraped profile calendar total:", total)
        return {"totalContributions": total, "weeks": weeks}
    except Exception as exc:
        print("calendar scrape failed:", exc)
        return None


def avatar_b64(url):
    try:
        with urllib.request.urlopen(url + ("&" if "?" in url else "?") + "s=120", timeout=30) as r:
            return "data:image/png;base64," + base64.b64encode(r.read()).decode()
    except Exception as exc:
        print("avatar fetch failed:", exc)
        return None


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    cur = 0
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    return cur, longest


def short(n):
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}"


def build(user, avatar, scopes=None, scraped=None):
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    used_scrape = False
    if scraped and scraped["totalContributions"] > cal["totalContributions"]:
        cal, used_scrape = scraped, True
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    hidden = cc.get("restrictedContributionsCount", 0)
    parts = (cc["totalCommitContributions"] + cc["totalPullRequestContributions"]
             + cc["totalIssueContributions"] + cc["totalPullRequestReviewContributions"] + hidden)
    total_contrib = max(cal["totalContributions"], parts)
    last30 = sum(d["contributionCount"] for d in days[-30:])
    print(f"calendar={cal['totalContributions']} parts={parts} restricted={hidden} last30={last30} scrape_used={used_scrape}")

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
    now = dt.datetime.now(IST).strftime("%d %b %Y, %H:%M IST")

    W, H, X0, X1 = 920, 686, 24, 472
    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">')
    a(f'<title>{escape(name)} - GitHub profile card</title>')
    a(f'''<defs>
<linearGradient id="gname" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7aa2f7"/><stop offset="1" stop-color="#bb9af7"/></linearGradient>
<linearGradient id="gbar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7aa2f7"/><stop offset="0.5" stop-color="#bb9af7"/><stop offset="1" stop-color="#f7768e"/></linearGradient>
<linearGradient id="gbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C['bg']}"/><stop offset="1" stop-color="{C['bg2']}"/></linearGradient>
<radialGradient id="glow1" cx="0.1" cy="0" r="0.6"><stop offset="0" stop-color="#7aa2f7" stop-opacity="0.18"/><stop offset="1" stop-color="#7aa2f7" stop-opacity="0"/></radialGradient>
<radialGradient id="glow2" cx="0.95" cy="0" r="0.5"><stop offset="0" stop-color="#bb9af7" stop-opacity="0.16"/><stop offset="1" stop-color="#bb9af7" stop-opacity="0"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<clipPath id="av"><circle cx="54" cy="46" r="27"/></clipPath>
<clipPath id="lb"><rect x="44" y="322" width="392" height="10" rx="5"/></clipPath>
</defs>''')
    a('<g clip-path="url(#card)">')
    a(f'<rect width="{W}" height="{H}" fill="url(#gbg)"/><rect width="{W}" height="260" fill="url(#glow1)"/><rect width="{W}" height="260" fill="url(#glow2)"/>')
    a(f'<rect width="{W}" height="4" fill="url(#gbar)"/>')
    a('</g>')
    a(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{C["border"]}"/>')

    # header
    if avatar:
        a(f'<image href="{avatar}" x="27" y="19" width="54" height="54" clip-path="url(#av)"/>')
    else:
        a(f'<circle cx="54" cy="46" r="27" fill="{C["panel"]}"/><text x="54" y="55" text-anchor="middle" font-size="26" font-weight="700" fill="{C["blue"]}">{escape(name[:1])}</text>')
    a('<circle cx="54" cy="46" r="28" fill="none" stroke="url(#gname)" stroke-width="2"/>')
    a(f'<text x="98" y="44" font-size="27" font-weight="700" fill="url(#gname)">{escape(name)}</text>')
    a(f'<text x="98" y="66" font-size="13.5" fill="{C["mid"]}">@{escape(user["login"])}  |  {escape(TAGLINE)}</text>')
    a(f'<text x="{W-24}" y="38" text-anchor="end" font-size="11" fill="{C["muted"]}">Joined {user["createdAt"][:4]}  |  {user["followers"]["totalCount"]} followers</text>')
    a(f'<text x="{W-24}" y="56" text-anchor="end" font-size="11" fill="{C["muted"]}">Updated {now}</text>')

    def panel(x, y, w, h, title):
        a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{C["panel"]}" fill-opacity="0.75" stroke="{C["border"]}"/>')
        a(f'<rect x="{x+16}" y="{y+16}" width="3" height="12" rx="1.5" fill="url(#gname)"/>')
        a(f'<text x="{x+26}" y="{y+26}" font-size="11.5" font-weight="700" letter-spacing="1.6" fill="{C["purple"]}">{title}</text>')

    # about
    panel(24, 92, 432, 184, "ABOUT")
    for i, line in enumerate(ABOUT):
        y = 148 + i * 22
        a(f'<circle cx="46" cy="{y-4}" r="2.6" fill="{C["blue"]}"/>')
        a(f'<text x="58" y="{y}" font-size="13.5" fill="{C["text"]}">{escape(line)}</text>')
    a(f'<text x="44" y="262" font-size="12" font-style="italic" fill="{C["muted"]}">"{escape(QUOTE)}"</text>')

    # stat tiles
    stats = [
        (short(total_contrib), "Contributions (1y)", "#7aa2f7"), (short(cc["totalCommitContributions"]), "Commits", "#9ece6a"),
        (short(cc["totalPullRequestContributions"]), "Pull requests", "#bb9af7"), (short(cc["totalPullRequestReviewContributions"]), "PR reviews", "#7dcfff"),
        (short(user["repositories"]["totalCount"]), "Repositories", "#ff9e64"), (short(stars), "Stars", "#e0af68"),
        (f"{cur}d", "Current streak", "#f7768e"), (f"{longest}d", "Longest (1y)", "#73daca"),
    ]
    for i, (v, lab, col) in enumerate(stats):
        x = X1 + (i % 4) * 108
        y = 92 + (i // 4) * 96
        a(f'<rect x="{x}" y="{y}" width="100" height="88" rx="12" fill="{C["tile"]}" stroke="{C["border"]}"/>')
        a(f'<rect x="{x+14}" y="{y}" width="72" height="3" rx="1.5" fill="{col}"/>')
        a(f'<text x="{x+50}" y="{y+45}" text-anchor="middle" font-size="28" font-weight="700" fill="{col}">{v}</text>')
        a(f'<text x="{x+50}" y="{y+67}" text-anchor="middle" font-size="11" fill="{C["mid"]}">{escape(lab)}</text>')

    # languages + last 30 days
    panel(24, 292, 432, 176, "TOP LANGUAGES")
    x = 44
    a('<g clip-path="url(#lb)">')
    for n, (size, col) in top:
        w = 392 * size / total
        a(f'<rect x="{x:.1f}" y="322" width="{w+0.6:.1f}" height="10" fill="{col}"/>')
        x += w
    a('</g>')
    for i, (n, (size, col)) in enumerate(top):
        lx = 44 + (i % 2) * 200
        ly = 358 + (i // 2) * 22
        a(f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{col}"/>')
        a(f'<text x="{lx+16}" y="{ly}" font-size="12.5" fill="{C["text"]}">{escape(n)}</text>'
          f'<text x="{lx+180}" y="{ly}" text-anchor="end" font-size="12" fill="{C["muted"]}">{size*100/total:.1f}%</text>')
    a(f'<line x1="44" y1="420" x2="436" y2="420" stroke="{C["border"]}"/>')
    a(f'<text x="44" y="452" font-size="28" font-weight="700" fill="#9ece6a">{last30}</text>')
    a(f'<text x="{44+16+len(str(last30))*16}" y="451" font-size="12.5" fill="{C["mid"]}">contributions in the last 30 days</text>')

    # activity heatmap
    panel(X1, 292, 424, 176, "ACTIVITY (LAST 20 WEEKS)")
    weeks = cal["weeks"][-20:]
    mx = max([d["contributionCount"] for w in weeks for d in w["contributionDays"]] + [1])
    scale = ["#2a2e42", "#1f4d33", "#2e7d46", "#3fb950", "#7ee787"]
    hx = X1 + 32
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            c = d["contributionCount"]
            r = c / mx
            lvl = 0 if c == 0 else 1 if r <= 0.25 else 2 if r <= 0.5 else 3 if r <= 0.75 else 4
            a(f'<rect x="{hx+wi*18}" y="{326+di*17}" width="14" height="14" rx="3" fill="{scale[lvl]}"/>')
    for i, d in enumerate(["M", "W", "F"]):
        a(f'<text x="{X1+20}" y="{326+(1+i*2)*17+11}" text-anchor="middle" font-size="9" fill="{C["muted"]}">{d}</text>')
    lx0 = X1 + 424 - 20 - 5 * 16 - 38
    a(f'<text x="{lx0-6}" y="455" text-anchor="end" font-size="10.5" fill="{C["muted"]}">Less</text>')
    for i, col in enumerate(scale):
        a(f'<rect x="{lx0+i*16}" y="445" width="12" height="12" rx="2.5" fill="{col}"/>')
    a(f'<text x="{lx0+5*16+4}" y="455" font-size="10.5" fill="{C["muted"]}">More</text>')

    # tech stack
    panel(24, 484, 872, 158, "TECH STACK")
    for r, (label, items) in enumerate(STACK):
        y = 520 + r * 29
        a(f'<text x="44" y="{y+15}" font-size="10.5" font-weight="700" letter-spacing="1" fill="{C["muted"]}">{escape(label)}</text>')
        x = 140
        for text, col in items:
            w = int(len(text) * 7.0) + 24
            a(f'<rect x="{x}" y="{y}" width="{w}" height="23" rx="11.5" fill="{col}" fill-opacity="0.15" stroke="{col}" stroke-opacity="0.75"/>')
            a(f'<text x="{x+w/2}" y="{y+15.5}" text-anchor="middle" font-size="12" fill="{C["text"]}">{escape(text)}</text>')
            x += w + 8

    # footnote
    has_repo = scopes is not None and "repo" in scopes
    diag = None
    if has_repo:
        note, col = "Includes private contributions (counts only, no repo names)", C["muted"]
    elif used_scrape:
        note, col = 'Contribution totals include private. Commit/PR tiles are public-only until a classic "repo" token is used', "#e0af68"
    else:
        note, col = 'Private data missing: use a classic "repo" token and turn on "Include private contributions" in profile settings', "#e0af68"
    if not has_repo:
        sc = "fine-grained or unknown" if scopes is None else (", ".join(scopes) or "none")
        pub = scraped["totalContributions"] if scraped else "n/a"
        diag = f"debug: token scopes = {sc} | public profile calendar = {pub} | api calendar = {cc['contributionCalendar']['totalContributions']}"
    a(f'<text x="{W-24}" y="{H-26 if diag else H-12}" text-anchor="end" font-size="10.5" fill="{col}">{escape(note)}</text>')
    if diag:
        a(f'<text x="{W-24}" y="{H-12}" text-anchor="end" font-size="10" fill="{C["muted"]}">{escape(diag)}</text>')
    a('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    scopes = token_info()
    u = fetch()
    svg = build(u, avatar_b64(u["avatarUrl"]), scopes, scrape_calendar())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote", OUT, len(svg), "bytes")
