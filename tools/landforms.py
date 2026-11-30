"""Generate the landform-scores chart (docs/landforms.svg, docs/landforms-compact.svg): how
the Mars project's two lead maps, the U-Net's and the support vector machine's, score on
each of its seven landform classes.

Each row is a landform, scored on the held-out polygons the project's README quotes: the
map's F1 for it, out of 100, which balances how much of the landform a map finds against
how much of what it calls that landform really is. The U-Net is a filled blue dot, the SVM
an open gold ring, so they read apart without colour, joined by a line across the gap. The
rows run from the U-Net's best to its worst, and the columns on the right give both scores
and, on desktop, how much of the held-out area each landform covers, since a landform that
covers almost none of it (lava tube) is scored on very few pixels.

The numbers are refresh_counts.py's, read from the Mars project's score files and kept in
tools/counts.json ("mars"), so this draws the same thing until they change. When the chart
loads, each U-Net dot slides out from the SVM's; with reduced motion it is drawn finished.

`landforms.svg` is for desktop widths. `landforms-compact.svg` drops the area column and
the long legend and uses larger text, for phones; the README swaps it in with <picture>.
"""
import html
import json
import re
import sys
from pathlib import Path

import panel

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BLUE, TEXT, DIM, GOLD, NAME = "#5ba3dc", "#dbe3f5", "#7d8fb3", "#e8c27a", "#b9c6e4"
SMALL = panel.SMALL

MARS = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))["mars"]
UNET, SVM = MARS["models"]["unet"], MARS["models"]["svm"]
# The U-Net's best landform first.
ROWS = sorted(MARS["classes"], key=lambda c: (-c["unet"], c["name"]))
WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def name(c):
    """The project's class name with a capital: "steep/windy hills" -> "Steep/windy hills"."""
    return c["name"][:1].upper() + c["name"][1:]


def score(f1):
    return f"{f1 * 100:.0f}"


def pct(share):
    """A share of the area as the README writes it: 30%, or 0.1% under one percent."""
    v = share * 100
    return f"{v:.0f}%" if v >= 1 else f"{v:.1f}%"


def word(n):
    return WORDS[n] if n < len(WORDS) else f"{n:,}"


def leads(rows):
    """On how many landforms the U-Net scores above the SVM: "all seven", "five of the seven"."""
    # Compared as printed, so the sentence can't say the U-Net leads where both show 85.
    n, total = sum(int(score(c["unet"])) > int(score(c["svm"])) for c in rows), len(rows)
    return f"all {word(total)}" if n == total else f"{word(n)} of the {word(total)}"


def finding(data):
    """The README's sentence on the chart, after its bold lead, from the numbers."""
    rows = data["classes"]
    gap = max(rows, key=lambda c: c["unet"] - c["svm"])
    weak = min(rows, key=lambda c: c["unet"])
    return (f"Each landform's F1 on the {data['polygons']:,} held-out polygons, out of 100: how much of it a map finds, "
            f"balanced against how much of what the map calls it really is. The U-Net (filled) beats the SVM (open) on "
            f"{leads(rows)}. The widest gap is {gap['name']}, {pct(gap['share'])} of the held-out area, at "
            f"{score(gap['unet'])} against {score(gap['svm'])}; the U-Net's weakest, {weak['name']} at "
            f"{score(weak['unet'])}, covers {pct(weak['share'])} of it.")


ALT = (f"How the Mars project's two landform maps score on {MARS['polygons']:,} held-out polygons: the U-Net "
       f"{UNET['accuracy'] * 100:.1f}% (kappa {UNET['kappa']:.2f}), the SVM {SVM['accuracy'] * 100:.1f}% "
       f"(kappa {SVM['kappa']:.2f}), against {MARS['one_class'] * 100:.1f}% for naming every polygon one class. "
       "F1 out of 100 by landform, U-Net against SVM: "
       + "; ".join(f"{name(c)} {score(c['unet'])} against {score(c['svm'])} ({pct(c['share'])} of the area)" for c in ROWS)
       + ".")


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, rules=(
        ".slide { animation: slide 1.4s cubic-bezier(0.2, 0.7, 0.2, 1) both; }",
        "@keyframes slide { from { transform: translateX(var(--from)); } }",
        *panel.FADE,
    ), animated=("slide", "fade"))


def render(w, seed, pad, big, size, row_gap, name_w, track_w, full):
    small = size * SMALL
    head = pad + big * 0.8
    top = head + size * 2.6 + row_gap * 1.5
    bottom = top + (len(ROWS) - 1) * row_gap + row_gap * 0.6
    h = round(bottom + size * 5.2 + pad * 0.6)
    x0 = pad + name_w
    at = lambda f1: x0 + track_w * min(max(f1, 0), 1)
    col = size * (3.6 if full else 2.6)
    cols = [x0 + track_w + col, x0 + track_w + col * 2]   # right edges: the U-Net's score, the SVM's
    if full:
        cols.append(cols[-1] + size * 5.2)               # and the share of the area
    ring, dot = size * 0.4, size * 0.36
    parts = [background(w, h, seed), f'<g font-family="{FONT}">',
             f'<text x="{pad}" y="{head:.1f}" font-size="{big}" font-weight="700" fill="{BLUE}">'
             f'{UNET["accuracy"] * 100:.1f}%</text>',
             f'<text x="{pad}" y="{head + size * 1.5:.1f}" font-size="{size}" fill="{TEXT}">'
             + html.escape(f"of {MARS['polygons']:,} held-out Mars polygons the U-Net maps right, against "
                           f"{SVM['accuracy'] * 100:.1f}% for the SVM" if full else
                           f"mapped right by the U-Net; SVM {SVM['accuracy'] * 100:.1f}%", quote=False) + '</text>',
             f'<text x="{pad}" y="{head + size * 2.6:.1f}" font-size="{small:.1f}" fill="{DIM}">'
             + html.escape(f"Naming every polygon one landform would score {MARS['one_class'] * 100:.1f}%. "
                           "Each row is one landform's F1, out of 100." if full else
                           f"One landform everywhere: {MARS['one_class'] * 100:.1f}%. F1 by landform:", quote=False)
             + '</text>']
    # Column heads over the scores.
    heads = ["U-Net", "SVM"] + (["of area"] if full else [])
    for x, label in zip(cols, heads):
        parts.append(f'<text x="{x:.1f}" y="{top - row_gap * 0.75:.1f}" text-anchor="end" font-size="{small:.1f}" '
                     f'fill="{DIM}">{label}</text>')
    # The scale under the rows, with faint guides up through them.
    upper = top - row_gap * 0.5
    for v in (0, 25, 50, 75, 100):
        x = at(v / 100)
        parts.append(f'<line x1="{x:.1f}" y1="{upper:.1f}" x2="{x:.1f}" y2="{bottom:.1f}" stroke="#2a3b63" '
                     f'stroke-width="1" stroke-dasharray="2 5"/>')
        parts.append(f'<line x1="{x:.1f}" y1="{bottom:.1f}" x2="{x:.1f}" y2="{bottom + 6:.1f}" stroke="{DIM}" stroke-width="1.2"/>')
        parts.append(f'<text x="{x:.1f}" y="{bottom + 6 + size * 1.1:.1f}" text-anchor="middle" font-size="{small:.1f}" '
                     f'fill="{DIM}">{v}</text>')
    parts.append(f'<text x="{at(1):.1f}" y="{bottom + 6 + size * 2.3:.1f}" text-anchor="end" font-size="{small:.1f}" '
                 f'fill="{DIM}">F1, out of 100</text>')
    for k, c in enumerate(ROWS):
        y = top + k * row_gap
        xu, xs = at(c["unet"]), at(c["svm"])
        delay = f"animation-delay:{0.2 + 0.1 * k:.2f}s"
        parts.append(f'<text x="{pad}" y="{y + size * 0.35:.1f}" font-size="{size}" fill="{NAME}">{html.escape(name(c))}</text>')
        parts.append(f'<line x1="{at(0):.1f}" y1="{y:.1f}" x2="{at(1):.1f}" y2="{y:.1f}" stroke="#2a3b63" stroke-width="1"/>')
        # The gap between the two maps, then the SVM's ring, then the U-Net's dot over it,
        # so a landform both score the same on still shows both.
        parts.append(f'<line class="fade" style="{delay}" x1="{min(xu, xs):.1f}" y1="{y:.1f}" x2="{max(xu, xs):.1f}" '
                     f'y2="{y:.1f}" stroke="{BLUE}" stroke-opacity="0.45" stroke-width="{size * 0.3:.1f}" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{xs:.1f}" cy="{y:.1f}" r="{ring:.1f}" fill="#0f1e3d" stroke="{GOLD}" stroke-width="2.2"/>')
        parts.append(f'<circle class="slide" style="--from:{xs - xu:.1f}px;{delay}" cx="{xu:.1f}" cy="{y:.1f}" '
                     f'r="{dot:.1f}" fill="{BLUE}" stroke="#0f1e3d" stroke-width="2"/>')
        values = [(score(c["unet"]), TEXT), (score(c["svm"]), DIM)] + ([(pct(c["share"]), DIM)] if full else [])
        for x, (v, fill) in zip(cols, values):
            parts.append(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" text-anchor="end" font-size="{size}" '
                         f'fill="{fill}">{v}</text>')
    # What the marks are.
    ly = bottom + 6 + size * 4.4
    parts.append(f'<circle cx="{pad + size * 0.4:.1f}" cy="{ly - size * 0.3:.1f}" r="{dot:.1f}" fill="{BLUE}"/>')
    parts.append(f'<text x="{pad + size * 1.2:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("U-Net, which sees each pixel's surroundings" if full else "U-Net") + '</text>')
    lx = pad + size * (22 if full else 6)
    parts.append(f'<circle cx="{lx + size * 0.4:.1f}" cy="{ly - size * 0.3:.1f}" r="{ring:.1f}" fill="none" '
                 f'stroke="{GOLD}" stroke-width="2.2"/>')
    parts.append(f'<text x="{lx + size * 1.2:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("support vector machine, held to one pixel's seven bands" if full else "SVM") + '</text>')
    parts.append("</g>\n</svg>\n")
    return panel.keep_clear("\n".join(parts))


def update_readme(readme):
    """The README with this chart's alt text written in, and the sentence above it saying
    what the scores show, so the prose can't keep an old result. refresh_counts.py calls it
    after refreshing the counts; check.py checks it."""
    readme = panel.write_alt(readme, "landforms.svg", ALT)
    readme, n = re.subn(r"(?m)^(\*\*How the maps score\.\*\* ).*$", lambda m: m[1] + finding(MARS), readme)
    if n != 1:
        sys.exit(f"README's sentence above the landform chart matched {n} times, expected 1")
    return readme


def files():
    return {
        "landforms.svg": render(1200, 51, 40, 52, 19, 50, 230, 600, True),
        "landforms-compact.svg": render(680, 52, 36, 60, 24, 48, 230, 260, False),
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for file, svg in files().items():
        (out / file).write_text(svg, encoding="utf-8", newline="\n")
        print(file)


if __name__ == "__main__":
    main()
