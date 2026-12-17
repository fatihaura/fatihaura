"""Generate self-updating GitHub profile stat cards as SVG.

Run inside GitHub Actions (needs GH_TOKEN env) or locally with --mock for previews.
Usage: python scripts/stats.py --user fatihaura --style grid|numbers|activity [--mock]
Writes assets/stats-<style>.svg and assets/stats-<style>-light.svg
"""
import argparse, datetime as dt, json, os, random, urllib.request
from collections import Counter

RED = "#2EA043"
SANS = "'Inter', 'Helvetica Neue', Helvetica, Arial, 'DejaVu Sans', sans-serif"
MONO = "ui-monospace, Menlo, Consolas, 'DejaVu Sans Mono', monospace"
THEMES = {
    "dark": dict(t1="#f0f3f6", t2="#c9d1d9", sub="#8b949e", lab="#6e7681", line="#262c36",
                 cell="#161b22", fill="#0d1117", grid="#ffffff", go=0.045),
    "light": dict(t1="#1f2328", t2="#24292f", sub="#57606a", lab="#8c959f", line="#d0d7de",
                  cell="#eff2f5", fill="#ffffff", grid="#000000", go=0.06),
}

QUERY = """query($login:String!){ user(login:$login){
  contributionsCollection{ totalCommitContributions totalPullRequestContributions
    totalIssueContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
  repositories(first:100, ownerAffiliations:OWNER, isFork:false, orderBy:{field:PUSHED_AT, direction:DESC}){
    totalCount nodes{ name pushedAt stargazerCount isPrivate
      languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } } } }"""


def fetch(user):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"})
    u = json.load(urllib.request.urlopen(req))["data"]["user"]
    cc = u["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    langs = Counter(); colors = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]; colors[e["node"]["name"]] = e["node"]["color"] or "#8b949e"
    recent = [(r["name"], r["pushedAt"][:10]) for r in u["repositories"]["nodes"] if not r["isPrivate"]][:5]
    return dict(total=cc["contributionCalendar"]["totalContributions"], commits=cc["totalCommitContributions"],
                prs=cc["totalPullRequestContributions"], issues=cc["totalIssueContributions"],
                repos=u["repositories"]["totalCount"], stars=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
                days=days, langs=langs, colors=colors, recent=recent)


def mock():
    random.seed(21); today = dt.date(2026, 12, 17); days = []
    for i in range(364, -1, -1):
        d = today - dt.timedelta(days=i)
        n = 0 if random.random() < 0.45 else random.choice([1, 1, 2, 3, 4, 6, 9])
        if i < 9: n = max(n, random.choice([1, 2, 3, 5]))
        days.append((d.isoformat(), n))
    langs = Counter({"Java": 4200, "JavaScript": 2300, "CSS": 1400, "C#": 1000, "Solidity": 700, "PHP": 400})
    colors = {"Java": "#b07219", "JavaScript": "#f1e05a", "CSS": "#663399", "C#": "#178600", "Solidity": "#AA6746", "PHP": "#4F5D95"}
    recent = [("spring-bank-api", "2026-12-16"), ("solidity-vault", "2026-12-12"), ("react-dashboard", "2026-12-05"),
              ("algorithms", "2026-11-28"), ("fatihaura", "2026-11-20")]
    return dict(total=sum(n for _, n in days), commits=612, prs=14, issues=6, repos=17, stars=9,
                days=days, langs=langs, colors=colors, recent=recent)


def streaks(days):
    cur = 0
    for _, n in reversed(days):
        if n == 0 and cur == 0 and _ == days[-1][0]:
            continue  # today not committed yet doesn't break streak
        if n == 0: break
        cur += 1
    best = run = 0
    for _, n in days:
        run = run + 1 if n else 0; best = max(best, run)
    return cur, best


def shade(n, mx):
    if n == 0: return None
    return [0.25, 0.45, 0.7, 1.0][min(3, int(4 * n / (mx + 1)))]


def fmt(n): return f"{n:,}"


def svg(w, h, body, defs=""):
    out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>'
    if os.environ.get("EMBED_FONTS", "1") != "0":
        try:
            from fonts import embed
            out = embed(out)
        except Exception as ex:  # fonts missing -> fall back to system fonts
            print("font embed skipped:", ex)
    return out


def lang_bar(d, c, x, y, w, rows=2):
    tot = sum(d["langs"].values()) or 1; top = d["langs"].most_common(6); o = ""; cx = x
    for n, s in top:
        bw = w * s / tot; o += f'<rect x="{cx:.1f}" y="{y}" width="{bw:.1f}" height="8" fill="{d["colors"][n]}"/>'; cx += bw
    per = (len(top) + rows - 1) // rows
    for i, (n, s) in enumerate(top):
        lx = x + (i % per) * (w / per); ly = y + 40 + (i // per) * 30
        o += (f'<circle cx="{lx+5}" cy="{ly-5}" r="5" fill="{d["colors"][n]}"/>'
              f'<text x="{lx+18}" y="{ly}" font-family="{SANS}" font-size="16" fill="{c["t2"]}">{n} '
              f'<tspan fill="{c["sub"]}">{100*s/tot:.0f}%</tspan></text>')
    return o


# ---------- style 1: grid ledger (matches header) ----------
def render_grid(d, c):
    cur, best = streaks(d["days"])
    stats = [(fmt(d["total"]), "contributions / year"), (fmt(d["commits"]), "commits"),
             (str(d["prs"]), "pull requests"), (f"{cur}d", "current streak")]
    o = ""
    for i, (v, l) in enumerate(stats):
        x = 60 + i * 270
        o += (f'<rect x="{x}" y="20" width="270" height="130" fill="{c["fill"]}" fill-opacity="0" stroke="{c["line"]}"/>'
              f'<text x="{x+28}" y="88" font-family="{SANS}" font-size="44" font-weight="700" fill="{c["t1"]}" letter-spacing="-2">{v}</text>'
              f'<text x="{x+28}" y="122" font-family="{MONO}" font-size="13" fill="{c["lab"]}" letter-spacing="1">{l.upper()}</text>')
    weeks = [d["days"][i:i+7] for i in range(0, len(d["days"]), 7)][-53:]
    mx = max(n for _, n in d["days"]) or 1; size, gap = 16, 4; x0 = 60 + (1080 - len(weeks) * (size + gap)) / 2
    for wi, wk in enumerate(weeks):
        for di, (_, n) in enumerate(wk):
            a = shade(n, mx); x = x0 + wi * (size + gap); y = 190 + di * (size + gap)
            o += (f'<rect x="{x:.1f}" y="{y}" width="{size}" height="{size}" rx="3" fill="{RED}" fill-opacity="{a}"/>' if a else
                  f'<rect x="{x:.1f}" y="{y}" width="{size}" height="{size}" rx="3" fill="{c["cell"]}"/>')
    o += lang_bar(d, c, 60, 360, 1080, rows=1)
    return svg(1200, 420, o)


# ---------- style 2: big numbers ----------
def render_numbers(d, c):
    cur, best = streaks(d["days"]); year = d["days"][-1][0][:4]
    last = d["days"][-30:]; mx = max(n for _, n in last) or 1
    bw = 1080 / 30
    bars = "".join(f'<rect x="{60 + i*bw + 4:.1f}" y="{400 - max(4, n/mx*110):.1f}" width="{bw-8:.1f}" height="{max(4, n/mx*110):.1f}" rx="4" fill="{RED if n else c["cell"]}" fill-opacity="{0.35 + 0.65*n/mx if n else 1:.2f}"/>' for i, (_, n) in enumerate(last))
    rows = [("Commits", fmt(d["commits"])), ("Pull requests", str(d["prs"])), ("Repositories", str(d["repos"])),
            ("Longest streak", f"{best} days"), ("Current streak", f"{cur} days")]
    o = (f'<text x="60" y="60" font-family="{MONO}" font-size="13" fill="{c["lab"]}" letter-spacing="3">IN {year}</text>'
         f'<text x="52" y="190" font-family="{SANS}" font-size="150" font-weight="700" fill="{c["t1"]}" letter-spacing="-8">{fmt(d["total"])}</text>'
         f'<text x="60" y="236" font-family="{SANS}" font-size="22" fill="{c["sub"]}">contributions, and counting<tspan fill="{RED}">.</tspan></text>')
    for i, (k, v) in enumerate(rows):
        y = 70 + i * 40
        o += (f'<line x1="760" y1="{y+14}" x2="1140" y2="{y+14}" stroke="{c["line"]}"/>'
              f'<text x="760" y="{y}" font-family="{SANS}" font-size="18" fill="{c["sub"]}">{k}</text>'
              f'<text x="1140" y="{y}" text-anchor="end" font-family="{SANS}" font-size="18" font-weight="600" fill="{c["t1"]}">{v}</text>')
    defs = ''
    o += (f'<text x="60" y="272" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">LAST 30 DAYS</text>' + bars)
    return svg(1200, 430, o, defs)


# ---------- style 3: activity timeline ----------
def render_activity(d, c):
    today = dt.date.fromisoformat(d["days"][-1][0])
    def ago(s):
        n = (today - dt.date.fromisoformat(s)).days
        return "today" if n == 0 else ("yesterday" if n == 1 else (f"{n} days ago" if n < 30 else f"{n//30} mo ago"))
    o = (f'<text x="60" y="44" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">RECENTLY PUSHED</text>'
         f'<line x1="74" y1="80" x2="74" y2="{80+(len(d["recent"])-1)*58}" stroke="{c["line"]}" stroke-width="2"/>')
    for i, (n, s) in enumerate(d["recent"]):
        y = 80 + i * 58
        o += (f'<circle cx="74" cy="{y}" r="7" fill="{RED if i==0 else c["fill"]}" stroke="{RED if i==0 else c["line"]}" stroke-width="2"/>'
              f'<text x="104" y="{y+7}" font-family="{SANS}" font-size="21" font-weight="600" fill="{c["t1"]}">{n}</text>'
              f'<text x="560" y="{y+7}" text-anchor="end" font-family="{MONO}" font-size="14" fill="{c["sub"]}">{ago(s)}</text>')
    cur, best = streaks(d["days"])
    o += (f'<text x="680" y="44" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">THIS YEAR</text>'
          f'<text x="676" y="130" font-family="{SANS}" font-size="72" font-weight="700" fill="{c["t1"]}" letter-spacing="-3">{fmt(d["total"])}</text>'
          f'<text x="680" y="162" font-family="{SANS}" font-size="18" fill="{c["sub"]}">contributions · {cur} day streak</text>')
    o += lang_bar(d, c, 680, 220, 460, rows=3)
    return svg(1200, 350, o)


STYLES = {"grid": render_grid, "numbers": render_numbers, "activity": render_activity}

# ================= contribution art =================
import math


def art_city(d, c):
    weeks = [d["days"][i:i+7] for i in range(0, len(d["days"]), 7)][-53:]
    mx = max(n for _, n in d["days"]) or 1; s = 13; cos, sin = 0.866, 0.5
    ox, oy = 600 - (53 - 7) * s * cos / 2, 70
    cells = [(wi, di, n) for wi, wk in enumerate(weeks) for di, (_, n) in enumerate(wk)]
    cells.sort(key=lambda t: t[0] + t[1])
    o = ""
    for wi, di, n in cells:
        h = 4 + (n / mx) * 90 if n else 2
        x = ox + (wi - di) * s * cos; y = oy + (wi + di) * s * sin + 100
        top = [(x, y - h), (x + s * cos, y - h + s * sin), (x, y - h + 2 * s * sin), (x - s * cos, y - h + s * sin)]
        left = [(x - s * cos, y - h + s * sin), (x, y - h + 2 * s * sin), (x, y + 2 * s * sin), (x - s * cos, y + s * sin)]
        right = [(x + s * cos, y - h + s * sin), (x, y - h + 2 * s * sin), (x, y + 2 * s * sin), (x + s * cos, y + s * sin)]
        P = lambda pts: " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        if n:
            a = 0.45 + 0.55 * n / mx
            o += (f'<polygon points="{P(left)}" fill="{RED}" fill-opacity="{a*0.55:.2f}"/>'
                  f'<polygon points="{P(right)}" fill="{RED}" fill-opacity="{a*0.75:.2f}"/>'
                  f'<polygon points="{P(top)}" fill="{RED}" fill-opacity="{a:.2f}"/>')
        else:
            o += f'<polygon points="{P(top)}" fill="{c["cell"]}"/>'
    o += (f'<text x="60" y="60" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">A YEAR OF CODE</text>'
          f'<text x="1140" y="60" text-anchor="end" font-family="{SANS}" font-size="16" fill="{c["sub"]}"><tspan fill="{c["t1"]}" font-weight="600">{fmt(d["total"])}</tspan> contributions</text>')
    return svg(1200, 560, o)


def art_ridge(d, c):
    import datetime as _dt
    months = {}
    for ds, n in d["days"]:
        k = ds[:7]; months.setdefault(k, {})[int(ds[8:])] = n
    keys = sorted(months)[-12:]; mx = max(n for _, n in d["days"]) or 1
    o = (f'<text x="60" y="44" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">CONTRIBUTIONS, MONTH BY MONTH</text>')
    bg = c["fill"]
    for i, k in enumerate(keys):
        base = 110 + i * 34; xs = []
        vals = [months[k].get(day, 0) for day in range(1, 32)]
        sm = [(vals[max(0, j-1)] + 2 * vals[j] + vals[min(30, j+1)]) / 4 for j in range(31)]
        for j, v in enumerate(sm):
            xs.append((200 + j * 30, base - v / mx * 52))
        curve = f"M{xs[0][0]},{xs[0][1]:.1f}"
        for j in range(1, len(xs)):
            p0 = xs[max(0, j-2)]; p1 = xs[j-1]; p2 = xs[j]; p3 = xs[min(len(xs)-1, j+1)]
            c1 = (p1[0] + (p2[0]-p0[0])/6, p1[1] + (p2[1]-p0[1])/6); c2 = (p2[0] - (p3[0]-p1[0])/6, p2[1] - (p3[1]-p1[1])/6)
            curve += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]},{p2[1]:.1f}"
        fillp = f"M200,{base+2} L{xs[0][0]},{xs[0][1]:.1f}" + curve[curve.index(" C"):] + f" L1100,{base+2} Z"
        name = _dt.date(int(k[:4]), int(k[5:]), 1).strftime("%b").lower()
        o += (f'<path d="{fillp}" fill="{bg}"/>'
              f'<path d="{curve}" fill="none" stroke="{RED}" stroke-width="2" stroke-opacity="{0.35 + 0.65 * (i+1)/len(keys):.2f}" stroke-linecap="round"/>'
              f'<text x="170" y="{base+4}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{c["lab"]}">{name}</text>')
    return svg(1200, 110 + len(keys) * 34 + 30, o)


def art_ring(d, c):
    days = d["days"][-365:]; mx = max(n for _, n in days) or 1; cx, cy, r0 = 600, 330, 150
    o = ""
    for i, (ds, n) in enumerate(days):
        a = -math.pi / 2 + 2 * math.pi * i / len(days)
        L = 6 + (n / mx) * 120 if n else 4
        x1, y1 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
        x2, y2 = cx + (r0 + L) * math.cos(a), cy + (r0 + L) * math.sin(a)
        col = RED if n else c["line"]; op = 0.35 + 0.65 * n / mx if n else 1
        o += f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-opacity="{op:.2f}" stroke-width="2.2" stroke-linecap="round"/>'
    for m in range(12):
        a = -math.pi / 2 + 2 * math.pi * m / 12
        idx = int(len(days) * m / 12); name = dt.date.fromisoformat(days[idx][0]).strftime("%b").lower()
        o += f'<text x="{cx + (r0 - 26) * math.cos(a):.1f}" y="{cy + (r0 - 26) * math.sin(a) + 4:.1f}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{c["lab"]}">{name}</text>'
    cur, best = streaks(d["days"])
    o += (f'<text x="{cx}" y="{cy - 6}" text-anchor="middle" font-family="{SANS}" font-size="52" font-weight="700" fill="{c["t1"]}" letter-spacing="-2">{fmt(d["total"])}</text>'
          f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" font-family="{SANS}" font-size="15" fill="{c["sub"]}">contributions · last 365 days</text>'
          f'<text x="{cx}" y="{cy + 46}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{RED}">{cur} day streak</text>')
    return svg(1200, 660, o)


ARTS = {"city": art_city, "ridge": art_ridge, "ring": art_ring}


def art_chain(d, c, miner=None):
    miner = miner or os.environ.get("MINER", "pickaxe")
    """Contribution chain: each week is a block, contributions are its txs, current week is being mined."""
    import hashlib
    days = d["days"]; weeks = [days[i:i+7] for i in range(0, len(days), 7)]
    shown = weeks[-7:]; mx = max((n for wk in shown for _, n in wk), default=1) or 1
    BW, BH, GAP, X0, Y0 = 140, 190, 24, 38, 110
    T = 0.35 * len(shown) + 1.2  # intro length
    o = (f'<text x="{X0}" y="50" font-family="{MONO}" font-size="13" fill="{c["sub"]}">'
         f'height <tspan fill="{c["t1"]}">{len(weeks)}</tspan> · txs <tspan fill="{c["t1"]}">{fmt(d["total"])}</tspan></text>')
    # a packet travelling along the chain, forever
    path_y = Y0 + BH / 2; x_end = X0 + (len(shown) - 1) * (BW + GAP)
    o += (f'<circle r="4" cy="{path_y}" fill="{RED}" opacity="0"><animate attributeName="cx" values="{X0+BW};{x_end}" dur="3s" begin="{T:.2f}s" repeatCount="indefinite"/>'
          f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.9;1" dur="3s" begin="{T:.2f}s" repeatCount="indefinite"/></circle>')
    def appear(i):
        f = (i * 0.35) / T; g = min(1, f + 0.25 / T)
        return f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{f:.3f};{g:.3f}" dur="{T:.2f}s" fill="freeze"/>'
    for i, wk in enumerate(shown):
        x = X0 + i * (BW + GAP); last = i == len(shown) - 1
        height = len(weeks) - len(shown) + i + 1; txs = sum(n for _, n in wk)
        h = hashlib.sha256(f"{wk[0][0]}:{txs}".encode()).hexdigest()
        if i:  # chain link to previous block
            lx = x - GAP
            o += (f'<g opacity="1">{appear(i)}<line x1="{lx}" y1="{Y0+BH/2}" x2="{x}" y2="{Y0+BH/2}" stroke="{c["line"]}" stroke-width="2"/>'
                  f'<rect x="{lx+5}" y="{Y0+BH/2-5}" width="14" height="10" rx="5" fill="none" stroke="{RED}" stroke-width="2"/></g>')
        o += f'<g opacity="1">{appear(i)}'
        if last:
            o += (f'<rect x="{x}" y="{Y0}" width="{BW}" height="{BH}" rx="12" fill="{c["cell"]}" stroke="{RED}" stroke-width="1.5" stroke-dasharray="6 5">'
                  f'<animate attributeName="stroke-dashoffset" values="0;-22" dur="1s" repeatCount="indefinite"/></rect>')
        else:
            o += f'<rect x="{x}" y="{Y0}" width="{BW}" height="{BH}" rx="12" fill="{c["cell"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
        o += (f'<text x="{x+16}" y="{Y0+30}" font-family="{MONO}" font-size="15" font-weight="700" fill="{c["t1"]}">#{height}</text>'
              f'<circle cx="{x+BW-20}" cy="{Y0+25}" r="5" fill="{RED}" fill-opacity="{1 if not last else 0.4}">'
              + ('<animate attributeName="fill-opacity" values="0.2;1;0.2" dur="1.2s" repeatCount="indefinite"/>' if last else '') + '</circle>')
        for j in range(7):  # day cells inside the block
            n = wk[j][1] if j < len(wk) else None
            cx = x + 16 + j * 16
            if n is None:
                o += f'<rect x="{cx}" y="{Y0+48}" width="12" height="12" rx="3" fill="none" stroke="{c["line"]}" stroke-dasharray="2 2"/>'
            elif n:
                o += f'<rect x="{cx}" y="{Y0+48}" width="12" height="12" rx="3" fill="{RED}" fill-opacity="{0.35+0.65*min(1,n/9):.2f}"/>'
            else:
                o += f'<rect x="{cx}" y="{Y0+48}" width="12" height="12" rx="3" fill="{c["alt"] if "alt" in c else c["line"]}"/>'
        o += (f'<text x="{x+16}" y="{Y0+92}" font-family="{MONO}" font-size="11" fill="{c["lab"]}" letter-spacing="1">TXS</text>'
              f'<text x="{x+16}" y="{Y0+120}" font-family="{SANS}" font-size="26" font-weight="700" fill="{c["t1"]}">{txs}</text>')
        if last:
            nonces = [hashlib.sha256(f"{h}{k}".encode()).hexdigest()[:8] for k in range(6)]
            frames = "".join(
                f'<text x="{x+16}" y="{Y0+150}" font-family="{MONO}" font-size="12" fill="{RED}" opacity="0">0x{nz}'
                f'<animate attributeName="opacity" values="{";".join("1" if q==k else "0" for q in range(6))}" calcMode="discrete" dur="0.9s" repeatCount="indefinite"/></text>'
                for k, nz in enumerate(nonces))
            o += (frames + f'<text x="{x+16}" y="{Y0+172}" font-family="{MONO}" font-size="11" fill="{c["sub"]}">mining…</text>'
                  f'<rect x="{x+80}" y="{Y0+164}" width="44" height="6" rx="3" fill="{c["line"]}"/>'
                  f'<rect x="{x+80}" y="{Y0+164}" width="0" height="6" rx="3" fill="{RED}"><animate attributeName="width" values="0;44;0" dur="2.4s" repeatCount="indefinite"/></rect>')
        else:
            o += (f'<text x="{x+16}" y="{Y0+150}" font-family="{MONO}" font-size="12" fill="{c["sub"]}">0x{h[:4]}…{h[-4:]}</text>'
                  f'<text x="{x+16}" y="{Y0+172}" font-family="{MONO}" font-size="11" fill="{RED}">✓ confirmed</text>')
        o += '</g>'
        if last: o += miner_fx(miner, x, Y0, BW, BH, c, T, len(wk))
    cur, best = streaks(days)
    o += (f'<text x="{X0}" y="{Y0+BH+50}" font-family="{MONO}" font-size="12" fill="{c["lab"]}">one block per week · one tx per contribution · '
          f'longest run <tspan fill="{c["t1"]}">{best} days</tspan> · current run <tspan fill="{RED}">{cur} days</tspan></text>')
    return svg(1200, Y0 + BH + 80, o)



def miner_fx(kind, x, y, bw, bh, c, T, filled=0):
    """Extra mining animation drawn over the pending block."""
    import math as m
    o = ""
    if kind == "pickaxe":
        # tiny pixel pickaxe digging the next empty day cell of the current week
        idx = min(filled, 6); cx, cy = x + 16 + idx * 16, y + 48
        art = ["..hhhh...", ".....hh..", "....s.hh.", "...s...h.", "..s....h.", ".s.......", "s........"]
        P = 3; D = 0.8
        px, py = cx - 9, cy + 23          # pivot = bottom-left end of the handle
        pix = "".join(f'<rect x="{i*P}" y="{(j-6)*P - P}" width="{P}" height="{P}" fill="{RED if ch=="h" else c["sub"]}"/>'
                      for j, row in enumerate(art) for i, ch in enumerate(row) if ch != ".")
        o += (f'<rect x="{cx}" y="{cy}" width="12" height="12" rx="3" fill="{RED}" opacity="0">'
              f'<animate attributeName="opacity" values="0.15;0.15;0.9;0.15" keyTimes="0;0.5;0.53;1" dur="{D}s" repeatCount="indefinite"/></rect>'
              f'<g transform="translate({px},{py})"><g>'
              f'<animateTransform attributeName="transform" type="rotate" values="-40;6;-40" keyTimes="0;0.5;1" calcMode="spline" '
              f'keySplines="0.7 0 1 1;0 0 0.3 1" dur="{D}s" repeatCount="indefinite"/>{pix}</g></g>')
        for k, (dx, dy) in enumerate([(8, -9), (13, -2), (4, -13)]):
            o += (f'<rect x="{cx+12}" y="{cy+2}" width="2" height="2" fill="{RED}" opacity="0">'
                  f'<animate attributeName="opacity" values="0;0;1;0" keyTimes="0;0.5;0.52;0.85" dur="{D}s" repeatCount="indefinite"/>'
                  f'<animateTransform attributeName="transform" type="translate" values="0,0;0,0;{dx},{dy}" keyTimes="0;0.5;0.85" dur="{D}s" repeatCount="indefinite"/></rect>')
    elif kind == "hash":
        import hashlib
        hs = [hashlib.sha256(str(i).encode()).hexdigest()[:8] for i in range(9)] + ["0000" + hashlib.sha256(b"win").hexdigest()[:4]]
        D = 3.0; n = len(hs)
        o += f'<rect x="{x+10}" y="{y+132}" width="{bw-20}" height="26" rx="6" fill="{c["fill"]}"/>'
        for i, h in enumerate(hs):
            win = i == n - 1
            vals = ";".join("1" if q == i else "0" for q in range(n))
            o += (f'<text x="{x+16}" y="{y+150}" font-family="{MONO}" font-size="12" fill="{RED if win else c["sub"]}" opacity="0"{" font-weight=\"700\"" if win else ""}>0x{h}'
                  f'<animate attributeName="opacity" values="{vals}" calcMode="discrete" dur="{D}s" repeatCount="indefinite"/></text>')
        f0 = (n - 1) / n
        o += (f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="{RED}" opacity="0">'
              f'<animate attributeName="opacity" values="0;0;0.18;0" keyTimes="0;{f0:.3f};{f0+0.02:.3f};1" dur="{D}s" repeatCount="indefinite"/></rect>'
              f'<text x="{x+bw-14}" y="{y+150}" text-anchor="end" font-family="{MONO}" font-size="11" font-weight="700" fill="{RED}" opacity="0">FOUND'
              f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{f0:.3f};{f0+0.01:.3f};1" dur="{D}s" repeatCount="indefinite"/></text>')
    elif kind == "drop":
        D = 2.4
        for k in range(6):
            sx = x + 22 + k * 19; b = k * D / 6
            o += (f'<rect x="{sx}" y="{y-70}" width="10" height="10" rx="2" fill="{RED}" opacity="0">'
                  f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.8;1" dur="{D}s" begin="{b:.2f}s" repeatCount="indefinite"/>'
                  f'<animateTransform attributeName="transform" type="translate" values="0,0;0,{110 + (k%3)*6}" calcMode="spline" keySplines="0.5 0 1 1" keyTimes="0;1" dur="{D}s" begin="{b:.2f}s" repeatCount="indefinite"/></rect>')
        o += (f'<text x="{x+bw/2}" y="{y-80}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{c["lab"]}">mempool</text>')
    return o


ARTS["chain"] = art_chain


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="fatihaura"); ap.add_argument("--style", default="grid", choices=list(STYLES) + ["all"])
    ap.add_argument("--mock", action="store_true"); ap.add_argument("--out", default="assets")
    ap.add_argument("--art", default="none", choices=["none", "all", "city", "ridge", "ring", "chain"])
    a = ap.parse_args(); data = mock() if a.mock else fetch(a.user); os.makedirs(a.out, exist_ok=True)
    for st in (STYLES if a.style == "all" else [a.style]):
        for th, c in THEMES.items():
            open(f"{a.out}/stats-{st}{'' if th=='dark' else '-light'}.svg", "w").write(STYLES[st](data, c))
    for ar in ([] if a.art == "none" else (ARTS if a.art == "all" else [a.art])):
        for th, c in THEMES.items():
            open(f"{a.out}/art-{ar}{'' if th=='dark' else '-light'}.svg", "w").write(ARTS[ar](data, c))

