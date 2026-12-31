"""Tests for the parts of the tools that read other people's formats or write the README's
text: the economicspace and JPL readers, the commit-subject cleaner, the heading-anchor
rule, the break-even verdict, the paper's crossover fits and what the chart says of them, the Mars project's landform scores and what the chart says of them, the sources by domain and tier, spacevalue's prices and what the value chart says of them, spacecost's launch prices and what the launch chart says of them, the flyby sizes and alt text, the freshness and dated-phrase checks, where the
sparklines end, the repo diagram's arrows, marks and labels that must not cover each other, and the shared panel frame. One small sample per rule, with what it
should give. Offline; CI runs it on every push (.github/workflows/check.yml).

    python tools/test_tools.py
"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.stdout.reconfigure(encoding="utf-8")   # the sizes print an en dash


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fails = 0


def eq(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: got {got!r}, want {want!r}")


def stops(name, f, *args):
    """f(*args) must stop with an error (sys.exit), as the readers do on a format they don't know."""
    global fails
    try:
        f(*args)
    except SystemExit:
        print(f"ok   {name}: stops")
        return
    fails += 1
    print(f"FAIL {name}: went on")


# economicspace's destinations table (refresh_counts.py).
rc = load("refresh_counts")
TABLE = """#### Every destination at this release: Mars surface is now the best case

Some words.

| destination | cost / revenue | winner | median body |
|---|---|---|---|
| **`mars_surface`** | **1.0914x** | 2015 DS (X), Falcon Heavy (expendable) on iodine, aerocaptured, 2 missions | **2.0246x** |
| `lunar_surface` | 2.9353x‡ | 2005 QP87 (X), Falcon Heavy (expendable) on iodine | 8.2537x |
| `mars_orbit` | 4.5908x | 350751 (B), New Glenn on iodine | 13.9410x |
| `cislunar` | 4.8379x | 2018 DT (M), above | 20.9073x |
| `earth_surface` | 6,154.06x† | 2018 DT (M), Falcon Heavy (expendable) on iodine | 24,301.21x |

† A footnote.
"""
rows = rc.destinations(TABLE)
eq("table rows", len(rows), 5)
eq("bold and code marks dropped", rows[0]["dest"], "mars_surface")
eq("bold number", rows[0]["best"], 1.0914)
eq("footnote sign and thousands", rows[4]["best"], 6154.06)
eq("winner without the vehicle", rows[0]["winner"], "2015 DS (X)")
eq("numbered asteroid", rows[2]["winner"], "350751 (B)")
eq("'above' for a vehicle", rows[3]["winner"], "2018 DT (M)")
stops("heading renamed", rc.destinations, TABLE.replace("#### Every destination at this release", "#### Destinations"))
stops("column dropped", rc.destinations, TABLE.replace("| destination | cost / revenue | winner | median body |",
                                                       "| destination | cost / revenue | median body |"))
stops("winner without a class", rc.destinations, TABLE.replace("2015 DS (X), Falcon", "2015 DS, Falcon"))
stops("too few rows", rc.destinations, "\n".join(l for l in TABLE.splitlines() if "x |" not in l or "mars_surface" in l))

# The catalog's size, written the same way everywhere (refresh_counts.py).
eq("millions rounds", rc.millions(1575889), "1.58")
eq("millions keeps two places", rc.millions(1568878), "1.57")
PROSE = ('<img src="docs/stats/catalog.svg" width="23.5%" alt="1.57M asteroids cataloged (AsteroidCatalog)"> '
         "I built a catalog of about 1.57 million of them. About 1.57 million asteroids from JPL SBDB, "
         'alt="602 research sources (General_Research)" alt="253 agent skills (Hermes_Skills)" '
         "My library of 253 agent skills in 23 categories "
         'alt="161,659 classified asteroids analyzed (asteroid-belt-gradient)" using 161,659 classified asteroids from AsteroidCatalog')
COUNTS = {"sources": 605, "skills": 253, "skill_categories": 23, "catalog_rows": 1575889, "belt": {"classified": 162004}}
out = rc.update_readme(PROSE, COUNTS)
eq("catalog size rewritten in three places", out.count("1.58"), 3)
eq("nothing left at the old size", "1.57" in out, False)
eq("belt sample rewritten in both places", (out.count("162,004"), "161,659" in out), (2, False))
stops("a sentence gone missing", rc.update_readme, PROSE.replace("I built a catalog", "I made a catalog"), COUNTS)

# JPL's close-approach answers (refresh_flybys.py).
rf = load("refresh_flybys")
ANSWER = {"count": "1", "fields": ["des", "orbit_id", "jd", "cd", "dist", "dist_min", "dist_max", "v_rel", "v_inf",
                                   "t_sigma_f", "h", "diameter", "diameter_sigma"],
          "data": [["2026 TB94", "3", "2461340.5", "2026-Oct-27 01:10", "0.0130929688951845", "0.0129", "0.0132",
                    "11.6119243205877", "11.59", "00:03", "25.616", None, None]]}
got = rf.rows_from(ANSWER)
eq("approach read", (got[0]["des"], got[0]["time"], round(got[0]["dist_au"], 6), round(got[0]["v_kms"], 2), got[0]["h"]),
   ("2026 TB94", "2026-Oct-27 01:10", 0.013093, 11.61, 25.616))
eq("no diameter", got[0]["diameter_km"], None)
eq("quiet week", rf.rows_from({"signature": {}, "count": 0}), [])
stops("field missing", rf.rows_from, ANSWER | {"fields": [f for f in ANSWER["fields"] if f != "v_rel"]})

# Flyby sizes (flybys.py): H at albedos 0.25 to 0.05, or a measured diameter.
fb = load("flybys")
lo, hi = fb.size_m({"h": 25.616, "diameter_km": None})
eq("size from H", (round(lo), round(hi)), (20, 45))
eq("size text", fb.size_text({"h": 25.616, "diameter_km": None}), "20–45 m")
eq("measured diameter", fb.size_text({"h": 18.0, "diameter_km": 1.2}), "1.2 km")
eq("no H", fb.size_text({"h": None, "diameter_km": None}), "size unknown")

# The flyby chart's alt text says what the chart does, including the rows it leaves off.
ROW = {"des": "2026 TB94", "time": "2026-Oct-27 01:10", "dist_au": 0.0130929688951845, "v_kms": 11.6119243205877,
       "h": 25.616, "diameter_km": None}
eq("alt names a row", "2026 TB94, 5.1 lunar distances on Tue 27 Oct, 20–45 m, 11.6 km/s." in fb.alt_text([ROW]), True)
eq("alt counts the rows left off", fb.alt_text([ROW] * (fb.MAX_ROWS + 2)).endswith("; and 2 more farther out."), True)
eq("alt leaves nothing off", "farther out" in fb.alt_text([ROW] * fb.MAX_ROWS), False)
eq("alt for a quiet week", fb.alt_text([]).endswith("none this week."), True)

# The week's dates give the year once, or both when it crosses New Year.
kept = fb.FROM, fb.TO
for first, last, words in (("2026-12-07", "2026-12-14", "7–13 Dec 2026"), ("2026-11-30", "2026-12-07", "30 Nov – 6 Dec 2026"),
                           ("2026-12-28", "2027-01-04", "28 Dec 2026 – 3 Jan 2027")):
    fb.FROM, fb.TO = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    eq("the week's dates", fb.span(), words)
fb.FROM, fb.TO = kept

# "Moon" stands at three o'clock beside its ring, and moves if an asteroid is there.
clear = fb.moon_spot(0, 0, 60, 16, [(0, 150, 8)])
eq("Moon at three o'clock", (clear[0], clear[2]), (64, "start"))
eq("Moon makes way for an asteroid", fb.moon_spot(0, 0, 60, 16, [(80, 0, 6)])[2], "end")
eq("Moon makes way on both sides", fb.moon_spot(0, 0, 60, 16, [(80, 0, 6), (-80, 0, 6)])[1] > 30, True)

# A dot's number goes on its clockwise side, and where a dot or number is there already, elsewhere.
eq("a number clockwise of its dot", [round(v) for v in fb.number_spot(100, 0, 8, 0, 20, [], [])], [100, 19])
crowded = fb.number_spot(100, 0, 8, 0, 20, [(100, 19, 8)], [])
eq("a number clear of the next dot", (round(crowded[0]), round(crowded[1])), (100, -19))

# The break-even verdict (breakeven.py) follows the numbers, so the chart, its alt text and
# the README's sentence can't say none breaks even once one does.
be = load("breakeven")
NONE = [{"dest": "mars_surface", "best": 1.09}, {"dest": "leo", "best": 17.0}]
ONE = [{"dest": "leo", "best": 17.0}, {"dest": "mars_surface", "best": 0.92}]
TWO = ONE + [{"dest": "lunar_surface", "best": 0.98}]
eq("none yet", (be.verdict(NONE), be.clause(NONE)), ("No destination breaks even yet.", "none does yet"))
eq("one pays", (be.verdict(ONE), be.short_verdict(ONE), be.clause(ONE)),
   ("The best mission to the surface of Mars breaks even.", "1 destination breaks even.",
    "the best mission to the surface of Mars does"))
eq("two pay, best first", (be.verdict(TWO), be.short_verdict(TWO)),
   ("The best missions to the surface of Mars and the Moon's surface break even.", "2 destinations break even."))
profile = (TOOLS.parent / "README.md").read_text(encoding="utf-8")
eq("README sentence follows", "pays for itself; none does yet." in be.update_readme(profile), True)
eq("every ratio is on the axis", all(be.LO <= r[k] <= be.HI for r in be.ROWS for k in ("best", "median")), True)
stops("README sentence gone", be.update_readme, profile.replace("Left of the dashed line", "Left of the line"))

# The paper's crossover fits (refresh_counts.py) and what the chart says of them (crossover.py),
# so a rerun that moves the turn past the snow line, or narrows it, can't leave the old words.
FIT = lambda a50, width: {"a50": a50, "a50_lo": a50 - 0.02, "a50_hi": a50 + 0.02, "width_10_90": width, "n": 300.0}
SUMMARY = json.dumps({"catalog": {"taxonomy_tier": 161659, "release": "data-2026-09-29c"}, "snow_line_au": 2.674, "crossover": {"raw": FIT(2.8407, 1.7168), "collapsed, D≥53 km": FIT(2.4724, 1.3763)}})
eq("fits read", rc.crossovers(SUMMARY),
   {"classified": 161659, "release": "data-2026-09-29c", "snow_line_au": 2.674, "crossover": [
       {"sample": "raw", "a50": 2.8407, "lo": 2.8207, "hi": 2.8607, "width": 1.7168, "n": 300},
       {"sample": "collapsed, D≥53 km", "a50": 2.4724, "lo": 2.4524, "hi": 2.4924, "width": 1.3763, "n": 300}]})
stops("fits gone", rc.crossovers, json.dumps({"snow_line_au": 2.674}))
stops("no pinned release", rc.crossovers, SUMMARY.replace(', "release": "data-2026-09-29c"', ""))
stops("pin not a data- release", rc.crossovers, SUMMARY.replace("data-2026-09-29c", "v1.8.1"))
stops("raw not first", rc.crossovers, json.dumps({"snow_line_au": 2.674, "crossover": {"x": FIT(2.4, 1.4), "raw": FIT(2.8, 1.7)}}))
stops("fit off the belt", rc.crossovers, json.dumps({"snow_line_au": 2.674, "crossover": {"raw": FIT(2.8, 1.7), "y": FIT(7.0, 1.4)}}))
co = load("crossover")
fits = lambda *pairs: [{"a50": a, "width": w} for a, w in pairs]
eq("inside and wider", co.finding(fits((2.4603, 1.3937), (2.4068, 1.4859)), 2.674),
   "Corrected, the turn sits at 2.41–2.46 au, inside the snow line at 2.67 au, and takes 1.4–1.5 au to go "
   "from 10% to 90% C-types, wider than the belt itself.")
eq("beyond and narrower", (co.where(fits((2.8, 0.5)), 2.674), co.wide(fits((2.8, 0.5)))), ("beyond", "narrower than the belt"))
eq("across, one width", (co.where(fits((2.6, 1.2), (2.7, 1.2)), 2.674), co.span([1.21, 1.24], 1)), ("across", "1.2"))
eq("README sentence follows", co.finding(co.CORRECTED, co.SNOW) in co.update_readme(profile), True)
stops("README sentence gone", co.update_readme, profile.replace("Corrected, the turn sits", "Corrected, it sits"))

# What AsteroidCatalog's latest release is built from (refresh_counts.py) and what the
# chart says of it (surveys.py), so a new release can't leave the old counts in the prose.
def MANIFEST(**over):
    return json.dumps({"release_tag": "data-2026-11-13", "rows": 1580325, "measured_diameters": 149718, "rejected_rows": 275,
                       "sources": {"JPL SBDB": 1580325, "SsODNet": 1563656, "NEOWISE": 143015, "MP3C": 1335052}} | over)
built = rc.surveys(MANIFEST())
eq("manifest read", (built["release"], built["rows"], built["sources"][2]), ("data-2026-11-13", 1580325, {"name": "NEOWISE", "bodies": 143015}))
stops("too few rows", rc.surveys, MANIFEST(rows=900_000, sources={"JPL SBDB": 900_000, "MP3C": 1}))
stops("a source above the catalog", rc.surveys, MANIFEST(sources={"JPL SBDB": 1580325, "MP3C": 1580326}))
stops("no sources", rc.surveys, MANIFEST(sources={}))
stops("not a data release", rc.surveys, MANIFEST(release_tag="v0.13.2"))
stops("measured count gone", rc.surveys, json.dumps({k: v for k, v in json.loads(MANIFEST()).items() if k != "measured_diameters"}))
sv = load("surveys")
eq("catalog sentence", sv.sentence(built),
   "The bodies each survey supplies to AsteroidCatalog's latest release, data-2026-11-13, out of its 1,580,325 "
   "asteroids. JPL SBDB knows every one of them; NEOWISE, the fewest, 143,015. Only 149,718 (9.5%) have a measured "
   "diameter; the rest are estimated from brightness and an assumed albedo.")
eq("no source knows them all", " JPL SBDB knows 1,500,000 of them; MP3C, the fewest, 2. Only "
   in sv.sentence(rc.surveys(MANIFEST(sources={"JPL SBDB": 1500000, "MP3C": 2}))), True)
eq("short counts", [sv.short(n) for n in (1580325, 143015, 999)], ["1.58M", "143k", "999"])
eq("shares", [sv.pct(n, 1580325) for n in (1580325, 1580324, 149718)], ["100%", ">99.9%", "9.5%"])
eq("README sentence follows", sv.sentence(sv.CATALOG) in sv.update_readme(profile), True)
stops("README sentence gone", sv.update_readme, profile.replace("**What the catalog is built from.**", "**What it's built from.**"))

# What the catalog knows (catalog_profile.json, counted by hand) and what the coverage
# chart says of it (coverage.py).
cv = load("coverage")
PROP = lambda measured, estimated=None: {"measured": measured, "estimated": estimated, "providers": {}}
KNOWN = {"release": "data-2026-11-13", "rows": 1000, "properties": {
    "orbit": PROP(1000), "diameter": PROP(95, 905), "rotation": PROP(30), "mass": PROP(2, 998)}}
eq("coverage sentence", cv.sentence(KNOWN),
   "How many of the 1,000 asteroids in AsteroidCatalog's data-2026-11-13 have each property from a survey (filled), "
   "and how many more the catalog estimates it for (hollow), on a log scale. Every one has an orbit; 95 (9.5%) a "
   "measured diameter, 30 a rotation period and 2 a measured mass, so nearly every mass in it is an estimate from "
   "size and taxonomy.")
eq("not every orbit", cv.sentence({**KNOWN, "properties": {**KNOWN["properties"], "orbit": PROP(999)}}).split(". ")[1][:22],
   "999 has an orbit; 95 (")
eq("coverage shares", [cv.pct(n, 1580325) for n in (1580325, 1580319, 149718, 524)], ["100%", ">99.9%", "9.5%", "0.033%"])
eq("an unnamed property is named from its key", cv.name("spin_axis"), "Spin axis")
eq("README sentence follows", cv.sentence(cv.PROFILE) in cv.update_readme(profile), True)
stops("README sentence gone", cv.update_readme, profile.replace("**What the catalog knows.**", "**What it knows.**"))

# The Mars project's landform scores (refresh_counts.py) and what the chart says of them
# (landforms.py), so a rescored map can't leave the old words, and a score file that grows
# a second held-out map, or scores the two on different polygons, stops the refresh.
CLS = lambda share, f1: {"label_share": share, "f1": f1}
def SCORES(per_class, polygons=237, key="landforms_v3_200m_on_v2_labels.json", accuracy=0.8762):
    other = {"polygons": 1652, "accuracy": 0.5, "kappa": 0.4, "one_class_everywhere": 0.306, "per_class": per_class}
    return json.dumps({"maps": {"landforms_v3_200m.json": other, "landforms_v2_200m_on_v3_labels.json": other,
                                key: {"polygons": polygons, "accuracy": accuracy, "kappa": 0.8435,
                                      "one_class_everywhere": 0.295, "per_class": per_class}}})
UNET_CLS = {"Crater": CLS(0.6, 0.9164), "apron": CLS(0.399, 0.929), "lava tube": CLS(0.001, 0.1476), "Normal Ground": CLS(0, 0.96)}
SVM_CLS = {"Crater": CLS(0.6, 0.2943), "apron": CLS(0.399, 0.0693), "lava tube": CLS(0.001, 0.0019), "Normal Ground": CLS(0, 0.96)}
mars = rc.landforms(SCORES(UNET_CLS), SCORES(SVM_CLS, accuracy=0.3907))
eq("Mars scores read", (mars["polygons"], mars["one_class"], mars["models"]["svm"]["accuracy"], mars["classes"][1]),
   (237, 0.295, 0.3907, {"name": "apron", "share": 0.399, "unet": 0.929, "svm": 0.0693}))
stops("no held-out map", rc.landforms, SCORES(UNET_CLS, key="landforms_v3_200m_on_v4_labels.json"), SCORES(SVM_CLS))
stops("different polygons", rc.landforms, SCORES(UNET_CLS), SCORES(SVM_CLS, polygons=236))
stops("different classes", rc.landforms, SCORES(UNET_CLS), SCORES({("Apron" if k == "apron" else k): v for k, v in SVM_CLS.items()}))
stops("shares don't add up", rc.landforms, *(SCORES({**c, "Crater": CLS(0.3, 0.5)}) for c in (UNET_CLS, SVM_CLS)))
stops("score out of range", rc.landforms, SCORES({**UNET_CLS, "apron": CLS(0.399, 92.9)}), SCORES(SVM_CLS))
stops("not JSON", rc.landforms, "<html>", SCORES(SVM_CLS))
lf = load("landforms")
eq("Mars sentence", lf.finding(mars),
   "Each landform's F1 on the 237 held-out polygons, out of 100: how much of it a map finds, balanced against how "
   "much of what the map calls it really is. The U-Net (filled) beats the SVM (open) on three of the four. The widest "
   "gap is apron, 40% of the held-out area, at 93 against 7; the U-Net's weakest, lava tube at 15, covers 0.1% of it.")
eq("a tie as printed isn't a lead", lf.leads([{"unet": 0.851, "svm": 0.849}, {"unet": 0.9, "svm": 0.2}]), "one of the two")
eq("class names capitalised, the rest kept", [lf.name({"name": n}) for n in ("steep/windy hills", "Normal Ground")],
   ["Steep/windy hills", "Normal Ground"])
eq("README sentence follows", lf.finding(lf.MARS) in lf.update_readme(profile), True)
stops("README sentence gone", lf.update_readme, profile.replace("**How the maps score.**", "**How they score.**"))

# General_Research's sources by domain and tier (refresh_counts.py) and what the README
# says of them (sources.py), so a registry that grows a domain or shifts its tiers can't
# leave the old words.
ROW = lambda d, t: {"id": "x", "domain_dir": d, "tier": t}
REGISTRY = [ROW(f"{k:02}_d{k}", "T1") for k in range(1, 10)] + [ROW("04_launch_economics", t) for t in ("T4", "T4", "T2")]
eq("sources by domain", rc.research(REGISTRY)[3], {"domain": "04_d4", "tiers": [1, 0, 0, 0]})
eq("domain order kept", rc.research(REGISTRY)[-1], {"domain": "04_launch_economics", "tiers": [0, 1, 0, 2]})
stops("unknown tier", rc.research, REGISTRY + [ROW("01_d1", "T5")])
stops("no domain", rc.research, REGISTRY + [ROW("", "T1")])
stops("too few domains", rc.research, REGISTRY[:3])
so = load("sources")
eq("folder name", so.label("31_inspace_refuelling_depots"), "In-space refuelling depots")
eq("named domain", so.label("03_dv_propulsion"), "Δv and propulsion")
eq("sentence", so.sentence(rc.research(REGISTRY)), "83% are T1 or T2. The biggest, launch economics with 3, is mostly grey sources (2).")
eq("largely, capitals kept", so.biggest([{"domain": "08_nea_accessibility_oracles", "tiers": [2, 2, 1, 0]}]),
   "The biggest, NEA accessibility with 5, is largely journal papers (2).")
eq("README sentence follows", so.sentence(so.ROWS) in so.update_readme(profile), True)
stops("README sentence gone", so.update_readme, profile.replace("**What it rests on.** The", "**What it rests on.** All"))

# spacevalue's price tables (refresh_counts.py) and what the README says of them (value.py),
# so a price release that moves water past platinum somewhere, or makes platinum worth
# something on Mars, can't leave the old words.
def earth(basis="reference", **prices):
    return "name,price_usd_per_kg,price_basis\nrhodium,302217,reference\n" + "".join(f"{m},{p},{basis}\n" for m, p in prices.items())
def space(water, iron, platinum, platinum_route="shipped to Earth"):
    return ("name,price_usd_per_kg,price_basis,value_route\n" + f"water,{water},derived-in-space,used in space\n"
            f"iron,{iron},derived-in-space,used in space\nplatinum,{platinum},derived-in-space,{platinum_route}\n")
PLACES = ["earth_surface", "leo", "lunar_surface", "mars_orbit", "mars_surface"]
MANIFEST = json.dumps({"destinations": PLACES})
TABLES = {"earth_surface": earth(water=0.001, iron=0.319, platinum=55087.08995), "leo": space(2351.96, 1558.4, 29717.1),
          "lunar_surface": space(28733.1, 21472.0, 11556.5), "mars_orbit": space(8951.1, 6177.5, 25264.2),
          "mars_surface": space(46373.72151, 74292.7, 0.0)}
read = rc.prices("prices-2026-11-20", MANIFEST, TABLES)
eq("prices read, to six figures", read["rows"][4], {"dest": "mars_surface", "prices": {"water": 46373.7, "iron": 74292.7, "platinum": 0.0},
                                                    "routes": {"water": "used", "iron": "used", "platinum": "shipped"}})
eq("Earth's are sold there", (read["release"], read["rows"][0]["routes"]),
   ("prices-2026-11-20", {"water": "sold", "iron": "sold", "platinum": "sold"}))
stops("material gone", rc.prices, "t", MANIFEST, {**TABLES, "leo": space(1, 1, 1).replace("platinum", "palladium")})
stops("Earth not first", rc.prices, "t", json.dumps({"destinations": PLACES[1:] + PLACES[:1]}), TABLES)
stops("too few places", rc.prices, "t", json.dumps({"destinations": PLACES[:3]}), TABLES)
stops("unpriced on Earth", rc.prices, "t", MANIFEST, {**TABLES, "earth_surface": earth("unpriced", water=0.001, iron=0, platinum=55087)})
stops("unknown route", rc.prices, "t", MANIFEST, {**TABLES, "leo": space(2351.96, 1558.4, 29717.1, "sold at the depot")})
stops("negative price", rc.prices, "t", MANIFEST, {**TABLES, "leo": space(2351.96, -1, 29717.1)})
# A day's corrected release adds a letter to its date, and is the newer one.
eq("a day's later release wins", rc.newest_prices(["prices-2026-11-20", "prices-2026-12-02c", "v0.10.1", "prices-2026-12-02", "prices-2026-12-02b"]),
   "prices-2026-12-02c")
eq("a later day wins", rc.newest_prices(["prices-2026-12-02c", "prices-2026-12-09"]), "prices-2026-12-09")
eq("no price release", rc.newest_prices(["v0.10.1", "prices-draft"]), None)
va = load("value")
# Marks too close to sit side by side step off the row's line, clear of each other.
apart = lambda xs, off, a, b: ((xs[a] - xs[b]) ** 2 + (off[a] - off[b]) ** 2) ** 0.5
eq("marks well apart stay on the line", va.stagger({"a": 0, "b": 40, "c": 90}, 10), {"a": 0, "b": 0, "c": 0})
XS = {"iron": 100, "water": 107, "platinum": 300}
off = va.stagger(XS, 10)
eq("two close marks part", (round(apart(XS, off, "iron", "water"), 6), off["platinum"]), (20, 0))
XS = {"iron": 100, "water": 107, "platinum": 119}
off = va.stagger(XS, 10)
eq("a third goes back up", (off["iron"] < 0 < off["water"], off["iron"] == off["platinum"]), (True, True))
off = va.stagger({"iron": 100, "water": 103, "platinum": 106}, 10)
eq("three in one place, one on each line", (off["iron"], off["water"], off["platinum"]), (-12, 0, 12))
priced = lambda *rows: [{"dest": d, "prices": {"water": w, "platinum": p}} for d, w, p in rows]
eq("water over platinum, platinum worth nothing", va.finding(priced(("earth_surface", 0.001, 55087), ("lunar_surface", 28733, 11556),
                                                                    ("mars_surface", 46374, 0))),
   "Water is worth more than platinum on the Moon's surface and on the surface of Mars; on the surface of Mars, "
   "platinum is worth nothing, since the trip home costs more than it sells for.")
eq("the same places named once", va.finding(priced(("earth_surface", 0.001, 55087), ("lunar_surface", 28733, 0),
                                                   ("mars_surface", 46374, 0))),
   "Water is worth more than platinum on the Moon's surface and on the surface of Mars, where "
   "platinum is worth nothing, since the trip home costs more than it sells for.")
eq("platinum everywhere", va.finding(priced(("earth_surface", 0.001, 55087), ("leo", 2352, 29717))),
   "Platinum is worth more than water everywhere.")
eq("prices as read", [va.usd(x) for x in (0, 0.001, 0.319, 15.44, 2351.96, 46373.7)],
   ["$0", "$0.001", "$0.32", "$15.4", "$2,352", "$46,374"])
eq("README sentence follows", va.finding(va.ROWS) in va.update_readme(profile), True)
stops("README sentence gone", va.update_readme, profile.replace("Water is worth more than platinum", "Water outsells platinum"))

# spacecost's launch table (refresh_counts.py) and what the README says of it (launch.py), so
# a new rocket that undercuts the cheapest, or a sanction lifted, can't leave the old words.
COLUMNS = "name,status,availability,reusability,price_basis,country,usd_per_kg_to_leo,usd_per_kg_to_leo_low,usd_per_kg_to_leo_high,payload_leo_kg\n"
def rocket(name, price, low, high, status="operational", availability="open", reusability="expendable", payload=10000):
    return f"{name},{status},{availability},{reusability},estimate,USA,{price},{low},{high},{payload}\n"
PYPROJECT = '[project]\nname = "spacecost"\nversion = "0.19.0"\n'
FLEET = COLUMNS + "".join(rocket(*r) for r in (
    ("Electron", 27100, 23667, 31000, "operational", "open", "expendable", 300),
    ("New Glenn", 1922, 1511, 2444, "operational", "open", "first_stage", 45000),
    ("Starship", 200, 100, 400, "development"),
    ("Proton-M", 2955, 2826, 3095, "operational", "sold_out"),
    ("Long March 2C", 7688, 6494, 9091, "operational", "restricted"),
    ("Falcon 9 (reusable)", 4253, 4229, 4253, "operational", "open", "first_stage"),
    ("Vega C", 20044, 16444, 24444), ("PSLV-XL", 5868, 4211, 8158)))
read = rc.launches(FLEET, PYPROJECT)
eq("bookable, cheapest first", [r["name"] for r in read["rows"]], ["New Glenn", "Falcon 9 (reusable)", "PSLV-XL", "Vega C", "Electron"])
eq("a row as kept", read["rows"][0], {"name": "New Glenn", "country": "USA", "reusable": True, "basis": "estimate",
                                      "usd_per_kg": 1922, "low": 1511, "high": 2444, "payload_kg": 45000})
eq("the rest counted, cheapest kept", (read["version"], read["closed"], read["cheapest_closed"]),
   ("0.19.0", {"government_only": 0, "sold_out": 1, "restricted": 1}, {"name": "Proton-M", "usd_per_kg": 2955, "availability": "sold_out"}))
stops("price outside its range", rc.launches, FLEET + rocket("Alpha", 15728, 16000, 17087), PYPROJECT)
stops("unknown availability", rc.launches, FLEET + rocket("Alpha", 15728, 14563, 17087, availability="lottery"), PYPROJECT)
stops("unknown reusability", rc.launches, FLEET + rocket("Alpha", 15728, 14563, 17087, reusability="sometimes"), PYPROJECT)
stops("too few to book", rc.launches, COLUMNS + rocket("Electron", 27100, 23667, 31000), PYPROJECT)
stops("no version", rc.launches, FLEET, "[project]\n")
la = load("launch")
eq("cheapest, dearest, the rest", la.finding(read["rows"], read["closed"], read["cheapest_closed"]),
   "New Glenn is the cheapest at $1,922, on a 45 t payload; Electron, the dearest, costs 14 times as much for its 300 kg. "
   "2 more operational rockets can't be booked: 1 is sold out and 1 is export-restricted. "
   "The cheapest of those, Proton-M at $2,955, still costs more than New Glenn.")
eq("one you can't book undercuts them", la.finding(read["rows"], {"restricted": 1}, {"name": "Zhuque-3", "usd_per_kg": 1500,
                                                                                     "availability": "restricted"}).split(". ")[-1],
   "The cheapest of those, Zhuque-3 at $1,500, undercuts every rocket you can book.")
eq("all bookable", la.finding(read["rows"], {"restricted": 0}, None).endswith("for its 300 kg."), True)
eq("payloads and ratios as read", ([la.mass(kg) for kg in (300, 1030, 17400, 45000)], la.times(2.36), la.times(14.1)),
   (["300 kg", "1.03 t", "17.4 t", "45 t"], "2.4 times", "14 times"))
eq("README paragraph follows", la.finding(la.ROWS, la.CLOSED, la.CHEAPEST_CLOSED) in la.update_readme(profile), True)
stops("README paragraph gone", la.update_readme, profile.replace("**What it costs to get there.**", "**Getting there.**"))

# Commit subjects for the latest-commits list (activity.py).
ac = load("activity")
eq("bookkeeping dropped", ac.subject("The final started: the drive merged (KB §69, §69.1) (#2)"),
   "The final started: the drive merged")
eq("markdown escaped", ac.subject("keeps elements_to_state and [x] *y*"), r"keeps elements\_to\_state and \[x\] \*y\*")
eq("html escaped", ac.subject("a <b> & c"), "a &lt;b&gt; &amp; c")
eq("cut at a word", ac.subject("word " * 30, limit=20), "word word word word…")

# The latest commits go by the moment, whatever their time zones, so a day's commits aren't
# ordered by their repos' names; a private repo, whose times aren't kept, gives way on a shared day.
commit = lambda sha, at: [sha, at, f"work {sha}"]
kept = ac.ACTIVITY["repos"]
ac.ACTIVITY["repos"] = {
    "zeta": {"last": "2026-12-25", "last_at": "2026-12-25T15:00:00+00:00", "recent": [commit("z1", "2026-12-25T10:00:00-05:00")]},
    "alpha": {"last": "2026-12-25", "last_at": "2026-12-26T01:00:00+00:00",
              "recent": [commit("a3", "2026-12-25T20:00:00-05:00"), commit("a2", "2026-12-25T16:00:00+00:00"), commit("a1", "2026-12-25T15:30:00+00:00")]},
    "secret": {"last": "2026-12-25"}}
eq("latest commits by the moment, two a repo", [line.split("/commit/")[1][:2] for line in ac.latest_list().splitlines()], ["a3", "a2", "z1"])
eq("dated by the author's clock", ac.latest_list().startswith("- 25 Dec · "), True)
eq("the latest repo by the moment", ac.latest_repo(ac.ACTIVITY["repos"]), "alpha")
eq("a later day wins without a moment", ac.latest_repo(ac.ACTIVITY["repos"] | {"secret": {"last": "2026-12-26"}}), "secret")
ac.ACTIVITY["repos"] = kept

# Badges (badges.py): shields' error badges, which it serves as a 200, are never committed.
bd = load("badges")
def badge(label):
    return f'<svg xmlns="http://www.w3.org/2000/svg" aria-label="{label}"></svg>'
eq("a version", bd.problem_with("release-x", badge("release: v0.14.0")), None)
eq("a dated tag", bd.problem_with("release-x", badge("release: prices-2026-10-26")), None)
eq("a plain badge", bd.problem_with("python", badge("Python")), None)
eq("no release", bd.problem_with("release-x", badge("release: no releases or repo not found")) is None, False)
eq("rate limited", bd.problem_with("release-x", badge("release: rate limited by upstream service")) is None, False)
eq("one-word error", bd.problem_with("release-x", badge("release: inaccessible")) is None, False)
eq("not SVG", bd.problem_with("python", "<html></html>") is None, False)
eq("not XML", bd.problem_with("python", "Bad Gateway") is None, False)

# shields' servers keep a bad answer for five minutes under the address it was asked for, so a
# bad badge is asked for again under another address; one that stays bad still stops the refresh.
def shields(*answers):
    """A fetch that gives each of answers in turn, then the last again, noting each address."""
    asked = []

    def fetch(url):
        asked.append(url)
        answer = answers[min(len(asked), len(answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer
    return fetch, asked


good, bad, waited = badge("release: v2.6.7"), badge("release: invalid"), []
for name, answers, want_asked in (("a good badge is asked for once", (good,), 1),
                                  ("a bad answer is asked again", (bad, good), 2),
                                  ("so is no answer", (TimeoutError("timed out"), good), 2)):
    fetch, asked = shields(*answers)
    eq(name, (bd.drawn_badge("release-x", "https://s/x?a=1", fetch, waited.append) == good, len(asked), len(set(asked))),
       (True, want_asked, want_asked))
eq("each after a wait", len(waited), 2)
stops("a badge that stays bad", bd.drawn_badge, "release-x", "https://s/x?a=1", shields(bad)[0], waited.append)

# Heading anchors (check.py), checked against the anchors GitHub gave the live profile.
ck = load("check")
eq("icon heading", ck.anchor('<picture><img src="docs/icons/x.svg" alt=""></picture> Space economics'), "-space-economics")
eq("hyphen kept", ck.anchor('<picture><img src="x" alt=""></picture> Rare-disease work'), "-rare-disease-work")
eq("plain heading", ck.anchor("Image generators"), "image-generators")

# Freshness (check.py --fresh): a missed week is flagged, a normal Monday isn't.
data = json.loads((TOOLS / "counts.json").read_text(encoding="utf-8"))
oldest = min(dt.date.fromisoformat(d) for d in (data["flybys"]["from"], data["activity"]["as_of"], data["badges"]["as_of"]))
# Only the dates here: whether the catalog counts made by hand are current depends on what has
# been released since, and has its own cases below, so a new catalog release can't turn these red.
hand_counted = ck.check_catalog_counted, ck.check_belt_pinned
ck.check_catalog_counted = ck.check_belt_pinned = lambda *a, **kw: None
ck.problems.clear()
ck.check_fresh(today=oldest + dt.timedelta(days=7), readme="")
eq("a week on: fresh", ck.problems, [])
ck.problems.clear()
ck.check_fresh(today=oldest + dt.timedelta(days=15), readme="")
eq("two weeks on: all three flagged", len(ck.problems), 3)
ck.problems.clear()
ck.check_catalog_counted, ck.check_belt_pinned = hand_counted
# A dated phrase is fine through its last day and flagged the day after, unless it's gone.
dated = dict(ck.DATED)
phrase, last = "due 8 December", "2026-12-08"
ck.DATED[phrase] = last
last = dt.date.fromisoformat(last)
ck.check_fresh(today=last, readme=f"the paper, {phrase}.")
eq("dated phrase on its day", [p for p in ck.problems if phrase in p], [])
ck.problems.clear()
ck.check_fresh(today=last + dt.timedelta(days=1), readme=f"the paper, {phrase}.")
eq("dated phrase the day after", len([p for p in ck.problems if phrase in p]), 1)
ck.problems.clear()
ck.check_fresh(today=last + dt.timedelta(days=1), readme="the paper, handed in.")
eq("dated phrase rewritten", [p for p in ck.problems if "true only until" in p], [])
ck.problems.clear()
ck.DATED.clear()
ck.DATED.update(dated)
# The coverage chart, counted by hand, is flagged once the catalog has a newer release.
ck.check_catalog_counted("data-2026-11-13", counted="data-2026-11-13")
eq("coverage counts the latest release", ck.problems, [])
ck.check_catalog_counted("data-2026-12-04", counted="data-2026-11-13")
eq("a newer release flagged", ["data-2026-12-04" in p and "catalog_profile.py" in p for p in ck.problems], [True])
ck.problems.clear()
# The footer's belt, binned by hand, is flagged once the paper pins another release.
ck.check_belt_pinned("data-2026-09-29c", binned="asteroid_catalog_data-2026-09-29c")
eq("belt binned from the paper's release", ck.problems, [])
ck.check_belt_pinned("data-2026-12-01", binned="asteroid_catalog_data-2026-09-29c")
eq("a re-pinned paper flagged", ["data-2026-12-01" in p and "belt_profile.py" in p for p in ck.problems], [True])
ck.problems.clear()
ck.check_belt_pinned(None, binned="asteroid_catalog_data-2026-09-29c")
eq("an unknown pin flagged", ["refresh_counts.py" in p for p in ck.problems], [True])
ck.problems.clear()

# The one list of the profile's scripts (refresh.py): every generator is on it, so a new chart
# can't be drawn by hand once and then left out of the weekly refresh, or out of check.py.
rp = load("refresh")
SCRIPTS = {p.stem: p.read_text(encoding="utf-8") for p in TOOLS.glob("*.py")}
defining = lambda name: {stem for stem, code in SCRIPTS.items() if re.search(rf"(?m)^def {name}\(", code)}
eq("every generator is on the list", sorted(defining("files") ^ {d.script for d in rp.DRAWINGS}), [])
eq("every chart with words has the script that writes them",
   sorted(defining("update_readme") - {"loc", "refresh_counts"} ^ {d.script for d in rp.DRAWINGS if d.words}), [])
eq("those scripts exist", sorted({d.words for d in rp.DRAWINGS if d.words} - set(SCRIPTS)), [])
eq("every fetch exists", sorted({f.script for f in rp.FETCHES} - set(SCRIPTS)), [])
eq("the weekly workflow runs it", "python tools/refresh.py --public-only" in
   (TOOLS.parent / ".github/workflows/refresh-counts.yml").read_text(encoding="utf-8"), True)

# What a run does: fetch, then draw; the private repos only when asked; nothing online to redraw.
whole, public, redraw = rp.steps(), rp.steps(public_only=True), rp.steps(draw_only=True)
names = [s.script for s in whole]
eq("every fetch comes before any drawing", max(names.index(f.script) for f in rp.FETCHES) < min(names.index(s.script) for s in redraw), True)
eq("a full run reads the private repos", [s.script for s in whole if "--public-only" in s.args], [])
eq("a public one skips them", [s.script for s in public if "--public-only" in s.args], ["loc", "refresh_activity"])
eq("a redraw fetches nothing", {s.script for s in redraw} & {f.script for f in rp.FETCHES}, set())
eq("only the outside services may fail", [s.script for s in whole if s.optional], ["refresh_flybys", "badges"])

# An outside service that is down is reported and passed over; anything else that fails stops the run.
ran = []


def failing(*scripts):
    ran.clear()
    return lambda step: ran.append(step.script) or int(step.script in scripts)


def quietly(todo, call):
    with contextlib.redirect_stdout(io.StringIO()):
        return rp.run(todo, call)


eq("a run with nothing wrong", quietly(whole, failing()), [])
eq("JPL down: the rest still runs", (quietly(whole, failing("refresh_flybys")), ran), (["refresh_flybys"], names))
stops("a source repo that can't be read", quietly, whole, failing("refresh_counts"))
eq("and nothing is drawn after it", ran, ["refresh_counts"])

# Quoted figures (check.py FACTS): the README holds each phrase; a source that drops its
# figure, or can't be read, is reported.
readme = (TOOLS.parent / "README.md").read_text(encoding="utf-8")
ck.problems.clear()
ck.check_fact_phrases(readme)
eq("every quoted phrase in the README", ck.problems, [])
ck.problems.clear()
ck.check_fact_phrases(readme.replace("87.1% on fine class", "87.6% on fine class"))
eq("a reworded figure flagged", len(ck.problems), 1)
everything = " ".join(b for _, _, b in ck.FACTS)
ck.problems.clear()
ck.check_facts(fetch=lambda repo: everything)
eq("sources that still say it", ck.problems, [])
ck.problems.clear()
ck.check_facts(fetch=lambda repo: everything.replace("84.30%", "85.10%"))
eq("a source whose result changed", len(ck.problems), 1)


def unreachable(repo):
    raise OSError("no network")


ck.problems.clear()
ck.check_facts(fetch=unreachable)
eq("an unreadable source, once per repo", len(ck.problems), len({r for _, r, _ in ck.FACTS}))
ck.problems.clear()

# Sparklines (sparks.py) end at the last full week: a Monday refresh leaves the week under
# way out, and a commit made in it puts the gold dot at the line's end; a Sunday's keeps it.
sp = load("sparks")


def spark_points(as_of, weeks, first, last):
    sp.AS_OF = dt.date.fromisoformat(as_of)
    sp.FIRST = dt.date.fromisoformat(first)
    sp.N_WEEKS = (sp.monday(sp.AS_OF) - sp.FIRST).days // 7 + 1
    sp.LAST_FULL = sp.N_WEEKS - 1 if sp.AS_OF.weekday() == 6 else sp.N_WEEKS - 2
    sp.ACTIVITY = {"repos": {"r": {"first": first, "last": last, "weeks": weeks}}}
    svg = sp.spark("r")
    line = svg.split('<polyline class="draw" points="')[1].split('"')[0].split()
    dot = svg.split('<circle class="fade" cx="')[1].split('"')[0]
    heights = [float(p.split(",")[1]) for p in line]
    spark_points.shape = (heights[0] == sp.H - sp.PAD, min(heights) == sp.TOP)   # starts on the floor, room above
    return len(line), line[-1].split(",")[0] == dot


WEEKS = {"2026-10-19": 4, "2026-10-26": 6, "2026-11-02": 1}
eq("Monday: the week under way left out", spark_points("2026-11-02", WEEKS, "2026-10-19", "2026-11-02"), (2, True))
eq("Sunday: its week is full", spark_points("2026-11-08", WEEKS, "2026-10-19", "2026-11-02"), (3, True))
eq("a repo begun this week rises to it from nothing", (spark_points("2026-11-03", {"2026-11-02": 3}, "2026-11-02", "2026-11-03"), spark_points.shape),
   ((2, True), (True, True)))
eq("so does one with a single full week", (spark_points("2026-11-09", {"2026-11-02": 3, "2026-11-09": 1}, "2026-11-02", "2026-11-09"), spark_points.shape),
   ((2, True), (True, True)))

# The shared frame (panel.py): every animated class is stopped under reduced motion.
pn = load("panel")
svg = pn.background(400, 300, 1, 'a "quoted" alt', rules=pn.FADE, animated=("fade", "spin"))
eq("reduced motion stops all", "{ .tw, .fade, .spin { animation: none; } }" in svg, True)
eq("alt escaped", 'aria-label="a &quot;quoted&quot; alt"' in svg, True)
eq("one-line defs without extras", "<defs><linearGradient" in svg, True)
eq("same seed, same stars", pn.background(400, 300, 1, "x") == pn.background(400, 300, 1, "x"), True)
# No star on a word or a mark; the rest stay put. A word in a clipped group counts only as its clip.
svg = ('<circle cx="30.0" cy="20.0" r="1.0" fill="#fff" opacity="0.5"/>'
       '<circle class="tw" cx="300.0" cy="200.0" r="1.2" fill="#dbe7ff"/>'
       '<circle cx="200.0" cy="20.0" r="0.6" fill="#fff" opacity="0.5"/>'
       '<circle cx="380.0" cy="100.0" r="0.6" fill="#fff" opacity="0.5"/>'
       '<g font-size="20"><text x="20" y="25">a word</text></g>'
       '<line x1="250" y1="200" x2="350" y2="200"/>'
       '<g clip-path="url(#w)"><text x="190" y="-20" font-size="40">9</text></g>'
       '<circle cx="380" cy="104" r="1"/>')
kept = pn.keep_clear(svg)
eq("stars on a word and a line go", ('cx="30.0"' in kept, 'cx="300.0"' in kept), (False, False))
eq("a star clear of all stays", 'cx="200.0"' in kept, True)
eq("a star by a dot goes", 'cx="380.0"' in kept, False)
# A twinkling star keeps farther off, and also= covers what marks() can't see (paths).
faint, bright = '<circle cx="60.0" cy="50.0" r="1.0" fill="#fff"/>', '<circle class="tw" cx="60.0" cy="50.0" r="1.2" fill="#dbe7ff"/>'
line = '<line x1="0" y1="25" x2="100" y2="25"/>'
eq("25px off, a faint star stays and a bright one goes", (faint in pn.keep_clear(faint + line), bright in pn.keep_clear(bright + line)), (True, False))
eq("a star in an also= box goes", faint in pn.keep_clear(faint, also=[(55, 45, 65, 55)]), False)
eq("text width", (round(pn.width("iron", 100)), pn.width("", 100)), (167, 0))


def text_past_frame(svg, room=12):
    """The texts of a panel that come within room of its left or right edge, or pass it."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(svg)
    edge, found = float(root.get("width")) - room, []

    def walk(el, inherited):
        own = {**inherited, **el.attrib}
        if el.tag.endswith("}text"):
            words = "".join(el.itertext())
            wide = pn.width(words, float(own.get("font-size", 16))) * (1.08 if own.get("font-weight") == "700" else 1)
            x = float(own.get("x", 0)) - {"middle": wide / 2, "end": wide}.get(own.get("text-anchor"), 0)
            if x < room or x + wide > edge:
                found.append(words)
        for child in el:
            walk(child, {k: v for k, v in own.items() if k in ("font-size", "font-weight", "text-anchor")})
    walk(root, {})
    return found


eq("text past the frame is found", text_past_frame('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="50">'
                                                   '<text x="20" y="20">fits</text><text x="150" y="20">runs past the edge</text></svg>'),
   ["runs past the edge"])
for panel_file in sorted(TOOLS.parent.glob("docs/*.svg")):
    svg = panel_file.read_text(encoding="utf-8")
    if 'fill="url(#g)"' in svg:     # panel.py's frame: every wide panel, at both sizes
        eq(f"{panel_file.name}: text inside its frame", text_past_frame(svg), [])

# The repo diagram (pipeline.py): every repo has a card, every relation shown has its evidence,
# and at both sizes no arrow crosses another, runs under a card or stops short of one, and every
# line of text stays on its card.
pl = load("pipeline")
title_of = {key: node[0] for key, node in pl.NODES.items()}
drawn = [*pl.LINKS, *pl.CITES]
eq("each relation is drawn once", sorted(set(pl.LINKS) & set(pl.CITES)), [])
eq("every card but samebytes' has an arrow", set(pl.NODES) - {key for pair in drawn for key in pair}, {"sb"})
eq("economicspace takes all four stages", {"ac", "sv", "sc", "sm"} <= {a for a, b in pl.LINKS if b == "es"}, True)
eq("each stage says its number, and the pipeline what it is", {key: pl.ROLE.match(node[1][0])[1] for key, node in pl.NODES.items() if pl.ROLE.match(node[1][0])},
   {"ac": "Stage 1", "sv": "Stage 2", "sc": "Stage 3", "sm": "Stage 4", "es": "the pipeline"})
eq("a result feeds nothing", {pl.NODES[a][2] for a, _ in drawn}, {"repo"})
eq("the alt text says how many carry samebytes' mark", ("ten of the repos" in pl.ALT, len(pl.MARKED)), (True, 10))
eq("a card says each fact it is checked for", [words for words, *_ in pl.CARD_FACTS
                                               if not any(words in " ".join(node[1]) for node in pl.NODES.values())], [])
eq("an arrow's evidence is in one of its repos", [(a, b) for (a, b), (*_, source, _) in [*pl.LINKS.items(), *pl.CITES.items()]
                                                  if source.partition("/")[0] not in (title_of[a], title_of[b])], [])
eq("a mark's evidence is in the repo that carries it", [key for key, (source, _) in pl.MARKED.items() if source.partition("/")[0] != title_of[key]], [])
eq("the alt text names every repo", [node[0] for node in pl.NODES.values() if node[2] == "repo" and node[0] not in pl.ALT], [])


def runs(points):
    return [(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)) for (x0, y0), (x1, y1) in zip(points, points[1:])]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def crossings(boxes, paths):
    """Pairs of arrows that meet, but for those that start together or join as a branch, and
    arrows that run into a card's inside."""
    found = []
    grown = {e: [(x0 - 5, y0 - 5, x1 + 5, y1 + 5) for x0, y0, x1, y1 in runs(p)] for e, p in paths.items()}
    for i, (e, mine) in enumerate(grown.items()):
        for f, others in list(grown.items())[i + 1:]:
            # Two of a kind out of one repo may share a line; so may two into one where one is a branch.
            shared = (e[0] == f[0] and (e in pl.CITES) == (f in pl.CITES)) or (e[1] == f[1] and {e, f} & pl.BRANCHES)
            if not shared and any(overlap(a, b) for a in mine for b in others):
                found.append((e, f))
        for key, (x, y, w, h) in boxes.items():
            if any(overlap(a, (x + 3, y + 3, x + w - 3, y + h - 3)) for a in runs(paths[e])):
                found.append((e, key))
    return found


def under_marks(boxes, paths):
    """Arrows that come within 3px of samebytes' mark on a card."""
    marks = [(x + w - 22, y) for key, (x, y, w, h) in boxes.items() if key in pl.MARKED or key == "sb"]
    near = pl.MARK + 3
    return [e for e, p in paths.items() if any(overlap((x0 - 1, y0 - 1, x1 + 1, y1 + 1), (x - near, y - near, x + near, y + near))
                                               for x0, y0, x1, y1 in runs(p) for x, y in marks)]


def adrift(boxes, paths):
    """Arrows that don't leave the edge of the card they start at, or stop at that of the one
    they lead to; a branch stops on another arrow into the same card."""
    def on_edge(box, x, y, gap):
        bx, by, bw, bh = box
        across, down = bx - gap <= x <= bx + bw + gap, by - gap <= y <= by + bh + gap
        return across and down and (min(abs(x - bx), abs(x - bx - bw)) <= gap or min(abs(y - by), abs(y - by - bh)) <= gap)
    def lands(e, x, y):
        if e not in pl.BRANCHES:
            return on_edge(boxes[e[1]], x, y, pl.TIP + 0.1)
        return any(x0 <= x <= x1 and y0 <= y <= y1 for f, p in paths.items() if f != e and f[1] == e[1] for x0, y0, x1, y1 in runs(p))
    return [e for e, p in paths.items() if not (on_edge(boxes[e[0]], *p[0], 0.1) and lands(e, *p[-1]))]


# Verdana's widths over Arial's, which panel.width() knows, at the widest any line on the
# cards measured with the fonts themselves (December 2026).
VERDANA = {400: 1.19, 700: 1.32}


def misfits(boxes, sizes):
    """The lines of text that would come within 6px of their card's edge in Verdana."""
    found = []
    for key, box in boxes.items():
        for x, y, size, weight, _, words in pl.texts(key, box, *sizes):
            bold = pl.ROLE.match(words)[0] if pl.ROLE.match(words) else ""
            wide = pn.width(bold, size) * VERDANA[700] + pn.width(words[len(bold):], size) * VERDANA[weight]
            if x + wide > box[0] + box[2] - 6 or y - size * 0.75 < box[1] + 6 or y + size * 0.2 > box[1] + box[3] - 6:
                found.append((key, words))
    return found


def legend_boxes(at, size):
    """The box each line of the legend takes in Verdana, its sample with it."""
    return [(x, y - size, x + 46 + pn.width(words, size) * VERDANA[400], y + size * 0.3) for (x, y), words in zip(at, pl.KEYS)]


for size, name, boxes, paths, sizes, at in (
        ("desktop", "pipeline.svg", pl.WIDE, pl.wide_paths(pl.WIDE), pl.WIDE_SIZES, pl.WIDE_LEGEND),
        ("phone", "pipeline-compact.svg", pl.TALL, pl.tall_paths(pl.TALL), pl.TALL_SIZES, pl.TALL_LEGEND)):
    svg = pl.files()[name]
    width, height = (int(n) for n in svg.split('viewBox="0 0 ')[1].split('"')[0].split())
    eq(f"{size}: a card for every repo and result", (set(boxes), [t for t in title_of.values() if svg.count(f">{t}</text>") != 1]), (set(pl.NODES), []))
    eq(f"{size}: a path for every arrow", sorted(paths), sorted(drawn))
    eq(f"{size}: a head on every arrow but a branch, and one in the legend",
       (svg.count("url(#arrow)"), svg.count("url(#arrow-dim)")), (len(pl.LINKS) - len(pl.BRANCHES) + 1, len(pl.CITES) + 1))
    eq(f"{size}: samebytes' mark on its ten, itself and the legend", svg.count(f'r="{pl.MARK}" fill="#13213f"'), len(pl.MARKED) + 2)
    eq(f"{size}: nothing crosses", crossings(boxes, paths), [])
    eq(f"{size}: arrows join their cards", adrift(boxes, paths), [])
    eq(f"{size}: arrows keep off samebytes' marks", under_marks(boxes, paths), [])
    eq(f"{size}: cards keep apart", [(a, b) for a, (x, y, w, h) in boxes.items() for b, (bx, by, bw, bh) in boxes.items()
                                     if a < b and overlap((x, y, x + w, y + h), (bx, by, bx + bw, by + bh))], [])
    eq(f"{size}: text fits its card", misfits(boxes, sizes), [])
    keys = legend_boxes(at, sizes[1] - 1)
    taken = [(x, y, x + w, y + h) for x, y, w, h in boxes.values()] + [r for p in paths.values() for r in runs(p)]
    eq(f"{size}: the legend keeps clear", [k for k, key in enumerate(keys) if key[2] > width - 12 or key[3] > height - 12
                                           or any(overlap(key, other) for other in taken + keys[:k] + keys[k + 1:])], [])
    eq(f"{size}: every run is straight", [e for e, p in paths.items() for a, b in zip(p, p[1:]) if a[0] != b[0] and a[1] != b[1]], [])
    # Room for an arrowhead (17px on the desktop) and some shaft before it.
    eq(f"{size}: every head has a shaft", [e for e, p in paths.items() if e not in pl.BRANCHES
                                           and abs(p[-1][0] - p[-2][0]) + abs(p[-1][1] - p[-2][1]) < 20], [])
# Each of those checks, given something wrong to find.
wide = pl.wide_paths(pl.WIDE)
eq("a planted crossing is found", len(crossings(pl.WIDE, {**wide, ("sr", "sm"): [(100, 80), (1000, 80)]})) > 0, True)
eq("an arrow that stops short is found", adrift(pl.WIDE, {**wide, ("ru", "ss"): [(1057, 510), (1057, 480)]}), [("ru", "ss")])
eq("an arrow under a mark is found", under_marks(pl.WIDE, {**wide, ("vw", "es"): [(888, 508), (888, 307)]}), [("vw", "es")])
eq("a branch that misses its line is found", adrift(pl.WIDE, {**wide, ("sv", "es"): [wide["sv", "es"][0], (570, wide["sv", "es"][0][1])]}), [("sv", "es")])
eq("a card too narrow for its text is found", {key for key, _ in misfits({**pl.WIDE, "ss": (*pl.WIDE["ss"][:2], 100, pl.CH)}, pl.WIDE_SIZES)}, {"ss"})
# check.py --facts reads that evidence: a dropped line, or an install that isn't shown, is reported.
says = dict.fromkeys(pl.INSTALLS, "")
for source, backing in [*(link[1:] for link in pl.LINKS.values()), *pl.CITES.values(), *pl.MARKED.values(), *(where for _, *where in pl.CARD_FACTS)]:
    says[source] = says.get(source, "") + backing + "\n"
ck.problems.clear()
ck.check_arrows(fetch=says.get)
eq("a diagram that still holds", ck.problems, [])
ck.check_arrows(fetch=lambda s: says[s].replace("quietqueue@", "quietqueue-old@"))
eq("a dropped install, and one not shown", ["no longer says" in p for p in ck.problems], [True, False])
for what, old, new, told in (
        ("an arrow whose link is gone", "IT INSTALLS PUBLISHED PRICES", "", "has spacevalue feeding economicspace its prices"),
        ("a citation that is gone", pl.STARRED, "", "has spacemission citing starred-repos"),
        ("a mark whose check is gone", "from samebytes.frames import", "", "marks spacesheet as running samebytes' checks"),
        ("a card's figure that changed", "Six tables,", "Seven tables,", "says 'six cited tables'")):
    ck.problems.clear()
    ck.check_arrows(fetch=lambda s: says[s].replace(old, new))
    eq(what, any(told in p for p in ck.problems), True)
ck.problems.clear()
def with_install(repo, words=""):
    """What the files say with spacemission installing repo too."""
    return lambda s: says[s] + (f"{words}\nx @ git+https://github.com/loggger101/{repo}@v1\n" if s == "spacemission/pyproject.toml" else "")
ck.check_arrows(fetch=with_install("spacevalue"))
eq("a new install is reported", ck.problems, ["spacemission/pyproject.toml installs spacevalue, but the repo diagram doesn't show spacemission using spacevalue"])
ck.problems.clear()
ck.check_arrows(fetch=with_install("spacecost", pl.CHECK_ONLY["spacecost", "spacemission"]))
eq("a package only a check needs is let through", ck.problems, [])
ck.check_arrows(fetch=with_install("spacecost"))
eq("once it is for more than the check, it isn't", ck.problems, ["spacemission/pyproject.toml installs spacecost, but the repo diagram doesn't show spacemission using spacecost"])
ck.problems.clear()

# Link check (check.py --links): a busy server's 503 is asked again, a broken link isn't
# excused, and a 503 that lasts is still reported.
def answers(*statuses):
    left = list(statuses)
    return lambda url: left.pop(0) if len(left) > 1 else left[0]
waits = []
for name, statuses, want_problems, want_waits in (
        ("a 503 that clears is fine", (503, 503, 200), 0, [5, 15]),
        ("a 404 is reported at once", (404,), 1, []),
        ("a 503 that lasts is reported", (503,), 1, [5, 15, 45]),
        ("no answer that lasts is reported", (TimeoutError("timed out"),), 1, [5, 15, 45])):
    ck.problems.clear()
    waits.clear()
    ck.check_links('<a href="https://example.org/x">x</a>', status_of=answers(*statuses), wait=waits.append)
    eq(name, (len(ck.problems), waits), (want_problems, want_waits))
ck.problems.clear()

# A refresh that stops part way leaves README.md and counts.json as they were.
import tempfile
sw = load("safe_write")
with tempfile.TemporaryDirectory() as tmp:
    kept, made = Path(tmp) / "kept.md", Path(tmp) / "made.json"
    kept.write_bytes(b"old\n")
    try:
        with sw.all_or_nothing(kept, made):
            sw.write(kept, "new\r\n")
            sw.write(made, "{}\n")
            sys.exit("a README sentence went missing")
    except SystemExit:
        pass
    eq("a stopped refresh puts a file back", kept.read_bytes(), b"old\n")
    eq("and removes one it made", made.exists(), False)
    with sw.all_or_nothing(kept):
        sw.write(kept, "new\r\n")
    eq("a finished one keeps its write, LF only", kept.read_bytes(), b"new\n")
    eq("no temporary file is left", sorted(p.name for p in Path(tmp).iterdir()), ["kept.md"])

sys.exit(f"{fails} failed" if fails else 0)
