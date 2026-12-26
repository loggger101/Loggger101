"""Generate the diagram of how the space-economics repos relate (docs/pipeline*.svg).

Every repo has a card. An arrow runs from a repo to one that uses it: solid for what is handed
over (a release, a package, a checkout, a run), dashed for sources and findings it cites.
samebytes would need nine arrows, so the nine repos that run its checks carry its mark instead,
an equals sign on the card's edge, as its own card does.

LINKS holds the solid arrows, CITES the dashed ones and MARKED the repos with the mark, each
with the file that shows it and the words it shows it in, and CARD_FACTS does the same for the
figures written on the cards by hand. `check.py --facts` reads them all weekly. It also reads
INSTALLS, the files these repos list their packages in, and reports one of my repos that another
installs without the picture showing it. To add or move an arrow, change its line there and its
path in both layouts.

`pipeline.svg` runs left to right for desktop widths. `pipeline-compact.svg` runs top to bottom
with larger text, for phones, where the wide version shrinks to about 350px; the README swaps it
in with <picture>, as it does for the stat tiles.

The cards sit so that no arrow crosses another or runs under a card; test_tools.py holds them to
that. Lines that share a stretch have the same start, or the same end (BRANCHES). Card widths fit
the longest title, "asteroid-belt-gradient", even in a font as wide as Verdana, which stands in
for DejaVu Sans on Linux machines without Arial.

It moves the way the banner does: points of light run along the solid arrows in the direction
they point, the citations' dashes creep toward what cites them, and a few stars twinkle. With
reduced motion it stands still, and the points of light, which only show while they move, are
gone.

The counts on the cards, and the pipeline's best result so far, are refresh_counts.py's, from
tools/counts.json, which also writes this picture's alt text into the README.

    python tools/pipeline.py docs
"""
import json
import re
import sys
from pathlib import Path

import panel
from refresh_counts import millions

COUNTS = json.loads((Path(__file__).parent / "counts.json").read_text(encoding="utf-8"))
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BLUE, TEXT, SOFT, DIM, GOLD = "#5ba3dc", "#dbe3f5", "#b9c6e4", "#7d8fb3", "#e8c27a"
# What the best mission the pipeline has found spends to earn $1, over all the places it can deliver to.
BEST = min(COUNTS["economics"], key=lambda r: r["best"])["best"]

# key: (title, the lines under it, kind). "repo" cards are repositories, "out" cards are results.
NODES = {
    "gr": ("General_Research", (f"{COUNTS['sources']:,} sources behind", "the pipeline's numbers"), "repo"),
    "ac": ("AsteroidCatalog", ("Stage 1: a catalog of", f"{millions(COUNTS['catalog_rows'])}M asteroids"), "repo"),
    "abg": ("asteroid-belt-gradient", (f"did {COUNTS['belt']['classified']:,} asteroids", "form where they are?"), "repo"),
    "paper": ("Paper", ("every number rebuilt", "from two public files"), "out"),
    "sr": ("starred-repos", ("an audit of 211 repos", "the pipeline could use"), "repo"),
    "sm": ("spacemission", ("Stage 4: best mission", "to each asteroid"), "repo"),
    "es": ("economicspace", ("the pipeline: runs four", "stages at pinned versions"), "repo"),
    "targets": ("Mining targets", ("best so far: spend", f"${BEST:,.2f} to earn $1"), "out"),
    "sb": ("samebytes", ("checks files and runs", "match, byte for byte"), "repo"),
    "sv": ("spacevalue", ("Stage 2: mineral prices", "at eight destinations"), "repo"),
    "ql": ("quietlaunch", ("starts the dashboard", "without a console"), "repo"),
    "vw": ("spaceview", ("shows a run's results", "in the browser"), "repo"),
    "ss": ("spacesheet", ("one mission redone", "by hand, as a check"), "repo"),
    "sc": ("spacecost", ("Stage 3: mission costs,", "in six cited tables"), "repo"),
    "qq": ("quietqueue", ("keeps long jobs going,", "unattended"), "repo"),
    "ru": ("spaceruns", ("starts and records", "full-catalog runs"), "repo"),
}

RESEARCH, STARRED = "https://github.com/loggger101/General_Research", "https://github.com/loggger101/starred-repos"
PIN = "github.com/loggger101/{}@".format
# (from, to): (what is handed over, the repo whose README shows it or the repo/file, the words it shows it in).
LINKS = {
    ("ac", "es"): ("its catalog", "economicspace",
                   "Installs the pinned, published [`asteroid_catalog`](https://github.com/loggger101/AsteroidCatalog)"),
    ("sv", "es"): ("its prices", "economicspace/modules/mineral_value.py", "IT INSTALLS PUBLISHED PRICES"),
    ("sc", "es"): ("its cost tables", "economicspace/modules/transportation.py", "this module is the adapter that drives it"),
    ("sm", "es"): ("its mission search", "economicspace/modules/calc.py", "THE MODEL IS NOT IN THIS FILE ANY MORE"),
    ("sc", "sv"): ("its delivery costs", "spacevalue/spacevalue/catalog.py", "delivered_cost_usd_per_kg = spacecost.delivered_cost_usd_per_kg"),
    ("ql", "es"): ("its launcher", "economicspace/requirements-ui.txt", PIN("quietlaunch")),
    ("vw", "es"): ("its Results page", "economicspace/requirements-ui.txt", PIN("spaceview")),
    ("vw", "ru"): ("the small copies it publishes", "spaceruns/requirements-publish.txt", PIN("spaceview")),
    ("es", "targets"): ("the ranking", "economicspace", "to produce a ranked"),
    ("es", "ru"): ("the pipeline", "spaceruns", "A checkout of economicspace"),
    ("es", "ss"): ("its inputs and results", "spacesheet", "A checkout of economicspace, with the inputs"),
    ("qq", "ru"): ("its job queue", "spaceruns/requirements.txt", PIN("quietqueue")),
    ("ru", "ss"): ("the runs' records", "spacesheet", "[spaceruns](https://github.com/loggger101/spaceruns): `--records PATH`"),
    ("ac", "abg"): ("its catalog", "asteroid-belt-gradient", "asteroids with a published taxonomy in the AsteroidCatalog release"),
    ("abg", "paper"): ("its figures and numbers", "asteroid-belt-gradient", "Analysis code and paper for L. M. Edwards"),
}
# (from, to): (where the citation is, the words).
CITES = {
    ("gr", "ac"): ("AsteroidCatalog/CITATIONS.md", RESEARCH),
    ("gr", "sm"): ("spacemission/CITATIONS.md", "General_Research rc-"),
    ("gr", "sv"): ("spacevalue/CITATIONS.md", RESEARCH),
    ("gr", "sc"): ("spacecost/CITATIONS.md", "General_Research rc-"),
    ("gr", "es"): ("economicspace", RESEARCH),
    ("gr", "ss"): ("spacesheet/frozen/stage3/PROVENANCE.md", RESEARCH),
    ("sr", "ac"): ("AsteroidCatalog/tools/sbdb_fields.py", "in starred-repos proposed"),
    ("sr", "sm"): ("spacemission/MODEL.md", STARRED),
    ("sr", "es"): ("economicspace/CITATIONS.md", STARRED),
}
# The repos that run samebytes' checks: (where each installs or imports it, the words).
MARKED = {
    **{key: (f"{NODES[key][0]}/{file}", PIN("samebytes")) for key, file in (
        ("ac", "pyproject.toml"), ("sv", "pyproject.toml"), ("sc", "pyproject.toml"), ("sm", "pyproject.toml"), ("ql", "pyproject.toml"),
        ("qq", "pyproject.toml"), ("vw", "pyproject.toml"), ("es", "requirements-verify.txt"), ("ru", "requirements.txt"))},
    "ss": ("spacesheet/worked_calculation.py", "from samebytes.frames import"),
}
# (words on a card, the repo whose README says so, the words it says it in).
CARD_FACTS = [
    ("an audit of 211 repos", "starred-repos", "An audit of 17 starred repositories"),       # 17
    ("an audit of 211 repos", "starred-repos", "the 194 stars added after the first audit"),  # + 194
    ("eight destinations", "spacevalue", "## The eight destinations"),
    ("six cited tables", "spacecost", "Six tables,"),
    ("two public files", "asteroid-belt-gradient", "from two public inputs"),
]
# The files these repos list their packages in.
INSTALLS = [f"{repo}/{file}" for repo, files in {
    "AsteroidCatalog": ("pyproject.toml",), "asteroid-belt-gradient": ("pyproject.toml",),
    "economicspace": ("requirements.txt", "requirements-rust.txt", "requirements-ui.txt", "requirements-verify.txt"),
    "quietlaunch": ("pyproject.toml",), "quietqueue": ("pyproject.toml",), "samebytes": ("pyproject.toml",),
    "spacecost": ("pyproject.toml",), "spacevalue": ("pyproject.toml",),
    "spaceruns": ("requirements.txt", "requirements-publish.txt"), "spaceview": ("pyproject.toml",),
    "starred-repos": ("requirements.txt",),
    "spacemission": ("pyproject.toml", "requirements-rust.txt", "requirements-verify.txt"),
}.items() for file in files]
# (from, to): the words an install stands under where only a check of that repo needs it, so it has no arrow.
CHECK_ONLY = {("spacecost", "spacemission"): "spacecost for check_docs.py"}

ALT = (
    "How the space economics repos relate. economicspace is the pipeline. It runs four stages, each a repo of its own at a pinned "
    f"version: AsteroidCatalog, a catalog of {millions(COUNTS['catalog_rows'])}M asteroids; spacevalue, mineral prices; spacecost, mission "
    "costs; and spacemission, which finds the best mission to each asteroid. spacevalue also takes delivery costs from spacecost. "
    "quietlaunch opens economicspace's dashboard, and spaceview is the dashboard's Results page. economicspace ranks the mining "
    f"targets; the best so far spends ${BEST:,.2f} to earn $1. spaceruns runs it on the whole catalog, on quietqueue, and publishes "
    "the results, with small copies that spaceview makes and opens. spacesheet works "
    "one mission out by hand from economicspace's inputs and spaceruns' records. AsteroidCatalog also feeds asteroid-belt-gradient, which "
    f"tests whether asteroids formed where they are now and builds the paper. General_Research's {COUNTS['sources']:,} sources are cited by the four stages, economicspace and spacesheet, and the "
    "starred-repos audit by AsteroidCatalog, spacemission and economicspace. samebytes checks that files and runs match, "
    "byte for byte; ten of the repos, the stages among them, run its checks."
)

# The arrowheads: bright for what is handed over, dim for citations.
MARKERS = tuple(
    f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    f'<path d="M0 0 L10 5 L0 10 z" fill="{colour}"/></marker>'
    for name, colour in (("arrow", BLUE), ("arrow-dim", DIM)))
FLOW_GAP = 48          # px between the points of light on a solid arrow
FLOW_SECONDS = 1.4     # time for each to travel FLOW_GAP


def background(w, h, seed):
    return panel.background(w, h, seed, ALT, defs=MARKERS, rules=(
        f".flow {{ opacity: 0; animation: flow {FLOW_SECONDS}s linear infinite; }}",
        f"@keyframes flow {{ from {{ stroke-dashoffset: {FLOW_GAP}; opacity: 0.9; }} to {{ stroke-dashoffset: 0; opacity: 0.9; }} }}",
        ".cite { animation: cite 1.2s linear infinite; }",
        "@keyframes cite { from { stroke-dashoffset: 10; } to { stroke-dashoffset: 0; } }",
    ), animated=("flow", "cite"))


def arrow(d, dashed, head=True):
    """The path d as a citation (dashed, its dashes creeping forward) or as a solid arrow with
    points of light running along it. A dash offset falling to 0 moves the pattern toward the
    end of the path. Each point of light is a wide faint dot under a small bright one; the
    group's dash offset, which both inherit, moves them together. Without a head, it is a branch
    that joins another arrow's line."""
    if dashed:
        return f'<path class="cite" d="{d}" fill="none" stroke="{DIM}" stroke-width="2" stroke-dasharray="5 5" marker-end="url(#arrow-dim)"/>'
    dots = f'fill="none" stroke-linecap="round" stroke-dasharray="0.01 {FLOW_GAP - 0.01}"'
    marker = ' marker-end="url(#arrow)"' if head else ""
    return (f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="2.5"{marker}/>'
            f'<g class="flow"><path d="{d}" {dots} stroke="{BLUE}" stroke-opacity="0.45" stroke-width="13"/>'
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


PAD = 16        # px from a card's edge to its text


def texts(key, box, title_size, line_size):
    """The lines of a card, centred top to bottom: (x, baseline, size, weight, colour, words) each."""
    x, y, w, h = box
    title, lines, kind = NODES[key]
    gap = line_size * 1.3
    top = y + (h - title_size - len(lines) * gap) / 2 + title_size * 0.85
    return ([(x + PAD, top, title_size, 700, BLUE if kind == "repo" else TEXT, title)] +
            [(x + PAD, top + 4 + gap * (k + 1), line_size, 400, SOFT, line) for k, line in enumerate(lines)])


MARK = 9        # the radius of samebytes' mark


def mark(cx, cy):
    """samebytes' mark: an equals sign in a ring."""
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{MARK}" fill="#13213f" stroke="{GOLD}" stroke-width="1.5"/>'
            f'<path d="M{cx - 4:.1f} {cy - 2.2:.1f} h8 M{cx - 4:.1f} {cy + 2.2:.1f} h8" stroke="{GOLD}" stroke-width="1.8" fill="none"/>')


# What a card is to the pipeline, where its first line opens with that: drawn bold.
ROLE = re.compile(r"^(Stage \d|the pipeline):")


def card(key, box, title_size, line_size):
    x, y, w, h = box
    # The pipeline itself, where most arrows lead, has a brighter edge than the other repos.
    look = (f'fill="#13213f" stroke="{BLUE if key == "es" else "#2f4a7a"}" stroke-width="{2 if key == "es" else 1.5}"' if NODES[key][2] == "repo" else
            f'fill="#1b2a4f" fill-opacity="0.5" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="6 5"')
    bold = f'<tspan font-weight="700" fill="{TEXT}">\\g<0></tspan>'
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" {look}/>']
    if key in MARKED or key == "sb":
        parts.append(mark(x + w - 22, y))
    parts += [f'<text x="{tx}" y="{ty:.1f}" font-size="{size}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight != 400 else ""} fill="{colour}">{ROLE.sub(bold, words)}</text>'
              for tx, ty, size, weight, colour, words in texts(key, box, title_size, line_size)]
    return "\n".join(parts)


KEYS = ("feeds data or code to", "is cited by", "a result, not a repo", "runs samebytes' checks")


def legend(at, size):
    """What the arrows, the dashed frame and the mark mean, each at its place in at."""
    parts = [f'<g font-size="{size}" fill="{SOFT}">']
    for k, ((x, y), words) in enumerate(zip(at, KEYS)):
        mid = y - size * 0.35
        parts.append((f'<path d="M{x} {mid:.1f} h36" stroke="{BLUE}" stroke-width="2.5" fill="none" marker-end="url(#arrow)"/>',
                      f'<path d="M{x} {mid:.1f} h36" stroke="{DIM}" stroke-width="2" stroke-dasharray="5 5" fill="none" marker-end="url(#arrow-dim)"/>',
                      f'<rect x="{x + 1}" y="{mid - 8:.1f}" width="34" height="16" rx="4" fill="#1b2a4f" fill-opacity="0.5" stroke="{BLUE}" '
                      'stroke-width="1.5" stroke-dasharray="6 5"/>', mark(x + 18, mid))[k])
        parts.append(f'<text x="{x + 46}" y="{y}">{words}</text>')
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


def across(b, a, to, f=0.5):
    """Straight right from a into to, which are in one row, f of the way down them."""
    return [out(b[a], "right", f), into(b[to], "left", f)]


def upright(b, a, to, x=None):
    """Straight up or down from a into to, at x or the middle of a."""
    x = out(b[a], "top")[0] if x is None else x
    below = b[to][1] > b[a][1]
    return [(x, out(b[a], "bottom" if below else "top")[1]), (x, into(b[to], "top" if below else "bottom")[1])]


# spacevalue's arrow into economicspace ends on spacecost's line, which carries both the rest of
# the way: it has no head of its own.
BRANCHES = {("sv", "es")}

# quietlaunch's card stops this far short of its column's edge, for spaceview's arrow to pass it on
# the way up to economicspace, clear of the mark at spaceview's corner.
LANE = 58


def beside_launcher(b):
    """Where that arrow runs."""
    x, _, w, _ = b["ql"]
    return x + w + 18


# Desktop: four columns and four rows, left to right. The top row runs from the sources to the
# paper and the second from the audit to the mining targets. The stages stand in the second column,
# each beside or under the one it feeds. General_Research's citations go round starred-repos and down
# the first gap to the stages, and over everything and down the right edge to economicspace and
# spacesheet. The audit's run between the top two rows, with AsteroidCatalog's data over them.
# quietqueue's arrow runs under everything to spaceruns, over the legend.
CH, W_ROWS = 104, (34, 200, 354, 508)
W_COLS = {1: (34, 256), 2: (332, 240), 3: (618, 292), 4: (950, 210)}
WIDE = {key: (W_COLS[c][0], W_ROWS[r], W_COLS[c][1], CH) for key, c, r in (
    ("gr", 1, 0), ("ac", 2, 0), ("abg", 3, 0), ("paper", 4, 0), ("sm", 2, 1), ("es", 3, 1), ("targets", 4, 1),
    ("sr", 1, 1), ("sb", 1, 2), ("sv", 2, 2), ("ql", 3, 2), ("ss", 4, 2), ("qq", 1, 3), ("sc", 2, 3), ("vw", 3, 3), ("ru", 4, 3))}
WIDE["ql"] = (*WIDE["ql"][:2], W_COLS[3][1] - LANE, CH)
W_FOOT = W_ROWS[3] + CH + 25        # quietqueue's line under the last row


def wide_paths(b):
    left, first, packages, third, cited, right = 17, 308, 595, 924, 937, 1183       # the lines down the edges and the gaps
    top, under = 17, W_ROWS[1] + CH + 24                                    # over the first row, and under the second
    data, audit = W_ROWS[0] + CH + 18, W_ROWS[0] + CH + 38                  # the two between the top rows
    y = lambda key, side, f: out(b[key], side, f)[1]
    start = out(b["gr"], "left")
    down = [start, (left, start[1]), (left, under), (first, under)]         # General_Research's, as far as the stages
    over = [out(b["gr"], "top"), (out(b["gr"], "top")[0], top), (right, top)]       # and as far as the right edge
    paths = {e: across(b, *e) for e in (("gr", "ac"), ("ac", "abg"), ("abg", "paper"))}
    paths |= {e: across(b, *e, 0.36) for e in (("sr", "sm"), ("sm", "es"), ("es", "targets"))}
    paths |= {e: upright(b, *e) for e in (("sc", "sv"), ("ql", "es"), ("ru", "ss"))}
    paths |= {("gr", key): down + [(first, y(key, "left", f)), into(b[key], "left", f)] for key, f in (("sm", 0.76), ("sv", 0.5), ("sc", 0.5))}
    up, tip = out(b["sr"], "top", 0.8), into(b["ac"], "bottom", 0.3)
    return paths | {
        ("gr", "es"): over + [(right, under), (cited, under), (cited, y("es", "right", 0.59)), into(b["es"], "right", 0.59)],
        ("gr", "ss"): over + [(right, y("ss", "right", 0.5)), into(b["ss"], "right")],
        ("sr", "ac"): [up, (up[0], audit), (tip[0], audit), tip],
        ("sr", "es"): [up, (up[0], audit), (into(b["es"], "top", 0.25)[0], audit), into(b["es"], "top", 0.25)],
        ("ac", "es"): [out(b["ac"], "right", 0.78), (595, y("ac", "right", 0.78)), (595, data), (into(b["es"], "top", 0.6)[0], data), into(b["es"], "top", 0.6)],
        ("sc", "es"): [out(b["sc"], "right"), (packages, y("sc", "right", 0.5)), (packages, y("es", "left", 0.76)), into(b["es"], "left", 0.76)],
        ("sv", "es"): [out(b["sv"], "right"), (packages, y("sv", "right", 0.5))],
        ("es", "ss"): [out(b["es"], "right", 0.82), (third, y("es", "right", 0.82)), (third, y("ss", "left", 0.5)), into(b["ss"], "left")],
        ("es", "ru"): [out(b["es"], "right", 0.82), (third, y("es", "right", 0.82)), (third, y("ru", "left", 0.3)), into(b["ru"], "left", 0.3)],
        ("vw", "es"): upright(b, "vw", "es", beside_launcher(b)),
        ("vw", "ru"): across(b, "vw", "ru", 0.7),
        ("qq", "ru"): [out(b["qq"], "bottom"), (out(b["qq"], "bottom")[0], W_FOOT), (into(b["ru"], "bottom")[0], W_FOOT), into(b["ru"], "bottom")],
    }


# Phones: eight rows, top to bottom, two cards a row. The stages stand down the left with the audit
# between the two that cite it and the pipeline can't reach past it; General_Research's citations
# run down the left edge, on to spacesheet under the last row, and what economicspace sends on down
# the right.
PH, P_ROW, P_TOP = 118, 168, 24
P_LEFT, P_RIGHT = (36, 304), (398, 322)
TALL = {key: (*side[:1], P_TOP + r * P_ROW, side[1], PH) for side, column in (
    (P_LEFT, ("gr", "ac", "sr", "sm", "sv", "sc", "qq", "sb")), (P_RIGHT, ("paper", "abg", "targets", "es", "ql", "vw", "ru", "ss")))
        for r, key in enumerate(column)}
TALL["ql"] = (*TALL["ql"][:2], P_RIGHT[1] - LANE, PH)
P_FOOT = TALL["ss"][1] + PH + 25      # General_Research's line under the last row


def tall_paths(b):
    edge, near, far, right = 12, 356, 374, 747
    y = lambda key, side, f: out(b[key], side, f)[1]
    foot, under = b["sc"][1] + PH + 25, b["es"][1] + PH + 27       # under spacecost, and under economicspace
    start = out(b["gr"], "left")
    paths = {e: upright(b, *e) for e in (("gr", "ac"), ("sr", "ac"), ("sr", "sm"), ("sc", "sv"), ("abg", "paper"),
                                         ("es", "targets"), ("ql", "es"), ("vw", "ru"), ("ru", "ss"))}
    paths |= {("gr", key): [start, (edge, start[1]), (edge, y(key, "left", 0.5)), into(b[key], "left")] for key in ("sm", "sv", "sc")}
    paths |= {("es", key): [out(b["es"], "right", 0.6), (right, y("es", "right", 0.6)), (right, y(key, "right", 0.5)), into(b[key], "right")]
              for key in ("ss", "ru")}
    return paths | {
        ("ac", "abg"): across(b, "ac", "abg", 0.36), ("sm", "es"): across(b, "sm", "es", 0.58), ("qq", "ru"): across(b, "qq", "ru"),
        ("ac", "es"): [out(b["ac"], "right", 0.78), (far, y("ac", "right", 0.78)), (far, y("es", "left", 0.15)), into(b["es"], "left", 0.15)],
        ("sr", "es"): [out(b["sr"], "right"), (near, y("sr", "right", 0.5)), (near, y("es", "left", 0.36)), into(b["es"], "left", 0.36)],
        ("sc", "es"): [out(b["sc"], "right"), (near, y("sc", "right", 0.5)), (near, y("es", "left", 0.82)), into(b["es"], "left", 0.82)],
        ("sv", "es"): [out(b["sv"], "right"), (near, y("sv", "right", 0.5))],
        ("vw", "es"): upright(b, "vw", "es", beside_launcher(b)),
        ("gr", "es"): [start, (edge, start[1]), (edge, foot), (far, foot), (far, under), (into(b["es"], "bottom", 0.16)[0], under), into(b["es"], "bottom", 0.16)],
        ("gr", "ss"): [start, (edge, start[1]), (edge, P_FOOT), (into(b["ss"], "bottom")[0], P_FOOT), into(b["ss"], "bottom")],
    }


WIDE_SIZES, TALL_SIZES = (21, 17), (24, 22)     # a card's title and lines
# Under it all: one line on the desktop, two on phones.
WIDE_LEGEND = [(x, W_FOOT + 38) for x in (80, 372, 590, 846)]
TALL_LEGEND = [(x, P_FOOT + 42 + 34 * line) for line in range(2) for x in (P_LEFT[0] + 6, P_RIGHT[0] + 2)]


def render(w, h, seed, boxes, paths, sizes, legend_at):
    parts = [background(w, h, seed), f'<g font-family="{FONT}">']
    parts += [arrow(elbow(points), e in CITES, e not in BRANCHES) for e, points in paths.items()]
    parts += [card(key, boxes[key], *sizes) for key in NODES]
    parts += [legend(legend_at, sizes[1] - 1), "</g>\n</svg>\n"]
    runs = [(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            for points in paths.values() for (x0, y0), (x1, y1) in zip(points, points[1:])]
    runs += [(x, y - sizes[1], x + 36, y) for x, y in legend_at]
    return panel.keep_clear("\n".join(parts), also=runs)


def files():
    return {
        "pipeline.svg": render(1200, W_FOOT + 62, 7, WIDE, wide_paths(WIDE), WIDE_SIZES, WIDE_LEGEND),
        "pipeline-compact.svg": render(760, P_FOOT + 102, 8, TALL, tall_paths(TALL), TALL_SIZES, TALL_LEGEND),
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
