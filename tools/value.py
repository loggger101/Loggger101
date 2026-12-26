"""Generate the value chart (docs/value.svg, docs/value-compact.svg): what a kilogram is
worth at each place spacevalue prices it, from its price tables: the same eight places as
the break-even chart's rows.

One row for each destination, Earth's surface first, and on each a mark for each of three
things an asteroid holds: water (a circle), iron (a square) and platinum (a diamond), on a
log scale of dollars a kilogram, with a slot of its own at $0. A filled mark is sold or used
where it is, priced off Earth by the launch it saves; an open one is worth only what it
fetches flown home, less the trip. Beside each row, the one of the three worth most there.

The numbers are refresh_counts.py's, read from spacevalue's newest price release and kept in
tools/counts.json ("value"), so this draws the same thing until they change. When the chart
loads, each mark slides out from its Earth price to its price at that place, so the eye
follows what the place does to it; with reduced motion it is drawn finished.

Colour and shape both say which material a mark is, so the three read apart without colour
(the palette passes the dataviz validator's colour-blindness checks on the panel's navy).
Where two prices are too close for their marks to sit side by side, stagger() moves them
above and below the row's line, so neither hides the other.
`value.svg` is for desktop widths. `value-compact.svg` drops the right-hand column and uses
larger text, for phones; the README swaps it in with <picture>.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

import panel
from breakeven import listed, name

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BLUE, TEXT, DIM, SURFACE = "#5ba3dc", "#dbe3f5", "#7d8fb3", "#0f1e3d"
SMALL = panel.SMALL
# material: its colour and mark.
MARKS = {"water": ("#4892dc", "circle"), "iron": ("#d4743c", "square"), "platinum": ("#d45fb0", "diamond")}

VALUE = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))["value"]
ROWS, RELEASE = VALUE["rows"], VALUE["release"]
EARTH = ROWS[0]["prices"]
# Where each is, as a sentence says it.
AT = {"earth_surface": "on Earth", "leo": "in LEO", "gto": "in GTO", "geo": "in GEO", "cislunar": "in cislunar space",
      "lunar_surface": "on the Moon's surface", "mars_orbit": "in Mars orbit", "mars_surface": "on the surface of Mars"}
LO, HI = 0.0004, 300000     # the log axis, in dollars a kilogram; $0 has a slot left of it
TICKS = (0.001, 0.01, 0.1, 1, 10, 100, 1000, 10000, 100000)
BEST = max(ROWS, key=lambda r: r["prices"]["water"])


def at(dest):
    return AT.get(dest, f"at {name(dest)}")


def usd(x):
    """$0, $0.001, $0.32, $15.4, $2,352: about three figures, as a price is read."""
    if x == 0:
        return "$0"
    if x < 1:
        return f"${x:.2g}"
    if x < 100:
        return f"${x:.3g}"
    return f"${x:,.0f}"


def tick(v):
    return f"${v:g}" if v < 1000 else f"${v / 1000:g}k"


def leader(row):
    """The material worth most at this row's place."""
    return max(MARKS, key=lambda m: row["prices"][m])


def finding(rows):
    """The README's sentence about the chart, from the numbers: where water outsells
    platinum, and where platinum is worth nothing at all."""
    over = [at(r["dest"]) for r in rows if r["prices"]["water"] > r["prices"]["platinum"]]
    zero = [at(r["dest"]) for r in rows if r["prices"]["platinum"] == 0]
    said = (f"Water is worth more than platinum {listed(over)}" if over
            else "Platinum is worth more than water everywhere")
    if zero:
        # Where the two lists name the same places, name them once.
        said += ", where" if zero == over else f"; {listed(zero)},"
        said += " platinum is worth nothing, since the trip home costs more than it sells for"
    return said + "."


ALT = (f"What a kilogram of asteroid material is worth at each place spacevalue prices it, from its "
       f"{RELEASE} tables: " + "; ".join(
           f"{name(r['dest'])} " + ", ".join(f"{m} {usd(r['prices'][m])}" + (" flown home" if r["routes"][m] == "shipped" else "")
                                             for m in MARKS) for r in ROWS) + ".")


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, rules=(
        ".slide { animation: slide 1.6s cubic-bezier(0.2, 0.7, 0.2, 1) both; }",
        "@keyframes slide { from { transform: translateX(var(--from)); } }",
    ), animated=("slide",))


def mark(material, x, y, r, open_):
    """One material's mark at (x, y), r its circle's radius: filled with a ring of the
    panel's navy, so two that overlap stay apart, or open."""
    colour, shape = MARKS[material]
    paint = (f'fill="{SURFACE}" stroke="{colour}" stroke-width="2.4"' if open_
             else f'fill="{colour}" stroke="{SURFACE}" stroke-width="2"')
    if shape == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" {paint}/>'
    side = r * (1.7 if shape == "square" else 1.62)
    turn = f' transform="rotate(45 {x:.1f} {y:.1f})"' if shape == "diamond" else ""
    return f'<rect x="{x - side / 2:.1f}" y="{y - side / 2:.1f}" width="{side:.1f}" height="{side:.1f}" {paint}{turn}/>'


def stagger(xs, r):
    """How far off its row's line each mark goes, given their places along it ({key: x}) and
    a mark's radius r. Marks nearer than two radii step apart, just far enough to stand
    clear of each other: one up and the next down, or, when three are too close for the
    third to go back up, one above the line, one on it and one below."""
    off = dict.fromkeys(xs, 0.0)
    order = sorted(xs, key=lambda k: xs[k])
    groups = [[order[0]]]
    for a, b in zip(order, order[1:]):
        if xs[b] - xs[a] < 2 * r:
            groups[-1].append(b)
        else:
            groups.append([b])
    for g in groups:
        if len(g) == 1:
            continue
        near = min(xs[b] - xs[a] for a, b in zip(g, g[1:]))
        half = math.sqrt((2 * r) ** 2 - near ** 2) / 2
        zigzag = all(xs[c] - xs[a] >= 1.7 * r for a, c in zip(g, g[2:]))
        for i, key in enumerate(g):
            off[key] = half * (-1) ** (i + 1) if zigzag else (i - (len(g) - 1) / 2) * 1.2 * r
    return off


def render(w, seed, pad, big, size, row_gap, name_w, track_w, labels, full):
    head = pad + big * 0.8
    top = head + size * 1.6 + size * 0.9 + row_gap * 1.3
    bottom = top + (len(ROWS) - 1) * row_gap + row_gap * 0.6
    h = round(bottom + 6 + size * 1.1 + size * (2.9 if full else 4.5) + pad * 0.6)
    x0 = pad + name_w
    zero, start = x0 + size * 0.7, x0 + size * 2.6     # the $0 slot, then the log axis
    end = start + track_w
    place = lambda v: zero if v <= 0 else start + track_w * math.log10(min(max(v, LO), HI) / LO) / math.log10(HI / LO)
    r = size * 0.4
    parts = [background(w, h, seed), f'<g font-family="{FONT}">',
             f'<text x="{pad}" y="{head:.1f}" font-size="{big}" font-weight="700" fill="{BLUE}">'
             f'{usd(BEST["prices"]["water"])}</text>',
             f'<text x="{pad}" y="{head + size * 1.5:.1f}" font-size="{size}" fill="{TEXT}">'
             + html.escape(f"a kilogram of water {at(BEST['dest'])}" + (f", against {usd(EARTH['water'])} on Earth" if full else ""))
             + '</text>',
             f'<text x="{pad}" y="{head + size * 2.6:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">'
             + html.escape(f"From spacevalue's {RELEASE} tables, one row for each place it prices."
                           if full else f"spacevalue {RELEASE}", quote=False) + '</text>']
    if full:
        parts.append(f'<text x="{end + size * 1.4:.1f}" y="{top - row_gap * 0.75:.1f}" font-size="{size * SMALL:.1f}" '
                     f'fill="{DIM}">worth most</text>')
    # The axis: a slot for $0, a break, then the decades.
    for v in (0, *TICKS):
        x = place(v)
        parts.append(f'<line x1="{x:.1f}" y1="{bottom:.1f}" x2="{x:.1f}" y2="{bottom + 6:.1f}" stroke="{DIM}" stroke-width="1.2"/>')
        if v == 0 or v in labels:
            parts.append(f'<text x="{x:.1f}" y="{bottom + 6 + size * 1.1:.1f}" text-anchor="middle" '
                         f'font-size="{size * SMALL:.1f}" fill="{DIM}">{tick(v) if v else "$0"}</text>')
    gap = (zero + start) / 2
    for dx in (-3, 3):
        parts.append(f'<line x1="{gap + dx - 3:.1f}" y1="{bottom + 7:.1f}" x2="{gap + dx + 3:.1f}" y2="{bottom - 1:.1f}" '
                     f'stroke="{DIM}" stroke-width="1.2"/>')
    for k, row in enumerate(ROWS):
        y = top + k * row_gap
        parts.append(f'<text x="{pad}" y="{y + size * 0.35:.1f}" font-size="{size}" fill="#b9c6e4">{html.escape(name(row["dest"]))}</text>')
        parts.append(f'<line x1="{start:.1f}" y1="{y:.1f}" x2="{end:.1f}" y2="{y:.1f}" stroke="#2a3b63" stroke-width="1"/>')
        off = stagger({m: place(row["prices"][m]) for m in MARKS}, r)
        for material in ("iron", "water", "platinum"):
            x, home = place(row["prices"][material]), place(EARTH[material])
            drawn = mark(material, x, y + off[material], r, row["routes"][material] == "shipped")
            if k and abs(home - x) > 0.5:
                drawn = (f'<g class="slide" style="--from:{home - x:.1f}px;animation-delay:{0.2 + 0.1 * k:.2f}s">'
                         f'{drawn}</g>')
            parts.append(drawn)
        if full:
            best = leader(row)
            parts.append(f'<text x="{end + size * 1.4:.1f}" y="{y + size * 0.35:.1f}" font-size="{size * 0.9:.1f}" '
                         f'fill="{TEXT}">{best} {usd(row["prices"][best])}</text>')
    # What the marks are: the three materials, then filled against open (on a line of its
    # own on phones, where one line can't hold both).
    ly = bottom + 6 + size * 2.9
    x = pad + size * 0.4
    for material in MARKS:
        parts.append(mark(material, x, ly - size * 0.3, r, False))
        parts.append(f'<text x="{x + size * 0.8:.1f}" y="{ly:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">{material}</text>')
        x += size * 2.2 + panel.width(material, size * SMALL)
    if full:
        x += size * 0.6
    else:
        x, ly = pad + size * 0.4, ly + size * 1.6
    for words, open_ in (("sold where it is", False), ("flown home, less the trip", True)):
        paint = (f'fill="{SURFACE}" stroke="{DIM}" stroke-width="2.4"' if open_ else f'fill="{DIM}"')
        parts.append(f'<circle cx="{x:.1f}" cy="{ly - size * 0.3:.1f}" r="{r:.1f}" {paint}/>')
        parts.append(f'<text x="{x + size * 0.8:.1f}" y="{ly:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">{words}</text>')
        x += size * 2.2 + panel.width(words, size * SMALL)
    parts.append("</g>\n</svg>\n")
    return panel.keep_clear("\n".join(parts))


def update_readme(readme):
    """The README with this chart's alt text written in, so a screen reader hears the prices
    it shows, and the sentence above it from finding(), so the prose follows a new price
    release. refresh_counts.py calls it after refreshing the counts; check.py checks it."""
    readme = panel.write_alt(readme, "value.svg", ALT)
    readme, n = re.subn(r"(?:Water is worth more than platinum|Platinum is worth more than water)[^.]*\.",
                        lambda m: finding(ROWS), readme)
    if n != 1:
        sys.exit(f"README's sentence above the value chart matched {n} times, expected 1")
    return readme


def files():
    return {
        "value.svg": render(1200, 41, 40, 52, 19, 40, 170, 650, TICKS, True),
        "value-compact.svg": render(680, 42, 36, 60, 24, 46, 170, 360, (0.001, 1, 1000, 100000), False),
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for file, svg in files().items():
        (out / file).write_text(svg, encoding="utf-8", newline="\n")
        print(file)


if __name__ == "__main__":
    main()
