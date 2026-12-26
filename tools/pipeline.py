"""Generate the diagram of how the space-economics repos feed each other (docs/pipeline*.svg).

`pipeline.svg` runs left to right for desktop widths. `pipeline-compact.svg` runs top to
bottom with larger text, for phones, where the wide version shrinks to about 350px; the
README swaps it in with <picture>, as it does for the stat tiles.

Solid arrows carry data (a release, an installed package or a run); dashed arrows are
citations. EVIDENCE holds, for every arrow, the file in one of its two repos that says so and
the words it says it in: `check.py --facts` reads each one weekly, and also looks through the
files that install packages for a repo of mine with no arrow, so the picture can't drift from
the repos as it had by December 2026, when three arrows were missing and one led to the wrong
repo. To add or move an arrow, change EDGES and its EVIDENCE together.

samebytes is the exception: nearly every repo here installs it for its tests, so it has one
arrow, to the pipeline, and its card says the rest (EVERYWHERE).

The cards sit so that no arrow crosses another or runs under a card; test_tools.py holds
them to that. Card widths fit the longest title, "asteroid-belt-gradient", even in a font as
wide as Verdana, which stands in for DejaVu Sans on Linux machines without Arial.

It moves the way the banner does: points of light run along the data arrows in the
direction the data goes, the citations' dashes creep toward what cites them, and a few
stars twinkle. With reduced motion it stands still, and the points of light, which only
show while they move, are gone.

The counts on the cards, and the pipeline's best result so far, are refresh_counts.py's, from
tools/counts.json, which also writes this picture's alt text into the README.

    python tools/pipeline.py docs
"""
import json
import sys
from pathlib import Path

import panel
from refresh_counts import millions

COUNTS = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
# The best mission the pipeline has found, over all the places it can deliver to.
BEST = min(COUNTS["economics"], key=lambda r: r["best"])["best"]
DOMAINS = len(COUNTS["research"])

# key: (title, the lines under it, brighter lines under those, kind). "repo" cards are
# repositories, "out" cards are what they produce.
NODES = {
    "gr": ("General_Research", (f"{COUNTS['sources']:,} sources in", f"{DOMAINS} domains, ranked", "by authority; all four",
                                "stages cite them"), (), "repo"),
    "ac": ("AsteroidCatalog", ("Stage 1: the catalog,", f"{millions(COUNTS['catalog_rows'])}M asteroids"), (), "repo"),
    "sc": ("spacecost", ("Stage 3: mission costs,", "six cited tables"), (), "repo"),
    "sv": ("spacevalue", ("Stage 2: mineral prices", "at eight destinations"), (), "repo"),
    "sm": ("spacemission", ("Stage 4: the missions,", "sized and costed"), (), "repo"),
    "abg": ("asteroid-belt-gradient", ("S/C gradient across", f"{COUNTS['belt']['classified']:,} asteroids"), (), "repo"),
    "es": ("economicspace", ("the pipeline: runs the", "four stages, each at", "a pinned version"),
           (f"best so far: ${BEST:,.2f} spent", "for every $1 it earns"), "repo"),
    "paper": ("Paper", ("AASTeX, rebuilt from", "two public inputs"), (), "out"),
    "targets": ("Mining targets", ("ranked by cost for", "each dollar earned"), (), "out"),
    "ss": ("spacesheet", ("one mission worked", "out by hand"), (), "repo"),
    "ru": ("spaceruns", ("runs on the whole", "catalog, on record"), (), "repo"),
    "sr": ("starred-repos", ("an audit of 211 repos", "the pipeline could use"), (), "repo"),
    "sb": ("samebytes", ("bit-identity checks;", "the stages use it too"), (), "repo"),
    "ql": ("quietlaunch", ("starts the dashboard", "with no console window"), (), "repo"),
    "qq": ("quietqueue", ("unattended job queue,", "pip package"), (), "repo"),
}
# Lines that differ on phones, where General_Research runs across the top.
TALL_LINES = {"gr": (f"{COUNTS['sources']:,} sources in {DOMAINS} domains, ranked by authority",)}

# (from, to, dashed)
EDGES = [
    ("gr", "ac", True),
    ("gr", "sc", True),
    ("gr", "sv", True),
    ("gr", "sm", True),
    ("sr", "sm", True),
    ("sr", "es", True),
    ("ac", "abg", False),
    ("abg", "paper", False),
    ("ac", "es", False),
    ("sc", "sv", False),
    ("sc", "es", False),
    ("sv", "sm", False),
    ("sv", "es", False),
    ("sm", "es", False),
    ("sb", "es", False),
    ("ql", "es", False),
    ("es", "targets", False),
    ("es", "ss", False),
    ("es", "ru", False),
    ("qq", "ru", False),
    ("ru", "ss", False),
]
# edge: (the repo whose README says so, or the repo/file, the words it says it in).
PIN = "github.com/loggger101/{}@".format
EVIDENCE = {
    ("gr", "ac"): ("AsteroidCatalog/CITATIONS.md", "https://github.com/loggger101/General_Research"),
    ("gr", "sc"): ("spacecost/CITATIONS.md", "General_Research rc-"),
    ("gr", "sv"): ("spacevalue/CITATIONS.md", "https://github.com/loggger101/General_Research"),
    ("gr", "sm"): ("spacemission/CITATIONS.md", "General_Research rc-"),
    ("sr", "sm"): ("spacemission/MODEL.md", "https://github.com/loggger101/starred-repos/"),
    ("sr", "es"): ("economicspace/CITATIONS.md", "https://github.com/loggger101/starred-repos"),
    ("ac", "abg"): ("asteroid-belt-gradient", "https://github.com/loggger101/AsteroidCatalog/releases/tag/data-"),
    ("abg", "paper"): ("asteroid-belt-gradient", "holds the paper (AASTeX 7). It reads its figures straight from"),
    ("ac", "es"): ("economicspace", "Installs the pinned, published [`asteroid_catalog`](https://github.com/loggger101/AsteroidCatalog)"),
    ("sc", "sv"): ("spacevalue/pyproject.toml", PIN("spacecost")),
    ("sc", "es"): ("economicspace/requirements.txt", PIN("spacecost")),
    ("sv", "sm"): ("spacemission/pyproject.toml", PIN("spacevalue")),
    ("sv", "es"): ("economicspace/requirements.txt", PIN("spacevalue")),
    ("sm", "es"): ("economicspace/requirements.txt", PIN("spacemission")),
    ("sb", "es"): ("economicspace/requirements-verify.txt", PIN("samebytes")),
    ("ql", "es"): ("economicspace/requirements-ui.txt", PIN("quietlaunch")),
    ("es", "targets"): ("economicspace", "The UI ranks by `total_cost_usd / gross_value_usd` rather than `profit_usd`"),
    ("es", "ss"): ("spacesheet", "A checkout of economicspace"),
    ("es", "ru"): ("spaceruns", "A checkout of economicspace"),
    ("qq", "ru"): ("spaceruns/requirements.txt", PIN("quietqueue")),
    ("ru", "ss"): ("spacesheet", "[spaceruns](https://github.com/loggger101/spaceruns): `--records PATH`"),
}
# Installed by nearly every repo here; one arrow stands for them all.
EVERYWHERE = "samebytes"

ALT = (
    f"How the repos connect. General_Research holds the {COUNTS['sources']:,} sources the pipeline's four stages cite: AsteroidCatalog, "
    "the catalog; spacevalue, mineral prices; spacecost, mission costs; and spacemission, the missions. spacevalue installs "
    "spacecost, and spacemission installs spacevalue. economicspace runs all four, each at a pinned version, and ranks mining "
    f"targets by cost for each dollar earned; the best so far spends ${BEST:,.2f} for every $1. It also installs quietlaunch, for its "
    "dashboard, and samebytes. The starred-repos audit is cited by economicspace and spacemission. spaceruns runs the pipeline "
    "on the whole catalog, on quietqueue, and spacesheet works one of its missions out by hand, reading the runs' records. "
    "AsteroidCatalog's releases also feed asteroid-belt-gradient, which builds the paper."
)


# The arrowheads: bright for data, dim for citations.
MARKERS = tuple(
    f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    f'<path d="M0 0 L10 5 L0 10 z" fill="{colour}"/></marker>'
    for name, colour in (("arrow", "#5ba3dc"), ("arrow-dim", "#7d8fb3")))
FLOW_GAP = 48          # px between the points of light on a data arrow
FLOW_SECONDS = 1.4     # time for each to travel FLOW_GAP


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, defs=MARKERS, rules=(
        f".flow {{ opacity: 0; animation: flow {FLOW_SECONDS}s linear infinite; }}",
        f"@keyframes flow {{ from {{ stroke-dashoffset: {FLOW_GAP}; opacity: 0.9; }} to {{ stroke-dashoffset: 0; opacity: 0.9; }} }}",
        ".cite { animation: cite 1.2s linear infinite; }",
        "@keyframes cite { from { stroke-dashoffset: 10; } to { stroke-dashoffset: 0; } }",
    ), animated=("flow", "cite"))


def card(key, box, title_size, line_size, lines):
    """A node's card: its title and lines, centred in the box however tall it is."""
    x, y, w, h = box
    title, _, notes, kind = NODES[key]
    if kind == "repo":
        frame, colour = 'fill="#13213f" stroke="#2f4a7a" stroke-width="1.5"', "#5ba3dc"
    else:
        frame, colour = 'fill="#1b2a4f" fill-opacity="0.5" stroke="#5ba3dc" stroke-width="1.5" stroke-dasharray="6 5"', "#dbe3f5"
    step = line_size * 1.3
    note_gap = step * 0.6 if notes else 0
    block = title_size + (len(lines) + len(notes)) * step + note_gap
    top = y + (h - block) / 2 + title_size * 0.85
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" {frame}/>',
             f'<text x="{x + 16}" y="{top:.1f}" font-size="{title_size}" font-weight="700" fill="{colour}">{title}</text>']
    for k, line in enumerate((*lines, *notes), 1):
        note = k > len(lines)
        parts.append(f'<text x="{x + 16}" y="{top + k * step + 4 + note * note_gap:.1f}" font-size="{line_size}" '
                     f'fill="{"#dbe3f5" if note else "#b9c6e4"}">{line}</text>')
    return "\n".join(parts)


def arrow(d, dashed, head):
    """The path d as a citation (dashed, its dashes creeping forward) or as a data arrow
    with points of light running along it. A dash offset falling to 0 moves the pattern
    toward the end of the path. Each point of light is a wide faint dot under a small bright
    one; the group's dash offset, which both inherit, moves them together. Without a head,
    it is a branch that joins another arrow's line."""
    if dashed:
        return f'<path class="cite" d="{d}" fill="none" stroke="#7d8fb3" stroke-width="2" stroke-dasharray="5 5" marker-end="url(#arrow-dim)"/>'
    dots = f'fill="none" stroke-linecap="round" stroke-dasharray="0.01 {FLOW_GAP - 0.01}"'
    marker = ' marker-end="url(#arrow)"' if head else ""
    return (f'<path d="{d}" fill="none" stroke="#5ba3dc" stroke-width="2.5"{marker}/>'
            f'<g class="flow"><path d="{d}" {dots} stroke="#5ba3dc" stroke-opacity="0.45" stroke-width="13"/>'
            f'<path d="{d}" {dots} stroke="#ffffff" stroke-width="6"/></g>')


def elbow(points, r=8):
    """The path along straight runs through points, with each corner rounded."""
    d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (x0, y0), (x1, y1), (x2, y2) in zip(points, points[1:], points[2:]):
        # Stop r short of the corner, then curve round it to r past it.
        ux, uy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        vx, vy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        d += f" L{x1 - ux * r:.1f} {y1 - uy * r:.1f} Q{x1:.1f} {y1:.1f} {x1 + vx * r:.1f} {y1 + vy * r:.1f}"
    return d + f" L{points[-1][0]:.1f} {points[-1][1]:.1f}"


def legend(at, size):
    """What the lines and the dashed frame mean, each at its place in at."""
    keys = (('stroke="#5ba3dc" stroke-width="2.5"', "a release, package or run"),
            ('stroke="#7d8fb3" stroke-width="2" stroke-dasharray="5 5"', "a citation"),
            (None, "a result, not a repo"))
    parts = [f'<g font-size="{size}" fill="#b9c6e4">']
    for (x, y), (stroke, words) in zip(at, keys):
        mid = y - size * 0.35
        parts.append(f'<line x1="{x}" y1="{mid:.1f}" x2="{x + 34}" y2="{mid:.1f}" {stroke}/>' if stroke else
                     f'<rect x="{x + 1}" y="{mid - size * 0.5:.1f}" width="32" height="{size}" rx="4" fill="#1b2a4f" '
                     'fill-opacity="0.5" stroke="#5ba3dc" stroke-width="1.5" stroke-dasharray="6 5"/>')
        parts.append(f'<text x="{x + 44}" y="{y}">{words}</text>')
    return "\n".join(parts + ["</g>"])


TIP = 3     # px an arrow's tip stops short of its card


def out(box, side, f=0.5):
    """Where an arrow leaves box: f of the way along its side (left, right, top, bottom)."""
    x, y, w, h = box
    return {"left": (x, y + h * f), "right": (x + w, y + h * f), "top": (x + w * f, y), "bottom": (x + w * f, y + h)}[side]


def into(box, side, f=0.5):
    """Where an arrow's tip stops at box."""
    x, y = out(box, side, f)
    dx, dy = {"left": (-TIP, 0), "right": (TIP, 0), "top": (0, -TIP), "bottom": (0, TIP)}[side]
    return x + dx, y + dy


# Desktop: four columns, left to right. General_Research stands beside the first three stages
# and economicspace beside the last three, so what each gives or takes runs straight across.
# AsteroidCatalog goes on to the paper along the top. Below, starred-repos and samebytes reach
# economicspace's bottom along two lanes under spacemission.
CW, GAP = {1: 244, 2: 240, 3: 300, 4: 206}, 54
CX = {1: 24}
for col in (2, 3, 4):
    CX[col] = CX[col - 1] + CW[col - 1] + GAP
CH, STEP, TOP = 100, 144, 30
ROW = {1: TOP, 2: TOP + STEP, 3: TOP + 2 * STEP, 4: TOP + 3 * STEP, 5: TOP + 3 * STEP + CH + 66}


def cell(col, row, last=None):
    return CX[col], ROW[row], CW[col], ROW[last or row] + CH - ROW[row]


WIDE = {
    "gr": cell(1, 1, 3), "ac": cell(2, 1), "abg": cell(3, 1), "paper": cell(4, 1),
    "sc": cell(2, 2), "es": cell(3, 2, 4), "targets": cell(4, 2),
    "sv": cell(2, 3), "ss": cell(4, 3),
    "sr": cell(1, 4), "sm": cell(2, 4), "ru": cell(4, 4),
    "sb": cell(2, 5), "ql": cell(3, 5), "qq": cell(4, 5),
}


def across(b, a, to):
    """Straight across from a's right side into to's left, at the height of whichever is shorter."""
    y = out(min(b[a], b[to], key=lambda box: box[3]), "right")[1]
    return [(out(b[a], "right")[0], y), (into(b[to], "left")[0], y)]


def down(b, a, to):
    """Straight down (or up) from a into to, which are in one column."""
    x = out(b[a], "top")[0]
    below = b[to][1] > b[a][1]
    return [(x, out(b[a], "bottom" if below else "top")[1]), (x, into(b[to], "top" if below else "bottom")[1])]


def wide_paths(b):
    gutter_12, gutter_23 = CX[2] - GAP / 2, CX[3] - GAP / 2
    under = ROW[4] + CH
    lane_sr, lane_sb = under + 26, under + 46
    x_sr, x_sb = out(b["es"], "top", 0.14)[0], out(b["es"], "top", 0.32)[0]
    paths = {e: across(b, *e) for e in (("gr", "ac"), ("gr", "sc"), ("gr", "sv"), ("ac", "abg"), ("abg", "paper"), ("sc", "es"),
                                        ("sv", "es"), ("sm", "es"), ("es", "targets"), ("es", "ss"), ("es", "ru"))}
    paths |= {e: down(b, *e) for e in (("sc", "sv"), ("sv", "sm"), ("ql", "es"), ("qq", "ru"), ("ru", "ss"))}
    gr_y, sm_y = ROW[3] + CH - 18, out(b["sm"], "left", 0.26)[1]
    sr_y = out(b["sm"], "left", 0.62)[1]
    ac_y, es_y = out(b["ac"], "right", 0.78)[1], ROW[2] + 18
    return paths | {
        ("gr", "sm"): [(CX[1] + CW[1], gr_y), (gutter_12, gr_y), (gutter_12, sm_y), (CX[2] - TIP, sm_y)],
        ("sr", "sm"): [(CX[1] + CW[1], sr_y), (CX[2] - TIP, sr_y)],
        ("ac", "es"): [(CX[2] + CW[2], ac_y), (gutter_23, ac_y), (gutter_23, es_y), (CX[3] - TIP, es_y)],
        ("sr", "es"): [out(b["sr"], "bottom"), (out(b["sr"], "bottom")[0], lane_sr), (x_sr, lane_sr), (x_sr, under + TIP)],
        ("sb", "es"): [out(b["sb"], "top"), (out(b["sb"], "top")[0], lane_sb), (x_sb, lane_sb), (x_sb, under + TIP)],
    }


# Phones: General_Research across the top, then eight rows of two. The four stages and what
# else feeds the pipeline go down the left, and what comes out of it down the right.
# Citations come down the left edge; AsteroidCatalog's and spacecost's data share a line down
# the middle into economicspace's upper left, quietlaunch's and samebytes' one up into its
# lower left; its own runs go down the right edge.
PW, LW, RW, PGUTTER = 760, 288, 320, 72
PX = (PW - LW - PGUTTER - RW) // 2
PH, PSTEP, PTOP = 112, 152, 22
PRX = PX + LW + PGUTTER


def pcell(right, row, last=None):
    first, last = PTOP + 92 + 40 + (row - 1) * PSTEP, PTOP + 92 + 40 + ((last or row) - 1) * PSTEP
    return PRX if right else PX, first, RW if right else LW, last + PH - first


TALL = {"gr": (PX, PTOP, PW - 2 * PX, 92),
        "abg": pcell(1, 1), "paper": pcell(1, 2), "es": pcell(1, 3, 5), "targets": pcell(1, 6), "ss": pcell(1, 7), "ru": pcell(1, 8),
        **{key: pcell(0, row) for row, key in enumerate(("ac", "sc", "sv", "sm", "sr", "ql", "sb", "qq"), 1)}}


def tall_paths(b):
    edge_l, edge_r, mid = PX - 25, PW - PX + 25, PX + LW + PGUTTER / 2
    paths = {e: across(b, *e) for e in (("ac", "abg"), ("sv", "es"), ("sm", "es"), ("sr", "es"), ("qq", "ru"))}
    paths |= {e: down(b, *e) for e in (("abg", "paper"), ("sc", "sv"), ("sv", "sm"), ("sr", "sm"), ("es", "targets"), ("ru", "ss"))}
    ac_x = out(b["ac"], "top")[0]
    paths["gr", "ac"] = [(ac_x, out(b["gr"], "bottom")[1]), (ac_x, into(b["ac"], "top")[1])]
    for key in ("sc", "sv", "sm"):
        paths["gr", key] = [out(b["gr"], "left"), (edge_l, out(b["gr"], "left")[1]), (edge_l, out(b[key], "left")[1]), into(b[key], "left")]
    for key in ("ss", "ru"):
        y = b["es"][1] + b["es"][3] - 30
        paths["es", key] = [(PRX + RW, y), (edge_r, y), (edge_r, out(b[key], "right")[1]), into(b[key], "right")]
    top_in, low_in = b["es"][1] + 24, b["es"][1] + b["es"][3] - 24
    ac_y = out(b["ac"], "right", 0.8)[1]
    paths["ac", "es"] = [(PX + LW, ac_y), (mid, ac_y), (mid, top_in), (PRX - TIP, top_in)]
    paths["sc", "es"] = [out(b["sc"], "right"), (mid, out(b["sc"], "right")[1])]
    sb_y = out(b["sb"], "right")[1]
    paths["sb", "es"] = [(PX + LW, sb_y), (mid, sb_y), (mid, low_in), (PRX - TIP, low_in)]
    paths["ql", "es"] = [out(b["ql"], "right"), (mid, out(b["ql"], "right")[1])]
    return paths


# Edges that end on another's line, which carries them the rest of the way: no head of their own.
TALL_BRANCHES = {("sc", "es"), ("ql", "es")}


def render(w, h, seed, boxes, paths, branches, title_size, line_size, legend_at, lines=()):
    parts = [background(w, h, seed), f'<g font-family="{FONT}">']
    parts += [arrow(elbow(paths[a, b]), dashed, (a, b) not in branches) for a, b, dashed in EDGES]
    parts += [card(key, boxes[key], title_size, line_size, dict(lines).get(key, NODES[key][1])) for key in NODES]
    parts += [legend(legend_at, line_size - 1), "</g>\n</svg>\n"]
    runs = [(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            for points in paths.values() for (x0, y0), (x1, y1) in zip(points, points[1:])]
    return panel.keep_clear("\n".join(parts), also=runs)


def files():
    foot, row5 = ROW[5] + CH, ROW[5] + 24
    tall_foot = TALL["ru"][1] + PH
    return {
        "pipeline.svg": render(1200, foot + 30, 7, WIDE, wide_paths(WIDE), set(), 22, 17,
                               [(CX[1], row5 + 28 * k) for k in range(3)]),
        "pipeline-compact.svg": render(PW, tall_foot + 88, 8, TALL, tall_paths(TALL), TALL_BRANCHES, 24, 22,
                                       [(PX, tall_foot + 38), (PRX, tall_foot + 38), (PX, tall_foot + 68)], TALL_LINES.items()),
    }


def update_readme(readme):
    """The README with this diagram's alt text written in. refresh_counts.py calls it after
    refreshing the counts; check.py checks it."""
    return panel.write_alt(readme, "pipeline.svg", ALT)


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for name, svg in files().items():
        (folder / name).write_text(svg, encoding="utf-8", newline="\n")
        print(name)


if __name__ == "__main__":
    main()
