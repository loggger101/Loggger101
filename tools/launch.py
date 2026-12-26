"""Generate the launch chart (docs/launch.svg, docs/launch-compact.svg): what a kilogram to
low Earth orbit costs on each operational rocket that any buyer can book, from spacecost's
launch table, cheapest first.

One row for each rocket. The bar is the low and high ends of the range spacecost states for
its price, and the mark is the headline: the geometric centre of that range, as spacecost
derives it. A mark is filled where the price is published, contracted or reported, and open
where it is an estimate or a launch-provider's target. Rockets that bring some of
themselves back (a first stage, side boosters) are gold diamonds, the rest blue circles, so
the two read apart without colour. Beside each row, on desktop, its price, the payload it
carries to LEO and where it is built.

The numbers are refresh_counts.py's, read from spacecost's reference/launch_vehicles.csv
and kept in tools/counts.json ("launch"), so this draws the same thing until they change.
When the chart loads, each bar grows from its low end and its mark fades in, a row at a
time; with reduced motion it is drawn finished.

`launch.svg` is for desktop widths. `launch-compact.svg` shows the cheapest COMPACT rows
with larger text and counts the rest, for phones; the README swaps it in with <picture>.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

import panel
from breakeven import listed

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BLUE, TEXT, DIM, LABEL, SURFACE = "#5ba3dc", "#dbe3f5", "#7d8fb3", "#b9c6e4", "#0f1e3d"
SMALL = panel.SMALL
# reusable: its colour and mark (gold against the value chart's blue, checked on the navy).
KINDS = {True: ("#e0b04a", "diamond"), False: ("#5ba3dc", "circle")}
# price_basis values that are a price someone has paid or been quoted; the rest
# (estimate, target) are drawn open.
FIRM = ("published", "contract", "reported")
# How the chart names a few rockets.
NAMES = {"Falcon Heavy (reusable side cores)": "Falcon Heavy (reusable)", "LVM3 (GSLV Mk III)": "LVM3"}
# How the chart names a few countries, where the column is narrow.
COUNTRIES = {"USA / New Zealand": "USA, NZ"}
# Why the rest of the operational rockets can't be booked, as a sentence says it.
WHY = {"restricted": ("is export-restricted", "are export-restricted"),
       "government_only": ("flies only for its government", "fly only for their governments"),
       "sold_out": ("is sold out", "are sold out")}

LAUNCH = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))["launch"]
ROWS, VERSION, CLOSED, CHEAPEST_CLOSED = LAUNCH["rows"], LAUNCH["version"], LAUNCH["closed"], LAUNCH["cheapest_closed"]
# The log axis, in dollars a kilogram: from LO to the first tick at or past the dearest
# rocket's high end, so the phone version, with the cheaper rows only, reads finer.
LO = 1000
TICKS = (1000, 2000, 5000, 10000, 20000, 40000, 100000)
COMPACT = 12
# The README's lead-in to the sentence finding() writes.
INTRO = ("spacecost's price of a kilogram to low Earth orbit on each operational rocket that any buyer can book, "
         "the center of its stated range, with the range as a bar. A filled mark is a published or reported price, "
         "an open one an estimate or a target; a gold diamond brings part of the rocket back.")


def name(rocket):
    return NAMES.get(rocket, rocket)


def usd(x):
    return f"${x:,.0f}"


def mass(kg):
    """45000 -> 45 t, 300 -> 300 kg: a payload as a launch sheet says it."""
    return f"{kg:,} kg" if kg < 1000 else f"{kg / 1000:.3g} t"


def tick(v):
    return f"${v / 1000:g}k"


def times(x):
    """14.1 -> "14 times", 2.36 -> "2.4 times": as many figures as a sentence needs."""
    return f"{x:.2g} times" if x < 10 else f"{x:.0f} times"


def finding(rows, closed, cheapest_closed):
    """The README's sentences about the chart, from the numbers: the cheapest and the
    dearest you can book, how many more fly for someone else, and whether the cheapest of
    those undercuts every bookable rocket."""
    low, high = rows[0], rows[-1]
    said = (f"{name(low['name'])} is the cheapest at {usd(low['usd_per_kg'])}, on a {mass(low['payload_kg'])} payload; "
            f"{name(high['name'])}, the dearest, costs {times(high['usd_per_kg'] / low['usd_per_kg'])} as much "
            f"for its {mass(high['payload_kg'])}.")
    n = sum(closed.values())
    if n:
        why = [f"{k} {WHY[a][k != 1]}" for a, k in sorted(closed.items(), key=lambda kv: -kv[1]) if k]
        said += f" {n} more operational rockets can't be booked: {listed(why)}."
        if cheapest_closed:
            c = cheapest_closed
            said += (f" The cheapest of those, {name(c['name'])} at {usd(c['usd_per_kg'])}, "
                     + ("undercuts every rocket you can book." if c["usd_per_kg"] < low["usd_per_kg"]
                        else f"still costs more than {name(low['name'])}."))
    return said


ALT = (f"What a kilogram to low Earth orbit costs on each operational rocket any buyer can book, from spacecost "
       f"{VERSION}'s launch table, cheapest first, the center of each stated range: " + "; ".join(
           f"{name(r['name'])} {usd(r['usd_per_kg'])} ({usd(r['low'])} to {usd(r['high'])}"
           + (", estimate" if r["basis"] not in FIRM else "") + (", reusable" if r["reusable"] else "") + ")"
           for r in ROWS) + ".")


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, rules=(*panel.GROW, *panel.FADE), animated=("grow", "fade"))


def mark(reusable, x, y, r, open_):
    """One rocket's mark at (x, y), r a circle's radius: filled with a ring of the panel's
    navy, or open."""
    colour, shape = KINDS[reusable]
    paint = (f'fill="{SURFACE}" stroke="{colour}" stroke-width="2.4"' if open_
             else f'fill="{colour}" stroke="{SURFACE}" stroke-width="2"')
    if shape == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" {paint}/>'
    side = r * 1.9
    return (f'<rect x="{x - side / 2:.1f}" y="{y - side / 2:.1f}" width="{side:.1f}" height="{side:.1f}" {paint} '
            f'transform="rotate(45 {x:.1f} {y:.1f})"/>')


def render(w, seed, pad, big, size, row_gap, name_w, track_w, rows, full):
    ticks = [t for t in TICKS if t < max(r["high"] for r in rows)]
    ticks.append(TICKS[len(ticks)])
    hi = ticks[-1]
    head = pad + big * 0.8
    top = head + size * 1.6 + size * 0.9 + row_gap * 1.3
    bottom = top + (len(rows) - 1) * row_gap + row_gap * 0.6
    rest = len(ROWS) - len(rows)
    h = round(bottom + 6 + size * 1.1 + size * (2.9 if full else 4.5) + (size * 1.6 if rest else 0) + pad * 0.6)
    start = pad + name_w
    end = start + track_w
    place = lambda v: start + track_w * math.log10(min(max(v, LO), hi) / LO) / math.log10(hi / LO)
    r = size * 0.4
    low = ROWS[0]
    parts = [background(w, h, seed), f'<g font-family="{FONT}">',
             f'<text x="{pad}" y="{head:.1f}" font-size="{big}" font-weight="700" fill="{BLUE}">{usd(low["usd_per_kg"])}</text>',
             f'<text x="{pad}" y="{head + size * 1.5:.1f}" font-size="{size}" fill="{TEXT}">'
             + html.escape(f"a kilogram to LEO on {name(low['name'])}"
                           + (", the cheapest launch any buyer can book" if full else ", the cheapest to book"))
             + '</text>',
             f'<text x="{pad}" y="{head + size * 2.6:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">'
             + html.escape(f"From spacecost {VERSION}'s launch table: its {len(ROWS)} operational rockets open to any buyer, "
                           "cheapest first." if full else f"spacecost {VERSION}, the cheapest {len(rows)} of {len(ROWS)}",
                           quote=False) + '</text>']
    if full:
        for x, words in ((end + size * 1.2, "per kg"), (end + size * 6.2, "to LEO")):
            parts.append(f'<text x="{x:.1f}" y="{top - row_gap * 0.75:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">{words}</text>')
    # The axis: faint lines up from each tick, so a price can be read across.
    for v in ticks:
        x = place(v)
        parts.append(f'<line x1="{x:.1f}" y1="{top - row_gap * 0.5:.1f}" x2="{x:.1f}" y2="{bottom:.1f}" '
                     f'stroke="#1f3058" stroke-width="1"/>')
        parts.append(f'<line x1="{x:.1f}" y1="{bottom:.1f}" x2="{x:.1f}" y2="{bottom + 6:.1f}" stroke="{DIM}" stroke-width="1.2"/>')
        parts.append(f'<text x="{x:.1f}" y="{bottom + 6 + size * 1.1:.1f}" text-anchor="middle" '
                     f'font-size="{size * SMALL:.1f}" fill="{DIM}">{tick(v)}</text>')
    for k, row in enumerate(rows):
        y = top + k * row_gap
        colour = KINDS[row["reusable"]][0]
        delay = f"animation-delay:{0.15 + 0.06 * k:.2f}s"
        parts.append(f'<text x="{pad}" y="{y + size * 0.35:.1f}" font-size="{size}" fill="{LABEL}">{html.escape(name(row["name"]))}</text>')
        x0, x1 = place(row["low"]), place(row["high"])
        parts.append(f'<rect class="grow" style="{delay}" x="{x0:.1f}" y="{y - 2.5:.1f}" width="{max(x1 - x0, 1):.1f}" '
                     f'height="5" rx="2.5" fill="{colour}" opacity="0.4"/>')
        parts.append(f'<g class="fade" style="{delay}">'
                     f'{mark(row["reusable"], place(row["usd_per_kg"]), y, r, row["basis"] not in FIRM)}</g>')
        if full:
            parts.append(f'<text x="{end + size * 1.2:.1f}" y="{y + size * 0.35:.1f}" font-size="{size * 0.9:.1f}" '
                         f'fill="{TEXT}">{usd(row["usd_per_kg"])}</text>')
            parts.append(f'<text x="{end + size * 6.2:.1f}" y="{y + size * 0.35:.1f}" font-size="{size * 0.9:.1f}" '
                         f'fill="{LABEL}">{mass(row["payload_kg"])}</text>')
            parts.append(f'<text x="{end + size * 10.4:.1f}" y="{y + size * 0.35:.1f}" font-size="{size * SMALL:.1f}" '
                         f'fill="{DIM}">{html.escape(COUNTRIES.get(row["country"], row["country"]))}</text>')
    ly = bottom + 6 + size * 2.9
    if rest:
        dear = ROWS[-1]
        parts.append(f'<text x="{pad}" y="{ly - size * 0.4:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">'
                     + html.escape(f"and {rest} more, up to {name(dear['name'])} at {usd(dear['usd_per_kg'])}") + '</text>')
        ly += size * 1.6
    # What the marks are: reusable against expendable, then firm against estimated (on a
    # line of its own on phones, where one line can't hold both).
    x = pad + size * 0.4
    for reusable, words in ((True, "part reusable"), (False, "expendable")):
        parts.append(mark(reusable, x, ly - size * 0.3, r, False))
        parts.append(f'<text x="{x + size * 0.8:.1f}" y="{ly:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">{words}</text>')
        x += size * 2.2 + panel.width(words, size * SMALL)
    if full:
        x += size * 0.6
    else:
        x, ly = pad + size * 0.4, ly + size * 1.6
    for words, open_ in (("price published or reported", False), ("estimate or target", True)):
        paint = (f'fill="{SURFACE}" stroke="{DIM}" stroke-width="2.4"' if open_ else f'fill="{DIM}"')
        parts.append(f'<circle cx="{x:.1f}" cy="{ly - size * 0.3:.1f}" r="{r:.1f}" {paint}/>')
        parts.append(f'<text x="{x + size * 0.8:.1f}" y="{ly:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">{words}</text>')
        x += size * 2.2 + panel.width(words, size * SMALL)
    if full:
        parts.append(f'<rect x="{x:.1f}" y="{ly - size * 0.3 - 2.5:.1f}" width="{size * 1.6:.1f}" height="5" rx="2.5" '
                     f'fill="{DIM}" opacity="0.5"/>')
        parts.append(f'<text x="{x + size * 2.1:.1f}" y="{ly:.1f}" font-size="{size * SMALL:.1f}" fill="{DIM}">stated range</text>')
    parts.append("</g>\n</svg>\n")
    # The rows have no line across them, so the whole plot is kept clear of stars.
    return panel.keep_clear("\n".join(parts), also=[(start, top, end, bottom)])


def update_readme(readme):
    """The README with this chart's alt text written in, so a screen reader hears the prices
    it shows, and the paragraph above it from INTRO and finding(), so the prose follows a
    new spacecost table. refresh_counts.py calls it after refreshing the counts; check.py
    checks it."""
    readme = panel.write_alt(readme, "launch.svg", ALT)
    line = f"**What it costs to get there.** {INTRO} {finding(ROWS, CLOSED, CHEAPEST_CLOSED)}"
    readme, n = re.subn(r"^\*\*What it costs to get there\.\*\* .*$", lambda m: line, readme, flags=re.M)
    if n != 1:
        sys.exit(f"README's paragraph above the launch chart matched {n} times, expected 1")
    return readme


def files():
    return {
        "launch.svg": render(1200, 43, 40, 52, 19, 30, 270, 540, ROWS, True),
        "launch-compact.svg": render(680, 44, 36, 60, 24, 40, 290, 304, ROWS[:COMPACT], False),
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for file, svg in files().items():
        (out / file).write_text(svg, encoding="utf-8", newline="\n")
        print(file)


if __name__ == "__main__":
    main()
