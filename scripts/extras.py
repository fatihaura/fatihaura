"""Extra profile cards: API-style about card, live Ethereum card, uptime board, guestbook.

python scripts/extras.py api                      # static about card
python scripts/extras.py eth [--mock]             # live Ethereum stats (public RPC + CoinGecko)
python scripts/extras.py uptime [--mock]          # ping the site, keep 90 days of history
python scripts/extras.py sign --user U --body B   # add a guestbook entry (from an issue)
python scripts/extras.py guestbook                # redraw the guestbook
"""
import argparse, datetime as dt, hashlib, html, json, os, random, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from stats import RED, SANS, MONO, THEMES, svg, fmt

SITE = "https://www.ulvane.xyz/"
REPO = "fatihaura/fatihaura"
DATA = "games"


def write(name, fn):
    for th, c in THEMES.items():
        open(f"assets/{name}{'' if th == 'dark' else '-light'}.svg", "w").write(fn(c))


def esc(t): return html.escape(t, quote=True)


# ---------------- API-style about card ----------------
def api_card(c):
    key, strc, num, pun = c["t2"], RED, "#58a6ff" if c["fill"] == "#0d1117" else "#0969da", c["lab"]
    lines = [
        [("{", pun)],
        [('  "name"', key), (": ", pun), ('"Anıl Fatih Çiçek"', strc), (",", pun)],
        [('  "role"', key), (": ", pun), ('"Backend & Web3 developer"', strc), (",", pun)],
        [('  "backend"', key), (": ", pun), ('["Java", "Spring Boot", "MySQL", "REST"]', strc), (",", pun)],
        [('  "web3"', key), (": ", pun), ('["Solidity", "EVM", "smart contracts"]', strc), (",", pun)],
        [('  "frontend"', key), (": ", pun), ('["React", "JavaScript"]', strc), (",", pun)],
        [('  "languages"', key), (": ", pun), ('["Turkish", "English"]', strc), (",", pun)],
        [('  "contact"', key), (": ", pun), ('"ffatihcicek18@gmail.com"', strc)],
        [("}", pun)],
    ]
    o = (f'<rect x="60" y="10" width="1080" height="{90 + len(lines) * 30}" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
         f'<text x="92" y="52" font-family="{MONO}" font-size="16" fill="{c["t1"]}" xml:space="preserve"><tspan fill="{RED}" font-weight="700">GET</tspan> /api/v1/me'
         f'<tspan fill="{c["lab"]}">   →   </tspan><tspan fill="{RED}">200 OK</tspan><tspan fill="{c["lab"]}">  ·  application/json  ·  12ms</tspan></text>'
         f'<line x1="60" y1="72" x2="1140" y2="72" stroke="{c["line"]}"/>')
    for i, parts in enumerate(lines):
        y = 108 + i * 30; spans = "".join(f'<tspan fill="{col}">{esc(t)}</tspan>' for t, col in parts)
        o += f'<text x="92" y="{y}" font-family="{MONO}" font-size="17" xml:space="preserve">{spans}</text>'
    return svg(1200, 110 + len(lines) * 30, o)


# ---------------- Ethereum ----------------
def rpc(method):
    for url in ("https://ethereum-rpc.publicnode.com", "https://cloudflare-eth.com", "https://eth.llamarpc.com"):
        try:
            req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": []}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "profile-card"})
            return int(json.load(urllib.request.urlopen(req, timeout=15))["result"], 16)
        except Exception:
            continue
    raise RuntimeError("no rpc")


def eth_data(mock=False):
    if mock: return dict(block=24_183_402, gwei=0.87, price=3412.55, change=2.31, at="2026-12-17 06:17 UTC")
    block = rpc("eth_blockNumber"); gwei = rpc("eth_gasPrice") / 1e9
    req = urllib.request.Request("https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd&include_24hr_change=true",
                                 headers={"User-Agent": "profile-card"})
    p = json.load(urllib.request.urlopen(req, timeout=15))["ethereum"]
    return dict(block=block, gwei=gwei, price=p["usd"], change=p.get("usd_24h_change", 0.0),
                at=dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))


def eth_card(e):
    def f(c):
        up = e["change"] >= 0; chg = f'{"▲" if up else "▼"} {abs(e["change"]):.2f}%'
        o = (f'<rect x="10" y="10" width="570" height="250" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
             f'<text x="40" y="52" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">ETHEREUM MAINNET</text>'
             f'<circle cx="540" cy="47" r="5" fill="{RED}"><animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/></circle>'
             f'<text x="40" y="112" font-family="{SANS}" font-size="44" font-weight="700" fill="{c["t1"]}" letter-spacing="-2">#{fmt(e["block"])}</text>'
             f'<text x="40" y="138" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="1">LATEST BLOCK</text>'
             f'<line x1="40" y1="164" x2="550" y2="164" stroke="{c["line"]}"/>'
             f'<text x="40" y="202" font-family="{SANS}" font-size="24" font-weight="700" fill="{c["t1"]}">{e["gwei"]:.2f} <tspan font-size="14" fill="{c["sub"]}">gwei</tspan></text>'
             f'<text x="40" y="226" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="1">GAS</text>'
             f'<text x="260" y="202" font-family="{SANS}" font-size="24" font-weight="700" fill="{c["t1"]}">${e["price"]:,.0f}</text>'
             f'<text x="260" y="226" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="1">ETH · <tspan fill="{RED if up else "#f85149"}">{chg}</tspan></text>'
             f'<text x="550" y="226" text-anchor="end" font-family="{MONO}" font-size="10" fill="{c["lab"]}">{e["at"]}</text>')
        return svg(590, 270, o)
    return f


# ---------------- uptime ----------------
def uptime_update(mock=False):
    p = f"{DATA}/uptime.json"; hist = json.load(open(p)) if os.path.exists(p) else {}
    if mock:
        random.seed(5); today = dt.date(2026, 12, 17)
        for i in range(90):
            d = (today - dt.timedelta(days=89 - i)).isoformat()
            hist[d] = dict(up=random.random() > 0.03, ms=random.randint(80, 260))
    else:
        t = time.time()
        try:
            urllib.request.urlopen(urllib.request.Request(SITE, headers={"User-Agent": "uptime-check"}), timeout=20)
            ok = True
        except Exception:
            ok = False
        hist[dt.date.today().isoformat()] = dict(up=ok, ms=int((time.time() - t) * 1000))
    hist = dict(sorted(hist.items())[-90:]); os.makedirs(DATA, exist_ok=True); json.dump(hist, open(p, "w"), indent=0)
    return hist


def uptime_card(hist):
    def f(c):
        days = list(hist.items())[-90:]; n = len(days) or 1
        upc = sum(1 for _, v in days if v["up"]); pct = 100 * upc / n if days else None
        ms = [v["ms"] for _, v in days if v["up"]]; avg = sum(ms) / len(ms) if ms else 0
        ok = not days or days[-1][1]["up"]
        o = (f'<rect x="10" y="10" width="570" height="250" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
             f'<text x="40" y="52" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">ULVANE.XYZ · STATUS</text>'
             f'<text x="550" y="52" text-anchor="end" font-family="{MONO}" font-size="12" fill="{RED if ok else "#f85149"}">● {"operational" if ok else "down"}</text>'
             f'<text x="40" y="112" font-family="{SANS}" font-size="44" font-weight="700" fill="{c["t1"]}" letter-spacing="-2">{"collecting…" if pct is None else f"{pct:.2f}%"}</text>'
             f'<text x="40" y="138" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="1">UPTIME · LAST {len(days)} DAYS · AVG {avg:.0f}MS</text>')
        bw = 510 / 90
        for i in range(90):
            j = i - (90 - len(days)); x = 40 + i * bw
            if j < 0: col, op = c["line"], 1
            else: col, op = (RED, 1) if days[j][1]["up"] else ("#f85149", 1)
            o += f'<rect x="{x:.1f}" y="170" width="{bw-1.6:.1f}" height="44" rx="1.5" fill="{col}" fill-opacity="{op}"/>'
        o += (f'<text x="40" y="236" font-family="{MONO}" font-size="10" fill="{c["lab"]}">90 days ago</text>'
              f'<text x="550" y="236" text-anchor="end" font-family="{MONO}" font-size="10" fill="{c["lab"]}">today</text>')
        return svg(590, 270, o)
    return f


# ---------------- guestbook ----------------
def gb_load():
    p = f"{DATA}/guestbook.json"
    return json.load(open(p)) if os.path.exists(p) else []


def gb_sign(user, body):
    msg = " ".join((body or "").replace("<!--", " ").split())
    for junk in ("Write your message here", "Write a short message, then press Submit new issue.", "Write a short message, then press Create."):
        msg = msg.replace(junk, "").strip()
    msg = msg[:64] or "gm"
    entries = gb_load()
    h = hashlib.sha256(f"{user}{msg}{time.time()}".encode()).hexdigest()
    entries.insert(0, dict(user=user, msg=msg, tx=h, at=dt.date.today().isoformat()))
    os.makedirs(DATA, exist_ok=True); json.dump(entries[:200], open(f"{DATA}/guestbook.json", "w"), indent=1)
    return f'Signed! tx 0x{h[:6]}…{h[-4:]} is in the guestbook.'


def gb_card(entries):
    def f(c):
        rows = entries[:6]; total = len(entries)
        o = (f'<text x="60" y="34" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">GUESTBOOK · {total} SIGNATURE{"" if total == 1 else "S"}</text>')
        if not rows:
            o += f'<text x="60" y="80" font-family="{SANS}" font-size="17" fill="{c["sub"]}">No signatures yet. Be the first transaction.</text>'
        for i, e in enumerate(rows):
            y = 56 + i * 52
            o += (f'<rect x="60" y="{y}" width="1080" height="44" rx="8" fill="{c["cell"]}" stroke="{c["line"]}"/>'
                  f'<text x="80" y="{y+28}" font-family="{MONO}" font-size="13" fill="{RED}">0x{e["tx"][:6]}…{e["tx"][-4:]}</text>'
                  f'<text x="230" y="{y+28}" font-family="{MONO}" font-size="13" fill="{c["lab"]}">from</text>'
                  f'<text x="272" y="{y+28}" font-family="{MONO}" font-size="13" fill="{c["t1"]}">@{esc(e["user"][:20])}</text>'
                  f'<text x="470" y="{y+28}" font-family="{SANS}" font-size="15" fill="{c["t2"]}">“{esc(e["msg"])}”</text>'
                  f'<text x="1120" y="{y+28}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{c["lab"]}">{e["at"]}</text>')
        h = 56 + max(1, len(rows)) * 52 + 10
        return svg(1200, h, o)
    return f


def gb_button(c):
    return svg(420, 64, f'<rect x="2" y="2" width="416" height="60" rx="10" fill="none" stroke="{RED}" stroke-width="1.5"/>'
                        f'<text x="210" y="38" text-anchor="middle" font-family="{MONO}" font-size="16" fill="{c["t1"]}">sign the guestbook <tspan fill="{RED}">→ send tx</tspan></text>')


# ---------------- now card (driven by now.yml) ----------------
def read_kv(path):
    out = []
    if not os.path.exists(path): return out
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line: continue
        k, v = line.split(":", 1); out.append((k.strip().lower(), v.strip()))
    return out


def now_card(items, updated):
    def f(c):
        o = (f'<text x="60" y="34" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">NOW</text>'
             f'<text x="1140" y="34" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["lab"]}">updated {esc(updated)}</text>')
        rows = (len(items) + 1) // 2
        for i, (k, v) in enumerate(items[:6]):
            x = 60 + (i % 2) * 550; y = 56 + (i // 2) * 96
            o += (f'<rect x="{x}" y="{y}" width="530" height="80" rx="10" fill="{c["cell"]}" stroke="{c["line"]}"/>'
                  f'<text x="{x+24}" y="{y+30}" font-family="{MONO}" font-size="11" fill="{RED}" letter-spacing="2">{esc(k.upper())}</text>'
                  f'<text x="{x+24}" y="{y+58}" font-family="{SANS}" font-size="18" fill="{c["t1"]}">{esc(v[:48])}</text>')
        return svg(1200, 56 + rows * 96 + 4, o)
    return f


def do_now():
    kv = read_kv("now.yml"); upd = dict(kv).get("updated") or dt.date.today().strftime("%b %Y").lower()
    items = [(k, v) for k, v in kv if k != "updated" and v]
    write("now", now_card(items, upd))


# ---------------- project cards (driven by projects.yml) ----------------
def gh(url):
    h = {"User-Agent": "profile-card", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"): h["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=15))


def ago(iso):
    if not iso: return ""
    d = (dt.datetime.utcnow() - dt.datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S")).days
    return "today" if d == 0 else (f"{d}d ago" if d < 7 else (f"{d//7}w ago" if d < 60 else f"{d//30}mo ago"))


def wrap(t, n=34):
    words, lines, cur = t.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur: lines.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    return (lines + ["", ""])[:2]


def project_card(name, desc, tags, stars, upd):
    def f(c):
        d1, d2 = wrap(desc)
        o = (f'<rect x="2" y="2" width="586" height="226" rx="12" fill="{c["cell"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
             f'<text x="30" y="50" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="2">fatihaura /</text>'
             f'<text x="30" y="84" font-family="{SANS}" font-size="28" font-weight="700" fill="{c["t1"]}" letter-spacing="-1">{esc(name[:26])}</text>'
             f'<text x="556" y="52" text-anchor="end" font-family="{SANS}" font-size="20" fill="{RED}">↗</text>'
             f'<text x="30" y="118" font-family="{SANS}" font-size="16" fill="{c["sub"]}">{esc(d1)}</text>'
             f'<text x="30" y="142" font-family="{SANS}" font-size="16" fill="{c["sub"]}">{esc(d2)}</text>')
        x = 30
        for t in tags[:3]:
            w = len(t) * 8.5 + 24
            o += (f'<rect x="{x}" y="166" width="{w}" height="28" rx="14" fill="none" stroke="{c["line"]}"/>'
                  f'<text x="{x+w/2}" y="185" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c["t2"]}">{esc(t)}</text>'); x += w + 8
        o += f'<text x="556" y="185" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["lab"]}">★ {stars}{" · " + upd if upd else ""}</text>'
        return svg(590, 230, o)
    return f


def label_svg(txt):
    return lambda c: svg(1200, 70, f'<text x="600" y="44" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="4">{txt}</text>')


def do_projects():
    import re as _re
    rows = []
    if os.path.exists("projects.yml"):
        for line in open("projects.yml", encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "|" in line:
                n, d = [x.strip() for x in line.split("|", 1)]; rows.append((n, d))
    block = ""
    if rows:
        write("projects-title", label_svg("PROJECTS")); cards = []
        for n, d in rows:
            try:
                r = gh(f"https://api.github.com/repos/{REPO.split('/')[0]}/{n}"); langs = list(gh(r["languages_url"]).keys())
                stars, upd = r.get("stargazers_count", 0), ago(r.get("pushed_at"))
            except Exception:
                stars, upd, langs = 0, "", []
            write(f"project-{n}", project_card(n, d, langs, stars, upd))
            cards.append(f'<a href="https://github.com/{REPO.split("/")[0]}/{n}"><picture><source media="(prefers-color-scheme: light)" srcset="assets/project-{n}-light.svg" />'
                         f'<img src="assets/project-{n}.svg" width="49%" alt="{esc(n)}: {esc(d)}" /></picture></a>')
        block = ('<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="assets/projects-title-light.svg" />'
                 '<img src="assets/projects-title.svg" width="100%" alt="Projects" /></picture></p>\n\n<p align="center">\n  ' + "\n  ".join(cards) + "\n</p>")
    md = open("README.md", encoding="utf-8").read()
    md = _re.sub(r"<!-- PROJECTS:START -->.*<!-- PROJECTS:END -->", lambda _: f"<!-- PROJECTS:START -->\n{block}\n<!-- PROJECTS:END -->", md, flags=_re.S)
    open("README.md", "w", encoding="utf-8").write(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--mock", action="store_true")
    ap.add_argument("--user", default="someone"); ap.add_argument("--body", default="")
    a = ap.parse_args(); os.makedirs("assets", exist_ok=True)
    if a.cmd == "api": write("api-me", api_card)
    elif a.cmd == "eth":
        try: write("eth", eth_card(eth_data(a.mock)))
        except Exception as ex: print("eth skipped:", ex)   # keep yesterday's card
    elif a.cmd == "uptime": write("uptime", uptime_card(uptime_update(a.mock)))
    elif a.cmd == "sign": print(gb_sign(a.user, a.body)); write("guestbook", gb_card(gb_load())); write("btn-sign", gb_button)
    elif a.cmd == "guestbook": write("guestbook", gb_card(gb_load())); write("btn-sign", gb_button)
    elif a.cmd == "now": do_now()
    elif a.cmd == "projects": do_projects()
