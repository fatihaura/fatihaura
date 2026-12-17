"""Embed subsetted Inter + JetBrains Mono into an SVG so it renders identically on every device."""
import base64, io, os, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont

FONTDIR = os.environ.get("FONTDIR", os.path.join(os.path.dirname(__file__), "..", "fonts"))
FACES = [("PInter", 400, "inter", "400"), ("PInter", 700, "inter", "700"),
         ("PMono", 400, "jetbrains-mono", "400"), ("PMono", 700, "jetbrains-mono", "700")]


def _sub(path, text):
    f = TTFont(path); opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["*"]
    s = subset.Subsetter(opts); s.populate(text=text); s.subset(f)
    b = io.BytesIO(); f.flavor = "woff2"; f.save(b); return base64.b64encode(b.getvalue()).decode()


def embed(svg):
    text = "".join(set(re.sub(r"<[^>]+>", "", svg))) + " "
    css = ""
    for fam, w, name, wt in FACES:
        for rng in ("latin", "latin-ext"):
            p = os.path.join(FONTDIR, f"{name}-{rng}-{wt}-normal.woff2")
            if os.path.exists(p):
                css += f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{_sub(p, text)}) format('woff2');}}"
    svg = svg.replace("font-family=\"'Inter'", "font-family=\"PInter, 'Inter'").replace("font-family=\"ui-monospace", "font-family=\"PMono, ui-monospace")
    return re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + f"<style>{css}</style>", svg, count=1)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p).read()
        if "PInter" not in s: open(p, "w").write(embed(s))
