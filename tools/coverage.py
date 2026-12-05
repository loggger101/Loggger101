"""Generate the coverage chart (docs/coverage.svg, docs/coverage-compact.svg): what
AsteroidCatalog knows about its asteroids from a survey, property by property, and what it
estimates for the rest.

Each row is a property, the best known first. Its bar is filled gold up to the bodies a
survey supplied it for, and runs on hollow to the bodies the catalog estimates it for (a
diameter from brightness and an assumed albedo, a taxonomy class from albedo or orbit, a
mass and a density from those), as on the surveys chart, so the two read apart without
colour. The axis is logarithmic, since the counts run from every body down to a few hundred
measured masses, and a dashed line marks the whole catalog.

The numbers are catalog_profile.py's, counted from a release's parquet by hand and kept in
tools/catalog_profile.json, so this draws the same thing until the next release is counted;
`check.py --fresh` says when one is out. When the chart loads the bars grow from the left,
a row at a time; with reduced motion they are drawn finished.

`coverage.svg` is for desktop widths. `coverage-compact.svg` drops the shares and the
descriptions and uses larger text, for phones; the README swaps it in with <picture>.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

import panel

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
TEXT, DIM, GOLD, LABEL = "#dbe3f5", "#7d8fb3", "#e8c27a", "#b9c6e4"
SMALL = panel.SMALL

PROFILE = json.loads((Path(__file__).parent / "catalog_profile.json").read_text(encoding="utf-8"))
RELEASE, ROWS = PROFILE["release"], PROFILE["rows"]
# Each property's name on the chart, and on phones.
NAMES = {
    "orbit": ("Orbit", "Orbit"),
    "brightness": ("Brightness (H)", "Brightness"),
    "proper": ("Proper elements", "Proper orbit"),
    "taxonomy": ("Taxonomy class", "Taxonomy"),
    "diameter": ("Diameter", "Diameter"),
    "albedo": ("Albedo", "Albedo"),
    "family": ("Collisional family", "Family"),
    "rotation": ("Rotation period", "Rotation"),
    "pole": ("Spin pole & shape", "Pole & shape"),
    "mass": ("Mass", "Mass"),
    "density": ("Density", "Density"),
}
PROPS = sorted(({"key": k, **p} for k, p in PROFILE["properties"].items()), key=lambda p: (-p["measured"], p["key"]))
MASS = PROFILE["properties"]["mass"]
LO, HI = 100, ROWS * 1.15                           # the axis, in bodies: the whole catalog near its end
TICKS = {100: "100", 1_000: "1k", 10_000: "10k", 100_000: "100k", 1_000_000: "1M"}


def name(key, full=True):
    return NAMES.get(key, (key.replace("_", " ").capitalize(),) * 2)[0 if full else 1]


def pct(n, of=ROWS):
    """A share as the profile writes it: 100%, >99.9% for all but a few, 9.5%, 0.033%."""
    v = 100 * n / of
    return "100%" if n == of else ">99.9%" if v >= 99.95 else f"{v:.1f}%" if v >= 0.95 else f"{v:.2g}%"


def short(n):
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else f"{n}"


def how_many(n, of):
    return "every one" if n == of else f"{n:,}"


def sentence(profile):
    """The README's sentence on the chart, after its bold lead, from the numbers."""
    rows, p = profile["rows"], profile["properties"]
    return (f"How many of the {rows:,} asteroids in AsteroidCatalog's {profile['release']} have each property from a "
            f"survey (filled), and how many more the catalog estimates it for (hollow), on a log scale. "
            f"{how_many(p['orbit']['measured'], rows)[:1].upper() + how_many(p['orbit']['measured'], rows)[1:]} has an "
            f"orbit; {p['diameter']['measured']:,} ({pct(p['diameter']['measured'], rows)}) a measured diameter, "
            f"{p['rotation']['measured']:,} a rotation period and {p['mass']['measured']:,} a measured mass, so nearly "
            f"every mass in it is an estimate from size and taxonomy.")


ALT = (f"What AsteroidCatalog's {RELEASE} release knows about its {ROWS:,} asteroids from a survey, and what it estimates: "
       + "; ".join(f"{name(p['key'])} {p['measured']:,} from a survey ({pct(p['measured'])})"
                   + (f", {p['estimated']:,} more estimated" if p["estimated"] else "") for p in PROPS) + ".")


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, rules=panel.GROW, animated=("grow",))


def render(w, seed, pad, big, size, row_gap, name_w, count_w, full):
    small = size * SMALL
    head = pad + big * 0.8
    top = head + size * 2.6 + row_gap * 1.6
    bottom = top + (len(PROPS) - 1) * row_gap + row_gap * 0.6
    h = round(bottom + size * 4.6 + pad * 0.6)
    x0 = pad + name_w
    track = w - pad - count_w - x0
    at = lambda n: x0 + track * (math.log10(max(n, LO)) - math.log10(LO)) / (math.log10(HI) - math.log10(LO))
    bar = size * 0.62
    parts = [background(w, h, seed), f'<g font-family="{FONT}">',
             f'<text x="{pad}" y="{head:.1f}" font-size="{big}" font-weight="700" fill="{GOLD}">{MASS["measured"]:,}</text>',
             f'<text x="{pad}" y="{head + size * 1.5:.1f}" font-size="{size}" fill="{TEXT}">'
             + html.escape(f"of the catalog's {ROWS:,} asteroids have a measured mass; it estimates the rest"
                           if full else f"of {short(ROWS)} asteroids have a measured mass", quote=False) + '</text>',
             f'<text x="{pad}" y="{head + size * 2.6:.1f}" font-size="{small:.1f}" fill="{DIM}">'
             + html.escape(f"AsteroidCatalog {RELEASE}: each property from a survey (filled) or estimated (hollow), "
                           "bodies on a log scale." if full else f"{RELEASE}, log scale:", quote=False) + '</text>']
    upper = top - row_gap * 0.6
    # The scale, with faint guides up through the rows, and the whole catalog dashed.
    for v, label in TICKS.items():
        x = at(v)
        parts.append(f'<line x1="{x:.1f}" y1="{upper:.1f}" x2="{x:.1f}" y2="{bottom:.1f}" stroke="#2a3b63" '
                     f'stroke-width="1" stroke-dasharray="2 5"/>')
        parts.append(f'<text x="{x:.1f}" y="{bottom + size * 1.3:.1f}" text-anchor="middle" font-size="{small:.1f}" '
                     f'fill="{DIM}">{label}</text>')
    parts.append(f'<line x1="{at(ROWS):.1f}" y1="{upper - size * 0.4:.1f}" x2="{at(ROWS):.1f}" y2="{bottom:.1f}" '
                 f'stroke="{TEXT}" stroke-opacity="0.5" stroke-width="1.2" stroke-dasharray="4 4"/>')
    parts.append(f'<text x="{at(ROWS):.1f}" y="{upper - size * 0.75:.1f}" text-anchor="middle" font-size="{small:.1f}" '
                 f'fill="{DIM}">{"the whole catalog" if full else "all"}</text>')
    for k, p in enumerate(PROPS):
        y = top + k * row_gap
        parts.append(f'<text x="{pad}" y="{y + size * 0.35:.1f}" font-size="{size}" fill="{LABEL}">'
                     f'{html.escape(name(p["key"], full))}</text>')
        parts.append(f'<g class="grow" style="animation-delay:{0.15 + 0.06 * k:.2f}s">')
        xm = at(p["measured"])
        parts.append(f'<rect x="{x0:.1f}" y="{y - bar / 2:.1f}" width="{xm - x0:.1f}" height="{bar:.1f}" rx="2" fill="{GOLD}"/>')
        if p["estimated"]:
            xe = at(p["measured"] + p["estimated"])
            if xe - xm > 4:
                parts.append(f'<rect x="{xm + 2.75:.1f}" y="{y - bar / 2 + 0.75:.1f}" width="{xe - xm - 3.5:.1f}" '
                             f'height="{bar - 1.5:.1f}" rx="2" fill="{DIM}" fill-opacity="0.12" stroke="{DIM}" stroke-width="1.5"/>')
        parts.append("</g>")
        ty = y + size * 0.35
        if full:
            parts.append(f'<text x="{w - pad - count_w * 0.38:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" '
                         f'fill="{TEXT}">{p["measured"]:,}</text>')
            parts.append(f'<text x="{w - pad:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" fill="{DIM}">'
                         f'{pct(p["measured"])}</text>')
        else:
            parts.append(f'<text x="{w - pad:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" fill="{TEXT}">'
                         f'{short(p["measured"])}</text>')
    # What the two parts of a bar are.
    ly = bottom + size * 3.5
    s = size * 0.8
    parts.append(f'<rect x="{pad}" y="{ly - s * 0.85:.1f}" width="{s:.1f}" height="{s:.1f}" rx="2" fill="{GOLD}"/>')
    parts.append(f'<text x="{pad + s + size * 0.45:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("from a survey" if full else "survey") + '</text>')
    lx = pad + size * (9 if full else 5.6)
    parts.append(f'<rect x="{lx + 0.75:.1f}" y="{ly - s * 0.85 + 0.75:.1f}" width="{s - 1.5:.1f}" height="{s - 1.5:.1f}" '
                 f'rx="2" fill="{DIM}" fill-opacity="0.12" stroke="{DIM}" stroke-width="1.5"/>')
    parts.append(f'<text x="{lx + s + size * 0.45:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("estimated by the catalog: a size from brightness, a class from albedo or orbit, a mass from both"
                    if full else "estimated") + '</text>')
    parts.append("</g>\n</svg>\n")
    return panel.keep_clear("\n".join(parts), pad=24)


def update_readme(readme):
    """The README with this chart's alt text written in, and the sentence above it, so the
    prose follows a newly counted release. check.py checks it."""
    readme = panel.write_alt(readme, "coverage.svg", ALT)
    readme, n = re.subn(r"(?m)^(\*\*What the catalog knows\.\*\* ).*$", lambda m: m[1] + sentence(PROFILE), readme)
    if n != 1:
        sys.exit(f"README's sentence above the coverage chart matched {n} times, expected 1")
    return readme


def files():
    return {
        "coverage.svg": render(1200, 71, 40, 52, 19, 40, 220, 190, True),
        "coverage-compact.svg": render(680, 72, 36, 60, 24, 46, 170, 90, False),
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for file, svg in files().items():
        (out / file).write_text(svg, encoding="utf-8", newline="\n")
        print(file)


if __name__ == "__main__":
    main()
