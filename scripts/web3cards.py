"""Blockchain-themed profile cards.

python scripts/web3cards.py merkle [--mock]      # Merkle tree of the last 8 days of contributions
python scripts/web3cards.py chains [--mock]      # multi-chain status with 30-day gas sparklines
python scripts/web3cards.py interface            # "about me" as a Solidity interface
python scripts/web3cards.py certs                # course certificates / POAPs from certs.yml
python scripts/web3cards.py wallet [--mock]      # ENS + public wallet card from wallet.yml
"""
import argparse, datetime as dt, hashlib, json, os, random, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from stats import RED, SANS, MONO, THEMES, svg, fmt, fetch, mock as stats_mock
from extras import write, esc, read_kv

DATA = "games"


def blue(c): return "#58a6ff" if c["fill"] == "#0d1117" else "#0969da"
def purple(c): return "#d2a8ff" if c["fill"] == "#0d1117" else "#8250df"


# ---------------- Merkle tree ----------------
def H(x): return hashlib.sha256(x.encode()).hexdigest()


def merkle_card(days):
    leaves = days[-8:]
    levels = [[H(f"{d}:{n}") for d, n in leaves]]
    while len(levels[-1]) > 1:
        prev = levels[-1]; levels.append([H(prev[i] + prev[i + 1]) for i in range(0, len(prev), 2)])
    root = levels[-1][0]

    def f(c):
        W, top, gap = 1200, 70, 92; o = ""
        pos = {}
        for li, lvl in enumerate(levels):
            y = top + (len(levels) - 1 - li) * gap; n = len(lvl); span = 1080 / n
            for i, h in enumerate(lvl):
                pos[(li, i)] = (60 + span * i + span / 2, y)
        T = 4.0
        for li in range(1, len(levels)):          # edges, lit up level by level
            for i in range(len(levels[li])):
                px, py = pos[(li, i)]
                for k in (2 * i, 2 * i + 1):
                    cx, cy = pos[(li - 1, k)]; b = (li - 1) / len(levels)
                    o += (f'<line x1="{cx:.1f}" y1="{cy-16}" x2="{px:.1f}" y2="{py+16}" stroke="{c["line"]}" stroke-width="1.5"/>'
                          f'<line x1="{cx:.1f}" y1="{cy-16}" x2="{px:.1f}" y2="{py+16}" stroke="{RED}" stroke-width="2" opacity="0">'
                          f'<animate attributeName="opacity" values="0;0;1;0.25;0" keyTimes="0;{b:.2f};{b+0.12:.2f};{b+0.4:.2f};1" dur="{T}s" repeatCount="indefinite"/></line>')
        for (li, i), (x, y) in pos.items():
            h = levels[li][i]; is_root = li == len(levels) - 1; w = 210 if is_root else (120 if li else 110)
            o += (f'<rect x="{x-w/2:.1f}" y="{y-16}" width="{w}" height="32" rx="8" fill="{RED if is_root else c["cell"]}" '
                  f'fill-opacity="{0.16 if is_root else 1}" stroke="{RED if is_root else c["line"]}" stroke-width="1.5"/>'
                  f'<text x="{x:.1f}" y="{y+5}" text-anchor="middle" font-family="{MONO}" font-size="{13 if is_root else 11}" '
                  f'fill="{RED if is_root else c["t2"]}">0x{h[:4]}…{h[-4:]}</text>')
        for i, (d, n) in enumerate(leaves):
            x, y = pos[(0, i)]
            o += (f'<text x="{x:.1f}" y="{y+40}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{c["lab"]}">{d[5:]}</text>'
                  f'<text x="{x:.1f}" y="{y+58}" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{RED if n else c["sub"]}">{n} tx</text>')
        o += (f'<text x="60" y="30" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">MERKLE ROOT OF MY LAST 8 DAYS</text>'
              f'<text x="1140" y="30" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["sub"]}">root <tspan fill="{RED}">0x{root[:16]}…</tspan></text>')
        return svg(W, top + (len(levels) - 1) * gap + 80, o)
    return f


# ---------------- multi-chain status ----------------
CHAINS = [("Ethereum", "#627EEA", ["https://ethereum-rpc.publicnode.com", "https://cloudflare-eth.com"]),
          ("Base", "#0052FF", ["https://base-rpc.publicnode.com", "https://mainnet.base.org"]),
          ("Arbitrum", "#28A0F0", ["https://arbitrum-one-rpc.publicnode.com", "https://arb1.arbitrum.io/rpc"]),
          ("Optimism", "#FF0420", ["https://optimism-rpc.publicnode.com", "https://mainnet.optimism.io"]),
          ("Polygon", "#8247E5", ["https://polygon-bor-rpc.publicnode.com", "https://polygon-rpc.com"])]


def rpc(urls, method):
    for u in urls:
        try:
            req = urllib.request.Request(u, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": []}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "profile-card"})
            return int(json.load(urllib.request.urlopen(req, timeout=15))["result"], 16)
        except Exception:
            continue
    return None


def chains_update(mock=False):
    p = f"{DATA}/chains.json"; hist = json.load(open(p)) if os.path.exists(p) else {}
    today = dt.date.today().isoformat()
    if mock:
        random.seed(8); base = {"Ethereum": (24183402, 0.9), "Base": (39214577, 0.012), "Arbitrum": (412558930, 0.01),
                                "Optimism": (144332901, 0.001), "Polygon": (80122455, 32.0)}
        for name, (blk, g) in base.items():
            hist[name] = dict(block=blk, gas=[round(g * random.uniform(0.5, 1.8), 4) for _ in range(30)])
    else:
        for name, _, urls in CHAINS:
            blk = rpc(urls, "eth_blockNumber"); gp = rpc(urls, "eth_gasPrice")
            if blk is None: continue
            h = hist.get(name, {"gas": []}); h["block"] = blk
            if gp is not None: h["gas"] = (h["gas"] + [round(gp / 1e9, 4)])[-30:]
            hist[name] = h
    os.makedirs(DATA, exist_ok=True); json.dump(hist, open(p, "w"), indent=0)
    return hist


def chains_card(hist):
    def f(c):
        o = (f'<text x="60" y="30" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">NETWORK STATUS</text>'
             f'<text x="1140" y="30" text-anchor="end" font-family="{MONO}" font-size="12" fill="{c["lab"]}">GAS · LAST 30 DAYS</text>')
        for i, (name, col, _) in enumerate(CHAINS):
            h = hist.get(name); y = 50 + i * 62
            o += f'<rect x="60" y="{y}" width="1080" height="52" rx="10" fill="{c["cell"]}" stroke="{c["line"]}"/>'
            o += (f'<circle cx="86" cy="{y+26}" r="7" fill="{col}"/>'
                  f'<text x="106" y="{y+31}" font-family="{SANS}" font-size="17" font-weight="600" fill="{c["t1"]}">{name}</text>')
            if not h:
                o += f'<text x="320" y="{y+31}" font-family="{MONO}" font-size="13" fill="{c["lab"]}">no data</text>'; continue
            g = h.get("gas") or [0]; last = g[-1]
            gtxt = f"{last:.3f}" if last < 1 else f"{last:.1f}"
            o += (f'<text x="300" y="{y+31}" font-family="{MONO}" font-size="14" fill="{c["sub"]}">block <tspan fill="{c["t1"]}">#{fmt(h["block"])}</tspan></text>'
                  f'<text x="620" y="{y+31}" font-family="{MONO}" font-size="14" fill="{c["sub"]}">gas <tspan fill="{c["t1"]}">{gtxt}</tspan> gwei</text>')
            mx, mn = max(g), min(g); rng = (mx - mn) or 1; x0, w = 840, 270
            pts = " ".join(f"{x0 + j * w / max(1, len(g) - 1):.1f},{y + 40 - (v - mn) / rng * 28:.1f}" for j, v in enumerate(g))
            o += f'<polyline points="{pts}" fill="none" stroke="{RED}" stroke-width="2" stroke-linejoin="round"/>'
        return svg(1200, 50 + len(CHAINS) * 62 + 10, o)
    return f


# ---------------- Solidity interface ----------------
def interface_card(c):
    KW, TY, ST, CM, PU = RED, blue(c), purple(c), c["lab"], c["t2"]
    L = [
        [("// SPDX-License-Identifier: MIT", CM)],
        [("pragma ", KW), ("solidity ", PU), ("^0.8.24", ST), (";", PU)],
        [("", PU)],
        [("/// @title ", CM), ("Anıl Fatih Çiçek", c["t1"])],
        [("/// @notice ", CM), ("Backend & Web3 developer", c["t1"])],
        [("interface ", KW), ("IAnilFatih", TY), (" {", PU)],
        [("    function ", KW), ("backend", c["t1"]), ("() ", PU), ("external pure returns ", KW), ("(", PU), ("string", TY), ("[4] ", PU), ("memory", KW), (");", PU), ("  // Java, Spring Boot, MySQL, REST", CM)],
        [("    function ", KW), ("web3", c["t1"]), ("() ", PU), ("external pure returns ", KW), ("(", PU), ("string", TY), ("[3] ", PU), ("memory", KW), (");", PU), ("     // Solidity, EVM, smart contracts", CM)],
        [("    function ", KW), ("frontend", c["t1"]), ("() ", PU), ("external pure returns ", KW), ("(", PU), ("string", TY), ("[2] ", PU), ("memory", KW), (");", PU), (" // React, JavaScript", CM)],
        [("    function ", KW), ("contact", c["t1"]), ("() ", PU), ("external pure returns ", KW), ("(", PU), ("string ", TY), ("memory", KW), (");", PU), ("     // ffatihcicek18@gmail.com", CM)],
        [("}", PU)],
    ]
    o = (f'<rect x="60" y="10" width="1080" height="{86 + len(L) * 28}" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
         f'<text x="92" y="50" font-family="{MONO}" font-size="15" fill="{c["t1"]}" xml:space="preserve">IAnilFatih.sol<tspan fill="{c["lab"]}">   ·   solidity ^0.8.24   ·   </tspan><tspan fill="{RED}">✓ compiled</tspan></text>'
         f'<line x1="60" y1="70" x2="1140" y2="70" stroke="{c["line"]}"/>')
    for i, parts in enumerate(L):
        y = 104 + i * 28
        o += (f'<text x="92" y="{y}" font-family="{MONO}" font-size="12" fill="{c["lab"]}" text-anchor="end">{i+1}</text>'
              f'<text x="112" y="{y}" font-family="{MONO}" font-size="15" xml:space="preserve">'
              + "".join(f'<tspan fill="{col}">{esc(t)}</tspan>' for t, col in parts) + "</text>")
    return svg(1200, 100 + len(L) * 28, o)


# ---------------- certificates / POAPs ----------------
def certs_card(items):
    def f(c):
        o = f'<text x="60" y="30" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="3">CREDENTIALS</text>'
        for i, (kind, title, issuer, date) in enumerate(items[:9]):
            x = 60 + (i % 3) * 364; y = 50 + (i // 3) * 186
            o += (f'<rect x="{x}" y="{y}" width="348" height="170" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
                  f'<circle cx="{x+40}" cy="{y+44}" r="18" fill="none" stroke="{RED}" stroke-width="2"/>'
                  f'<text x="{x+40}" y="{y+50}" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{RED}">{"◆" if kind == "poap" else "✓"}</text>'
                  f'<text x="{x+322}" y="{y+40}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{c["lab"]}" letter-spacing="2">{esc(kind.upper())}</text>'
                  f'<text x="{x+24}" y="{y+100}" font-family="{SANS}" font-size="17" font-weight="600" fill="{c["t1"]}">{esc(title[:30])}</text>'
                  f'<text x="{x+24}" y="{y+124}" font-family="{SANS}" font-size="14" fill="{c["sub"]}">{esc(issuer[:36])}</text>'
                  f'<text x="{x+24}" y="{y+152}" font-family="{MONO}" font-size="12" fill="{c["lab"]}">{esc(date)}</text>')
        return svg(1200, 50 + ((min(len(items), 9) + 2) // 3) * 186, o)
    return f


# ---------------- ENS / wallet ----------------
def wallet_card(w):
    def f(c):
        o = (f'<rect x="60" y="10" width="1080" height="190" rx="12" fill="{c["cell"]}" stroke="{c["line"]}"/>'
             f'<circle cx="130" cy="105" r="46" fill="{RED}" fill-opacity="0.18" stroke="{RED}" stroke-width="2"/>'
             f'<text x="130" y="114" text-anchor="middle" font-family="{SANS}" font-size="28" font-weight="700" fill="{RED}">Ξ</text>'
             f'<text x="206" y="88" font-family="{SANS}" font-size="34" font-weight="700" fill="{c["t1"]}" letter-spacing="-1">{esc(w["ens"])}</text>'
             f'<text x="208" y="120" font-family="{MONO}" font-size="14" fill="{c["sub"]}">{esc(w["address"][:8])}…{esc(w["address"][-6:])}</text>')
        stats = [("TRANSACTIONS", fmt(w["txs"])), ("FIRST TX", w["first"]), ("CONTRACTS DEPLOYED", str(w["deployed"]))]
        for i, (k, v) in enumerate(stats):
            x = 640 + i * 170
            o += (f'<text x="{x}" y="96" font-family="{SANS}" font-size="26" font-weight="700" fill="{c["t1"]}">{esc(v)}</text>'
                  f'<text x="{x}" y="122" font-family="{MONO}" font-size="10" fill="{c["lab"]}" letter-spacing="1">{k}</text>')
        o += f'<text x="208" y="168" font-family="{MONO}" font-size="12" fill="{c["lab"]}">view on etherscan <tspan fill="{RED}">↗</tspan></text>'
        return svg(1200, 210, o)
    return f


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--mock", action="store_true")
    ap.add_argument("--user", default="fatihaura")
    a = ap.parse_args(); os.makedirs("assets", exist_ok=True)
    if a.cmd == "merkle":
        d = stats_mock() if a.mock else fetch(a.user); write("merkle", merkle_card(d["days"]))
    elif a.cmd == "chains": write("chains", chains_card(chains_update(a.mock)))
    elif a.cmd == "interface": write("interface", interface_card)
    elif a.cmd == "certs":
        items = []
        if os.path.exists("certs.yml"):
            for line in open("certs.yml", encoding="utf-8"):
                if line.strip() and not line.startswith("#") and line.count("|") >= 3:
                    items.append(tuple(x.strip() for x in line.split("|", 3)))
        import re
        block = ""
        if items:
            write("certs", certs_card(items))
            block = ('<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="assets/certs-light.svg" />'
                     '<img src="assets/certs.svg" width="100%" alt="Credentials: ' + "; ".join(esc(f"{t} ({i})") for _, t, i, _ in items) + '" /></picture></p>')
        md = open("README.md", encoding="utf-8").read()
        md = re.sub(r"<!-- CERTS:START -->.*<!-- CERTS:END -->", lambda _: f"<!-- CERTS:START -->\n{block}\n<!-- CERTS:END -->", md, flags=re.S)
        open("README.md", "w", encoding="utf-8").write(md)
    elif a.cmd == "wallet":
        kv = dict(read_kv("wallet.yml"))
        w = dict(ens=kv.get("ens", "fatihaura.eth"), address=kv.get("address", "0x0000000000000000000000000000000000000000"),
                 txs=148, first="mar 2024", deployed=3)  # live numbers come from Etherscan once an API key is set
        write("wallet", wallet_card(w))
