"""Generate the surveys chart (docs/surveys.svg, docs/surveys-compact.svg): what
AsteroidCatalog's latest release is built from, one bar for each source survey, and how
few of its asteroids have a measured diameter.

Each survey's bar runs across the whole catalog, filled for the bodies that survey supplies,
the most first: JPL's SBDB is the backbone every row is keyed to, so it fills the track.
Below them, one bar splits the catalog's diameters into the measured (gold) and those the
catalog estimates from brightness and an assumed albedo (hollow), so the two read apart
without colour. On desktop each survey is named with what it supplies; phones get the names
and shorter counts.

The numbers are refresh_counts.py's, read from the latest release's manifest.json and kept
in tools/counts.json ("catalog"), so this draws the same thing until a new release. When
the chart loads the bars grow from the left, a row at a time; with reduced motion they are
drawn finished.

`surveys.svg` is for desktop widths. `surveys-compact.svg` drops the descriptions and uses
larger text, for phones; the README swaps it in with <picture>.
"""
import html
import json
import re
import sys
from pathlib import Path

import panel

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BLUE, TEXT, DIM, GOLD, LABEL = "#5ba3dc", "#dbe3f5", "#7d8fb3", "#e8c27a", "#b9c6e4"
SMALL = panel.SMALL

CATALOG = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))["catalog"]
ROWS, RELEASE = CATALOG["rows"], CATALOG["release"]
SOURCES = sorted(CATALOG["sources"], key=lambda s: (-s["bodies"], s["name"]))
MEASURED = CATALOG["measured_diameters"]
# What each survey supplies, as the catalog's README says; a new one is drawn without.
SUPPLIES = {
    "JPL SBDB": "orbits, brightness, and which body is which",
    "SsODNet": "best-of-literature sizes, albedos, masses, spins and taxonomy",
    "MP3C": "sizes, albedos, collisional families and proper elements",
    "NEOWISE": "thermal-infrared sizes and albedos",
    "AKARI": "mid-infrared sizes and albedos from a second spacecraft",
    "Gaia DR4": "spin periods, poles and shapes, and placeholder spectral classes",
}


def pct(n, of=ROWS):
    """A share as the profile writes it: 100%, 84.5%, 9.5%, and >99.9% for all but a few."""
    v = 100 * n / of
    return "100%" if n == of else ">99.9%" if v >= 99.95 else f"{v:.1f}%"


def short(n):
    """1580325 -> 1.58M, 143015 -> 143k: the counts phones get."""
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else f"{n}"


def sentence(data):
    """The README's sentence on the chart, after its bold lead, from the numbers."""
    rows, srcs = data["rows"], sorted(data["sources"], key=lambda s: -s["bodies"])
    top, least = srcs[0], srcs[-1]
    knows = "every one of them" if top["bodies"] == rows else f"{top['bodies']:,} of them"
    return (f"The bodies each survey supplies to AsteroidCatalog's latest release, {data['release']}, out of its "
            f"{rows:,} asteroids. {top['name']} knows {knows}; {least['name']}, the fewest, {least['bodies']:,}. "
            f"Only {data['measured_diameters']:,} ({pct(data['measured_diameters'], rows)}) have a measured diameter; the "
            f"rest are estimated from brightness and an assumed albedo.")


ALT = (f"What AsteroidCatalog's {RELEASE} release is built from: {ROWS:,} asteroids. The bodies each source survey "
       "supplies: " + "; ".join(f"{s['name']} {s['bodies']:,} ({pct(s['bodies'])})" for s in SOURCES)
       + f". {MEASURED:,} ({pct(MEASURED)}) have a measured diameter, the rest estimated from brightness; validation "
       f"refused {CATALOG['rejected_rows']:,} rows.")


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, rules=panel.GROW, animated=("grow",))


def render(w, seed, pad, big, size, row_gap, count_w, full):
    small = size * SMALL
    head = pad + big * 0.8
    top = head + size * 2.6 + size * 2.2
    gap = row_gap * 0.4                                  # between the surveys and the diameters
    bottom = top + len(SOURCES) * row_gap + gap + size * 1.4
    h = round(bottom + size * 2.6 + pad * 0.7)
    x0, track = pad, w - 2 * pad - count_w
    bar = size * 0.7
    parts = [background(w, h, seed), f'<g font-family="{FONT}">',
             f'<text x="{pad}" y="{head:.1f}" font-size="{big}" font-weight="700" fill="{GOLD}">{pct(MEASURED)}</text>',
             f'<text x="{pad}" y="{head + size * 1.5:.1f}" font-size="{size}" fill="{TEXT}">'
             + html.escape(f"of the catalog's {ROWS:,} asteroids have a measured diameter" if full else
                           f"of {short(ROWS)} asteroids have a measured diameter", quote=False) + '</text>',
             f'<text x="{pad}" y="{head + size * 2.6:.1f}" font-size="{small:.1f}" fill="{DIM}">'
             + html.escape(f"AsteroidCatalog {RELEASE}: the bodies each survey supplies, and the diameters. "
                           f"Validation refused {CATALOG['rejected_rows']:,} rows." if full else
                           f"{RELEASE}, by survey:", quote=False) + '</text>']

    def row(y, k, name, about, segments, right):
        """A label line, then a bar across the catalog: segments are (width share, style)."""
        parts.append(f'<text x="{x0}" y="{y:.1f}" font-size="{size}" fill="{LABEL}">{html.escape(name)}'
                     + (f'<tspan fill="{DIM}" font-size="{small:.1f}">  {html.escape(about)}</tspan>' if full and about else "")
                     + '</text>')
        by = y + size * 0.55
        parts.append(f'<rect x="{x0}" y="{by:.1f}" width="{track:.1f}" height="{bar:.1f}" rx="2" fill="{DIM}" fill-opacity="0.08"/>')
        parts.append(f'<g class="grow" style="animation-delay:{0.15 + 0.08 * k:.2f}s">')
        at = x0
        for share, style in segments:
            width = track * share
            if style == "hollow":
                parts.append(f'<rect x="{at + 0.75:.1f}" y="{by + 0.75:.1f}" width="{max(width - 1.5, 0):.1f}" '
                             f'height="{bar - 1.5:.1f}" rx="2" fill="{DIM}" fill-opacity="0.12" stroke="{DIM}" stroke-width="1.5"/>')
            else:
                parts.append(f'<rect x="{at:.1f}" y="{by:.1f}" width="{width:.1f}" height="{bar:.1f}" rx="2" fill="{style}"/>')
            at += width + 2                               # a 2px gap between segments
        parts.append("</g>")
        ty = by + bar / 2 + size * 0.35
        if full:
            parts.append(f'<text x="{w - pad - count_w * 0.36:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" '
                         f'fill="{TEXT}">{right[0]}</text>')
            parts.append(f'<text x="{w - pad:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" fill="{DIM}">{right[1]}</text>')
        else:
            parts.append(f'<text x="{w - pad:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{size}" fill="{TEXT}">{right[0]}</text>')

    for k, s in enumerate(SOURCES):
        right = (f"{s['bodies']:,}", pct(s["bodies"])) if full else (short(s["bodies"]),)
        row(top + k * row_gap, k, s["name"], SUPPLIES.get(s["name"], ""), [(s["bodies"] / ROWS, BLUE)], right)
    dy = top + len(SOURCES) * row_gap + gap
    right = (f"{MEASURED:,}", pct(MEASURED)) if full else (short(MEASURED),)
    row(dy, len(SOURCES), "Measured diameters", "the rest estimated from brightness",
        [(MEASURED / ROWS, GOLD), (1 - MEASURED / ROWS, "hollow")], right)
    # What the diameter bar's two parts are.
    ly = bottom + size * 1.9
    s = size * 0.8
    parts.append(f'<rect x="{pad}" y="{ly - s * 0.85:.1f}" width="{s:.1f}" height="{s:.1f}" rx="2" fill="{GOLD}"/>')
    parts.append(f'<text x="{pad + s + size * 0.45:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("measured diameter" if full else "measured") + '</text>')
    lx = pad + size * (11 if full else 6.4)
    parts.append(f'<rect x="{lx + 0.75:.1f}" y="{ly - s * 0.85 + 0.75:.1f}" width="{s - 1.5:.1f}" height="{s - 1.5:.1f}" '
                 f'rx="2" fill="{DIM}" fill-opacity="0.12" stroke="{DIM}" stroke-width="1.5"/>')
    parts.append(f'<text x="{lx + s + size * 0.45:.1f}" y="{ly:.1f}" font-size="{small:.1f}" fill="{DIM}">'
                 + ("estimated from its brightness (H) and an assumed albedo" if full else "estimated") + '</text>')
    parts.append("</g>\n</svg>\n")
    # Wider than the default margin: a star in the gap between a bar's end and its count
    # reads as a mark beside the number.
    return panel.keep_clear("\n".join(parts), pad=24)


def update_readme(readme):
    """The README with this chart's alt text written in, and the sentence above it saying
    what the release is built from, so the prose can't keep an old release's numbers.
    refresh_counts.py calls it after refreshing the counts; check.py checks it."""
    readme = panel.write_alt(readme, "surveys.svg", ALT)
    readme, n = re.subn(r"(?m)^(\*\*What the catalog is built from\.\*\* ).*$", lambda m: m[1] + sentence(CATALOG), readme)
    if n != 1:
        sys.exit(f"README's sentence above the surveys chart matched {n} times, expected 1")
    return readme


def files():
    return {
        "surveys.svg": render(1200, 61, 40, 52, 19, 62, 200, True),
        "surveys-compact.svg": render(680, 62, 36, 60, 24, 66, 110, False),
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for file, svg in files().items():
        (out / file).write_text(svg, encoding="utf-8", newline="\n")
        print(file)


if __name__ == "__main__":
    main()
