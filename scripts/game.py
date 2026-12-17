"""Profile game: connect four, played through GitHub issues. Games restart automatically.

Issue titles:  xox|move|<0-8>   c4|drop|<0-6>   chess|move|<uci>   <game>|new
Usage in Actions:  python scripts/game.py --title "$TITLE" --user "$USER"
Local:             python scripts/game.py --render   (just redraw everything)
Writes games/state.json, assets/games/*.svg and the README block between GAMES markers.
Prints a short result line for the issue comment.
"""
import argparse, json, os, re, urllib.parse
import chess, sys
sys.path.insert(0, os.path.dirname(__file__))

REPO = "fatihaura/fatihaura"
RED = "#2EA043"
SANS = "'Inter', 'Helvetica Neue', Helvetica, Arial, 'DejaVu Sans', sans-serif"
MONO = "ui-monospace, Menlo, Consolas, 'DejaVu Sans Mono', monospace"
SYM = "'Segoe UI Symbol', 'DejaVu Sans', 'Noto Sans Symbols2', 'Apple Symbols', sans-serif"
THEMES = {
    "dark": dict(t1="#f0f3f6", sub="#8b949e", lab="#6e7681", line="#262c36", cell="#161b22", alt="#1c232d", piece2="#f0f3f6"),
    "light": dict(t1="#1f2328", sub="#57606a", lab="#8c959f", line="#d0d7de", cell="#f6f8fa", alt="#e6eaef", piece2="#1f2328"),
}
STATE = "games/state.json"
OUT = "assets/games"


# ---------------- state ----------------
def fresh(game):
    if game == "xox": return dict(board=[""] * 9, turn="X", winner=None, last=None, moves=0)
    if game == "c4": return dict(board=[[""] * 6 for _ in range(7)], turn="R", winner=None, last=None, moves=0)
    return dict(fen=chess.STARTING_FEN, winner=None, last=None, lastmove=None, moves=0)


def load():
    s = json.load(open(STATE)) if os.path.exists(STATE) else {}
    for g in ("xox", "c4", "chess"): s.setdefault(g, fresh(g))
    s.setdefault("players", {})
    return s


def lines_xox():
    return [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]


def c4_winner(b):
    for c in range(7):
        for r in range(6):
            p = b[c][r]
            if not p: continue
            for dc, dr in ((1,0),(0,1),(1,1),(1,-1)):
                if all(0 <= c+k*dc < 7 and 0 <= r+k*dr < 6 and b[c+k*dc][r+k*dr] == p for k in range(4)):
                    return p
    return "draw" if all(b[c][5] for c in range(7)) else None


def apply(s, title, user):
    parts = title.strip().split("|")
    g = parts[0].lower()
    if g != "c4": return False, "Only connect four is on the board right now."
    st = s[g]
    if st["winner"]: return False, "That game is over. Start a new one from the profile."
    if len(parts) < 3: return False, "Malformed move."
    mv = parts[2]
    if g == "xox":
        if not mv.isdigit() or not 0 <= int(mv) < 9 or st["board"][int(mv)]: return False, "That square is taken."
        st["board"][int(mv)] = st["turn"]
        b = st["board"]
        for a, bb, c in lines_xox():
            if b[a] and b[a] == b[bb] == b[c]: st["winner"] = b[a]
        if not st["winner"] and all(b): st["winner"] = "draw"
        desc = f'{st["turn"]} on square {int(mv)+1}'
        st["turn"] = "O" if st["turn"] == "X" else "X"
    elif g == "c4":
        if not mv.isdigit() or not 0 <= int(mv) < 7: return False, "Malformed column."
        col = st["board"][int(mv)]
        if all(col): return False, "That column is full."
        col[col.index("")] = st["turn"]
        st["winner"] = c4_winner(st["board"])
        desc = f'{"green" if st["turn"]=="R" else "white"} in column {int(mv)+1}'
        st["turn"] = "W" if st["turn"] == "R" else "R"
    else:
        board = chess.Board(st["fen"])
        try: m = chess.Move.from_uci(mv)
        except ValueError: return False, "Malformed move."
        if m not in board.legal_moves: return False, "That move isn't legal anymore. Someone moved first."
        desc = board.san(m); board.push(m)
        st["fen"] = board.fen(); st["lastmove"] = mv
        if board.is_game_over():
            r = board.result(); st["winner"] = {"1-0": "white", "0-1": "green"}.get(r, "draw")
    st["moves"] += 1; st["last"] = dict(user=user, move=desc)
    s["players"][user] = s["players"].get(user, 0) + 1
    if g == "c4" and st["winner"]:
        sc = s.setdefault("c4_score", {"G": 0, "W": 0, "D": 0})
        key = {"R": "G", "W": "W"}.get(st["winner"], "D"); sc[key] += 1
        s["c4_last"] = dict(user=user, result=key, moves=st["moves"])
        s["c4"] = fresh("c4")
        res = "It's a draw" if key == "D" else f'{"Green" if key == "G" else "White"} wins'
        return True, f"{res}! Winning move by @{user}. A new game has started."
    return True, f"{NAMES[g]}: {desc}."


NAMES = {"xox": "Tic-tac-toe", "c4": "Connect four", "chess": "Chess"}


# ---------------- drawing ----------------
def svg(w, h, body):
    from stats import svg as _svg
    return _svg(w, h, body)


def write(name, fn):
    os.makedirs(OUT, exist_ok=True)
    for th, c in THEMES.items():
        open(f"{OUT}/{name}{'' if th == 'dark' else '-light'}.svg", "w").write(fn(c))


def xox_cell(mark, win=False):
    def f(c):
        o = f'<rect x="4" y="4" width="112" height="112" rx="14" fill="{c["cell"]}" stroke="{RED if win else c["line"]}" stroke-width="{3 if win else 1.5}"/>'
        if mark == "X": o += f'<path d="M38 38 L82 82 M82 38 L38 82" stroke="{RED}" stroke-width="9" stroke-linecap="round"/>'
        if mark == "O": o += f'<circle cx="60" cy="60" r="23" fill="none" stroke="{c["piece2"]}" stroke-width="8"/>'
        return svg(120, 120, o)
    return f


def c4_board(st):
    def f(c):
        o = f'<rect x="2" y="2" width="556" height="476" rx="24" fill="{c["cell"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
        for col in range(7):
            for row in range(6):
                p = st["board"][col][row]; cx = 50 + col * 76; cy = 430 - row * 76
                fill = RED if p == "R" else (c["piece2"] if p == "W" else c["alt"])
                o += f'<circle cx="{cx}" cy="{cy}" r="30" fill="{fill}"/>'
        return svg(560, 480, o)
    return f


def c4_button(i):
    return lambda c: svg(80, 56, f'<rect x="6" y="6" width="68" height="44" rx="12" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>'
                                 f'<text x="40" y="35" text-anchor="middle" font-family="{MONO}" font-size="15" fill="{c["t1"]}">{i+1}<tspan fill="{RED}"> ↓</tspan></text>')


GLYPH = {"k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}


def chess_board(st):
    def f(c):
        b = chess.Board(st["fen"]); lm = st.get("lastmove"); hl = set()
        if lm: hl = {lm[:2], lm[2:4]}
        o = f'<rect x="1" y="1" width="558" height="558" rx="14" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>'
        for sq in chess.SQUARES:
            f_, r = chess.square_file(sq), chess.square_rank(sq); x = 24 + f_ * 64; y = 24 + (7 - r) * 64
            name = chess.square_name(sq)
            fill = c["alt"] if (f_ + r) % 2 == 0 else c["cell"]
            o += f'<rect x="{x}" y="{y}" width="64" height="64" fill="{fill}"/>'
            if name in hl: o += f'<rect x="{x}" y="{y}" width="64" height="64" fill="{RED}" fill-opacity="0.22"/>'
            p = b.piece_at(sq)
            if p:
                col = c["piece2"] if p.color else RED
                o += f'<text x="{x+32}" y="{y+48}" text-anchor="middle" font-family="{SYM}" font-size="46" fill="{col}">{GLYPH[p.symbol().lower()]}</text>'
        for i in range(8):
            o += (f'<text x="{24+i*64+32}" y="550" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{c["lab"]}">{"abcdefgh"[i]}</text>'
                  f'<text x="12" y="{24+i*64+36}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{c["lab"]}">{8-i}</text>')
        return svg(560, 560, o)
    return f


def label(txt):
    return lambda c: svg(1200, 70, f'<text x="600" y="44" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{c["lab"]}" letter-spacing="4">{txt}</text>')


# ---------------- README ----------------
def link(title):
    q = urllib.parse.urlencode({"title": title, "body": "Just press **Submit new issue**. The move is played automatically within a minute."})
    return f"https://github.com/{REPO}/issues/new?{q}"


def pic(name, width, alt):
    return (f'<picture><source media="(prefers-color-scheme: light)" srcset="{OUT}/{name}-light.svg" />'
            f'<img src="{OUT}/{name}.svg" width="{width}" alt="{alt}" /></picture>')


def status(g, st):
    who = {"X": "X", "O": "O", "R": "green", "W": "white"}
    if st["winner"]:
        res = "It's a draw." if st["winner"] == "draw" else f'{who.get(st["winner"], st["winner"]).capitalize()} wins.'
        return f'{res} <a href="{link(g + "|new")}">Start a new game</a>'
    if g == "chess":
        turn = "White" if chess.Board(st["fen"]).turn else "Green"
    else:
        turn = {"X": "X", "O": "O", "R": "Green", "W": "White"}[st["turn"]]
    last = f' · last move by @{st["last"]["user"]}: {st["last"]["move"]}' if st["last"] else ""
    return f"{turn} to play{last}"


def readme_block(s):
    st = s["c4"]
    btns = "".join(f'<a href="{link(f"c4|drop|{i}")}">{pic(f"c4-btn-{i}", 64, f"Drop in column {i+1}")}</a>' for i in range(7))
    o = [f'<p align="center">{pic("label-play", "100%", "Play")}</p>', "",
         f'<p align="center"><sub>CONNECT FOUR · click a column to drop your piece · four in a row wins</sub></p>',
         f'<p align="center">{btns}<br>{pic("c4-board", 448, "Connect four board")}</p>',
         f'<p align="center"><sub>{status("c4", st)}</sub></p>']
    sc = s.get("c4_score", {"G": 0, "W": 0, "D": 0}); games = sum(sc.values())
    line = f'GREEN {sc["G"]} · WHITE {sc["W"]} · DRAW {sc["D"]} · {games} GAME{"" if games == 1 else "S"} PLAYED'
    lr = s.get("c4_last")
    if lr:
        line += " · LAST GAME: DRAW" if lr["result"] == "D" else f' · LAST WIN: @{lr["user"]} ({"green" if lr["result"] == "G" else "white"})'
    o += [f'<p align="center"><sub>{line}</sub></p>']
    top = sorted(s["players"].items(), key=lambda kv: -kv[1])[:5]
    if top:
        o += [f'<p align="center"><sub>TOP PLAYERS · ' + " · ".join(f"@{u} ({n})" for u, n in top) + "</sub></p>"]
    return "\n".join(o)


def render(s):
    if not os.path.exists(f"{OUT}/label-play.svg"): write("label-play", label("PLAY"))   # static, draw once
    for i in range(7):
        if not os.path.exists(f"{OUT}/c4-btn-{i}.svg"): write(f"c4-btn-{i}", c4_button(i))
    write("c4-board", c4_board(s["c4"]))
    md = open("README.md").read()
    block = "<!-- GAMES:START -->\n" + readme_block(s) + "\n<!-- GAMES:END -->"
    md = re.sub(r"<!-- GAMES:START -->.*<!-- GAMES:END -->", lambda _: block, md, flags=re.S) if "GAMES:START" in md else md.rstrip() + "\n\n" + block + "\n"
    open("README.md", "w").write(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--title"); ap.add_argument("--user", default="someone"); ap.add_argument("--render", action="store_true")
    a = ap.parse_args(); s = load(); msg = "Redrawn."
    if a.title:
        ok, msg = apply(s, a.title, a.user)
        if not ok: print(msg); raise SystemExit(0)
    os.makedirs("games", exist_ok=True); json.dump(s, open(STATE, "w"), indent=1)
    render(s); print(msg)
