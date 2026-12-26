"""Refresh the counts that keep growing: research sources, agent skills, the catalog's
size, where the mining pipeline stands, what the belt paper found, what spacevalue prices
a kilogram at, what spacecost says a kilogram to orbit costs, and how the Mars project's
two landform maps score.

Reads them from the source repos on GitHub, writes tools/counts.json, and rewrites the
README sentences and alt text that quote them. Run tiles.py and pipeline.py afterwards to
redraw the tiles and the repo diagram. The weekly workflow
(.github/workflows/refresh-counts.yml) does all of it.

- sources: rows in General_Research's sources.csv (the registry; rejected sources are
  kept out of it, in INDEX.md).
- research: the same rows counted by domain and tier, for sources.py's chart; this also
  writes that chart's alt text and the sentence above it, so run sources.py afterwards.
- skills, skill_categories: the opening line of Hermes_Skills' README.
- catalog_rows: the row count in the manifest of AsteroidCatalog's latest release, shown
  everywhere as millions to two places ("1.58M", "about 1.58 million").
- catalog: from the same manifest, the release's tag, how many bodies each source survey
  supplied, how many have a measured diameter and how many rows validation refused.
  surveys.py draws it; this also writes that chart's alt text and the sentence above it,
  so run surveys.py afterwards.
- economics: the destinations table in economicspace's README, the latest full-catalog
  run for each place the pipeline delivers to (best cost per dollar of revenue, the
  winning asteroid, the median body's). breakeven.py draws it; this also writes that
  chart's alt text and the sentence above it into the README, so run breakeven.py
  afterwards to redraw the chart.
- belt: from asteroid-belt-gradient's results/summary.json, how many asteroids with a
  published taxonomy the paper analyzes (the tile, the repo diagram and the paper's row
  quote it), and its S/C crossover fits (where C-types reach half, its bootstrap interval,
  the 10-90% width, the sample size) with the snow line it compares them with. crossover.py draws them; this also writes that chart's
  alt text and the sentences above it, so run crossover.py afterwards to redraw it.
- value: from spacevalue's newest price release (a prices-YYYY-MM-DD tag, with a letter
  after the date when it is that day's second or later; its code releases carry no tables), what a kilogram of each of MATERIALS sells for at each of its
  destinations, and whether it is sold where it is or flown home. value.py draws it; this
  also writes that chart's alt text and the sentence above it, so run value.py afterwards.
- launch: from spacecost's launch_vehicles.csv (its version from pyproject.toml), what a
  kilogram to LEO costs on each operational rocket any buyer can book, with the low and
  high ends of its stated range, and how many more operational rockets fly only for someone
  else. launch.py draws it; this also writes that chart's alt text and the sentence above
  it, so run launch.py afterwards.
- mars: from the Mars project's score files (build/logs/score_metrics_v3_unet.json and
  _svm.json), how its two lead landform maps score on the held-out polygons its README
  quotes: overall accuracy and kappa, the score of naming every polygon one class, and
  each landform's share of the held-out area and F1. landforms.py draws it; this also
  writes that chart's alt text and the sentence above it, so run landforms.py afterwards.

Stops with an error, changing nothing, if a source can't be read or a README sentence
it rewrites has gone missing, so a reworded README can't leave a stale number behind.
"""
import csv
import io
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from safe_write import all_or_nothing, write

ROOT = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/loggger101"
MANIFEST = "https://github.com/loggger101/AsteroidCatalog/releases/latest/download/manifest.json"
# The Mars project's held-out scores for each of its two lead landform maps ("unet", "svm").
MARS_SCORES = ("Mars_Terrestrial_GlobalMosaic_GIS-Data/main/Mars%20Remote%20Sensing%20Project/build/logs/"
               "score_metrics_v3_{}.json")


def fetch(path):
    with urllib.request.urlopen(f"{RAW}/{path}", timeout=30) as r:
        return r.read().decode("utf-8")


def live_counts():
    registry = list(csv.DictReader(io.StringIO(fetch("General_Research/main/sources.csv"))))
    sources = len(registry)
    m = re.search(r"\*\*(\d+) Hermes Agent skills\*\* across (\d+) categories",
                  fetch("Hermes_Skills/main/README.md"))
    if not m:
        sys.exit("Hermes_Skills README no longer states its skill and category counts")
    if sources < 100:
        sys.exit(f"sources.csv has only {sources} rows; refusing to publish that")
    with urllib.request.urlopen(MANIFEST, timeout=30) as r:
        catalog_manifest = r.read().decode("utf-8")
    built = surveys(catalog_manifest)
    rows = built["rows"]
    tag = price_release()
    manifest = download(tag, "manifest.json")
    tables = {dest: download(tag, f"mineral_value_catalog.{dest}.csv") for dest in json.loads(manifest)["destinations"]}
    return {"sources": sources, "research": research(registry), "skills": int(m[1]), "skill_categories": int(m[2]), "catalog_rows": rows,
            "catalog": built,
            "economics": destinations(fetch("economicspace/main/README.md")),
            "belt": crossovers(fetch("asteroid-belt-gradient/main/results/summary.json")),
            "value": prices(tag, manifest, tables),
            "launch": launches(fetch("spacecost/main/reference/launch_vehicles.csv"), fetch("spacecost/main/pyproject.toml")),
            "mars": landforms(fetch(MARS_SCORES.format("unet")), fetch(MARS_SCORES.format("svm")))}


def millions(rows):
    """1575889 -> "1.58": how the profile writes the catalog's size, everywhere."""
    return f"{rows / 1e6:.2f}"


def surveys(manifest):
    """What AsteroidCatalog's latest release is built from, from its manifest: {release, rows,
    measured_diameters, rejected_rows, sources: [{name, bodies}]}, the sources in the
    manifest's order (JPL first, the backbone every row is keyed to)."""
    try:
        m = json.loads(manifest)
        data = {"release": str(m["release_tag"]), "rows": int(m["rows"]), "measured_diameters": int(m["measured_diameters"]),
                "rejected_rows": int(m["rejected_rows"]),
                "sources": [{"name": str(name), "bodies": int(n)} for name, n in m["sources"].items()]}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"AsteroidCatalog's latest manifest no longer says what it is built from in the form expected: {e!r}")
    rows = data["rows"]
    if rows < 1_000_000:
        sys.exit(f"AsteroidCatalog's latest manifest says {rows} rows; refusing to publish that")
    if (not re.fullmatch(r"data-\d{4}-\d{2}-\d{2}\w*", data["release"]) or len(data["sources"]) < 2
            or not all(s["name"] and 0 < s["bodies"] <= rows for s in data["sources"])
            or not 0 < data["measured_diameters"] <= rows or data["rejected_rows"] < 0):
        sys.exit(f"AsteroidCatalog's latest manifest doesn't look right: {data}")
    return data


def destinations(readme):
    """The rows of economicspace's destinations table: [{dest, best, winner, median}].
    Bold, code marks and footnote signs are dropped; the winner is the asteroid and its
    taxonomy class, without the vehicle."""
    m = re.search(r"^#### Every destination at this release.*?^\| destination \| cost / revenue \| winner \| median body \|\n"
                  r"\|[-|]+\|\n((?:\|[^\n]*\|\n)+)", readme, re.M | re.S)
    if not m:
        sys.exit("economicspace's README no longer has its destinations table in the form expected")
    number = lambda cell: float(re.sub(r"[^\d.]", "", cell))   # "6,154.06x†" -> 6154.06
    rows = []
    for line in m[1].splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # An asteroid's name has no comma, and a taxonomy class is one to three letters, so
        # "2015 DS, Falcon Heavy (expendable)" isn't taken for one.
        winner = len(cells) == 4 and re.match(r"([^,(]+? \([A-Za-z]{1,3}\))", cells[2])
        if not winner:
            sys.exit(f"economicspace's destinations table has a row this can't read: {line}")
        rows.append({"dest": re.sub(r"[*`]", "", cells[0]), "best": number(cells[1]),
                     "winner": winner[1], "median": number(cells[3])})
    if len(rows) < 5 or not all(r["best"] > 0 and r["median"] > 0 for r in rows):
        sys.exit(f"economicspace's destinations table doesn't look right: {rows}")
    return rows


TIERS = ("T1", "T2", "T3", "T4")


def research(registry):
    """sources.csv's rows counted by domain, in the registry's order, each as its count in
    each tier: [{domain, tiers: [T1, T2, T3, T4]}]."""
    domains = {}
    for row in registry:
        domain, tier = (row.get("domain_dir") or "").strip(), (row.get("tier") or "").strip()
        if not domain or tier not in TIERS:
            sys.exit(f"sources.csv has a row this can't place by domain and tier: {row.get('id')!r} {domain!r} {tier!r}")
        domains.setdefault(domain, [0] * len(TIERS))[TIERS.index(tier)] += 1
    if len(domains) < 10:
        sys.exit(f"sources.csv has only {len(domains)} domains; refusing to publish that")
    return [{"domain": d, "tiers": n} for d, n in domains.items()]


def crossovers(summary):
    """The paper's sample and S/C crossover fits, in its order: {classified, release,
    snow_line_au, crossover: [{sample, a50, lo, hi, width, n}]}, the raw count first. release
    is the AsteroidCatalog release the paper pins, which the footer's belt is binned from
    (check.py --fresh compares them)."""
    try:
        data = json.loads(summary)
        fits = [{"sample": sample, "a50": f["a50"], "lo": f["a50_lo"], "hi": f["a50_hi"],
                 "width": f["width_10_90"], "n": int(f["n"])} for sample, f in data["crossover"].items()]
        snow = float(data["snow_line_au"])
        classified = int(data["catalog"]["taxonomy_tier"])
        release = data["catalog"]["release"]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"asteroid-belt-gradient's summary.json no longer has its crossover fits in the form expected: {e!r}")
    if not (isinstance(release, str) and release.startswith("data-")):
        sys.exit(f"asteroid-belt-gradient's summary.json pins {release!r}, not an AsteroidCatalog data- release")
    if len(fits) < 2 or fits[0]["sample"] != "raw" or not all(1.5 < f["lo"] <= f["a50"] <= f["hi"] < 4 and f["width"] > 0
                                                              for f in fits):
        sys.exit(f"asteroid-belt-gradient's crossover fits don't look right: {fits}")
    if classified < 10_000:
        sys.exit(f"asteroid-belt-gradient's summary.json says {classified} classified asteroids; refusing to publish that")
    return {"classified": classified, "release": release, "snow_line_au": snow, "crossover": fits}


SPACEVALUE = "https://github.com/loggger101/spacevalue/releases/download"
RELEASES = "https://api.github.com/repos/loggger101/spacevalue/releases?per_page=100"
# What value.py charts: one thing an asteroid holds that is used where it is delivered
# (water, from the C-types), one metal that is too (iron, from the M-types' nickel-iron),
# and one worth flying home (platinum).
MATERIALS = ("water", "iron", "platinum")
# value_route in spacevalue's tables, as counts.json keeps it. Earth's table has no such
# column: there a material is sold at its market price.
ROUTES = {"used in space": "used", "shipped to Earth": "shipped", "": "sold"}


def price_release():
    """The tag of spacevalue's newest published price release. The API allows a caller with
    no token 60 requests an hour; the weekly workflow passes its own (GITHUB_TOKEN)."""
    token = os.environ.get("GITHUB_TOKEN")
    request = urllib.request.Request(RELEASES, headers={"Authorization": f"Bearer {token}"} if token else {})
    with urllib.request.urlopen(request, timeout=30) as r:
        releases = json.loads(r.read().decode("utf-8"))
    tag = newest_prices(rel["tag_name"] for rel in releases if not rel["draft"] and not rel["prerelease"])
    if not tag:
        sys.exit("spacevalue has no prices-YYYY-MM-DD release to read its tables from")
    return tag


def newest_prices(tags):
    """The newest price release among tags, or None. A day's later releases add a letter to
    the date (prices-2026-12-02, then -02b, -02c), so the tags sort in the order they were
    made. Matching the bare date alone left the profile on -02 after -02b corrected its Mars
    prices."""
    return max((t for t in tags if re.fullmatch(r"prices-\d{4}-\d{2}-\d{2}[a-z]?", t)), default=None)


def download(tag, file):
    with urllib.request.urlopen(f"{SPACEVALUE}/{tag}/{file}", timeout=30) as r:
        return r.read().decode("utf-8")


def prices(tag, manifest, tables):
    """What a kilogram of each of MATERIALS sells for at each destination of spacevalue's
    release tag, in the manifest's order: {release, rows: [{dest, prices: {material: $/kg},
    routes: {material: used|shipped|sold}}]}. tables maps each destination to its CSV."""
    try:
        dests = json.loads(manifest)["destinations"]
    except (ValueError, KeyError, TypeError) as e:
        sys.exit(f"spacevalue's {tag} manifest doesn't list its destinations: {e!r}")
    if len(dests) < 5 or dests[0] != "earth_surface":
        sys.exit(f"spacevalue's {tag} destinations don't look right: {dests}")
    rows = []
    for dest in dests:
        table = {r["name"]: r for r in csv.DictReader(io.StringIO(tables[dest]))}
        row = {"dest": dest, "prices": {}, "routes": {}}
        for material in MATERIALS:
            r = table.get(material)
            try:
                price, route = float(r["price_usd_per_kg"]), ROUTES[(r.get("value_route") or "").strip()]
            except (TypeError, KeyError, ValueError):
                sys.exit(f"spacevalue's {tag} table for {dest} has no price this can read for {material}")
            if price < 0 or r["price_basis"] == "unpriced" or (dest == "earth_surface") != (route == "sold"):
                sys.exit(f"spacevalue's {tag} price for {material} at {dest} doesn't look right: "
                         f"{price} ({r['price_basis']}, {route})")
            row["prices"][material], row["routes"][material] = float(f"{price:.6g}"), route
        rows.append(row)
    if not all(p > 0 for p in rows[0]["prices"].values()):
        sys.exit(f"spacevalue's {tag} Earth prices don't look right: {rows[0]['prices']}")
    return {"release": tag, "rows": rows}


# spacecost's reusability column, as counts.json keeps it: whether any of the rocket comes back.
REUSABLE = {"expendable": False, "first_stage": True, "side_boosters": True, "partial": True, "full": True}
# availability values for rockets that fly but can't be booked by just anyone.
CLOSED = ("government_only", "sold_out", "restricted")


def launches(table, pyproject):
    """spacecost's operational rockets that any buyer can book, cheapest to LEO first:
    {version, rows: [{name, country, reusable, basis, usd_per_kg, low, high, payload_kg}],
    closed: {availability: count}, cheapest_closed: {name, usd_per_kg, availability}}."""
    m = re.search(r'^version = "([^"]+)"', pyproject, re.M)
    if not m:
        sys.exit("spacecost's pyproject.toml no longer states its version")
    rows, closed, cheapest = [], dict.fromkeys(CLOSED, 0), None
    for r in csv.DictReader(io.StringIO(table)):
        if r.get("status") != "operational":
            continue
        try:
            row = {"name": r["name"].strip(), "country": r["country"].strip(), "reusable": REUSABLE[r["reusability"]],
                   "basis": r["price_basis"], "usd_per_kg": round(float(r["usd_per_kg_to_leo"])),
                   "low": round(float(r["usd_per_kg_to_leo_low"])), "high": round(float(r["usd_per_kg_to_leo_high"])),
                   "payload_kg": round(float(r["payload_leo_kg"]))}
        except (KeyError, ValueError, AttributeError):
            sys.exit(f"spacecost's launch table has an operational row this can't read: {r.get('name')!r}")
        if not row["name"] or not 0 < row["low"] <= row["usd_per_kg"] <= row["high"] or row["payload_kg"] <= 0:
            sys.exit(f"spacecost's LEO price for {row['name']!r} doesn't look right: {row}")
        if r["availability"] == "open":
            rows.append(row)
        elif r["availability"] in CLOSED:
            closed[r["availability"]] += 1
            if cheapest is None or row["usd_per_kg"] < cheapest["usd_per_kg"]:
                cheapest = {"name": row["name"], "usd_per_kg": row["usd_per_kg"], "availability": r["availability"]}
        else:
            sys.exit(f"spacecost's launch table has an availability this doesn't know: {r['availability']!r} ({row['name']})")
    if len(rows) < 5:
        sys.exit(f"spacecost's launch table has only {len(rows)} operational rockets open to buyers; refusing to publish that")
    rows.sort(key=lambda r: (r["usd_per_kg"], r["name"]))
    return {"version": m[1], "rows": rows, "closed": closed, "cheapest_closed": cheapest}


def landforms(unet, svm):
    """The Mars project's two lead landform maps, the U-Net's and the SVM's, scored on the
    held-out polygons its README quotes: each file's seven-class (v3) map on the second label
    set's polygons (its key ends _on_v2_labels.json). {polygons, one_class, models: {unet:
    {accuracy, kappa}, svm: {...}}, classes: [{name, share, unet, svm}]}, a class's share
    of the held-out area and each map's F1 for it, in the score file's order."""
    def lead(text, model):
        try:
            maps = json.loads(text)["maps"]
            keys = [k for k in maps if "_v3_" in k and k.endswith("_on_v2_labels.json")]
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            sys.exit(f"the Mars project's {model} scores are no longer in the form expected: {e!r}")
        if len(keys) != 1:
            sys.exit(f"the Mars project's {model} scores hold {len(keys)} seven-class maps on the held-out polygons, expected 1")
        return maps[keys[0]]

    u, s = lead(unet, "U-Net"), lead(svm, "SVM")
    try:
        if u["polygons"] != s["polygons"] or list(u["per_class"]) != list(s["per_class"]):
            sys.exit("the Mars project's U-Net and SVM were scored on different polygons or classes")
        classes = [{"name": name, "share": c["label_share"], "unet": c["f1"], "svm": s["per_class"][name]["f1"]}
                   for name, c in u["per_class"].items()]
        same_area = all(abs(c["label_share"] - s["per_class"][name]["label_share"]) < 1e-3 for name, c in u["per_class"].items())
        data = {"polygons": int(u["polygons"]), "one_class": u["one_class_everywhere"],
                "models": {name: {"accuracy": m["accuracy"], "kappa": m["kappa"]} for name, m in (("unet", u), ("svm", s))},
                "classes": classes}
    except (KeyError, TypeError, AttributeError) as e:
        sys.exit(f"the Mars project's scores are no longer in the form expected: {e!r}")
    unit = lambda v: isinstance(v, (int, float)) and 0 <= v <= 1
    if (len(classes) < 4 or data["polygons"] < 50 or not same_area or not unit(data["one_class"])
            or not all(unit(c[k]) for c in classes for k in ("share", "unet", "svm"))
            or abs(sum(c["share"] for c in classes) - 1) > 0.01
            or not all(unit(m["accuracy"]) and -1 <= m["kappa"] <= 1 for m in data["models"].values())):
        sys.exit(f"the Mars project's scores don't look right: {data}")
    return data


# Each README pattern must match exactly once.
README_PATTERNS = [
    (r'alt="\d[\d,]* research sources \(General_Research\)"',
     lambda c: f'alt="{c["sources"]:,} research sources (General_Research)"'),
    (r'alt="\d[\d,]* agent skills \(Hermes_Skills\)"',
     lambda c: f'alt="{c["skills"]:,} agent skills (Hermes_Skills)"'),
    (r"My library of \d[\d,]* agent skills in \d+ categories",
     lambda c: f"My library of {c['skills']:,} agent skills in {c['skill_categories']} categories"),
    (r'alt="[\d.]+M asteroids cataloged \(AsteroidCatalog\)"',
     lambda c: f'alt="{millions(c["catalog_rows"])}M asteroids cataloged (AsteroidCatalog)"'),
    (r"I built a catalog of about [\d.]+ million of them",
     lambda c: f"I built a catalog of about {millions(c['catalog_rows'])} million of them"),
    (r"About [\d.]+ million asteroids from JPL SBDB",
     lambda c: f"About {millions(c['catalog_rows'])} million asteroids from JPL SBDB"),
    (r'alt="\d[\d,]* classified asteroids analyzed \(asteroid-belt-gradient\)"',
     lambda c: f'alt="{c["belt"]["classified"]:,} classified asteroids analyzed (asteroid-belt-gradient)"'),
    (r"using \d[\d,]* classified asteroids from AsteroidCatalog",
     lambda c: f"using {c['belt']['classified']:,} classified asteroids from AsteroidCatalog"),
]


def update_readme(readme, counts):
    """The README with these counts written in. check.py calls it with the stored counts."""
    for pattern, repl in README_PATTERNS:
        readme, n = re.subn(pattern, repl(counts), readme)
        if n != 1:
            sys.exit(f"README pattern matched {n} times, expected 1: {pattern}")
    return readme


def main():
    # The summary below prints the paper's sample names ("D ≥ 53 km"), which a Windows
    # console's cp1252 can't encode; without this the run dies after writing everything.
    sys.stdout.reconfigure(encoding="utf-8")
    counts = live_counts()
    readme_path = ROOT / "README.md"
    path = ROOT / "tools" / "counts.json"
    with all_or_nothing(readme_path, path):
        readme = update_readme(readme_path.read_text(encoding="utf-8"), counts)
        write(readme_path, readme)
        # counts.json also holds loc.py's line counts; keep them.
        data = json.loads(path.read_text(encoding="utf-8")) | counts
        write(path, json.dumps(data, indent=2) + "\n")
        import breakeven, crossover, landforms, launch, pipeline, sources, surveys, value    # read the counts just written
        for chart in (breakeven, crossover, landforms, sources, surveys, value, launch, pipeline):
            write(readme_path, chart.update_readme(readme_path.read_text(encoding="utf-8")))
    print(" ".join(f"{k}={v}" for k, v in counts.items() if k not in ("economics", "belt", "research", "value", "launch", "mars", "catalog")))
    print(" ".join(f"{r['dest']}={r['best']}" for r in counts["economics"]))
    print(" ".join(f"{r['sample']}={r['a50']}" for r in counts["belt"]["crossover"]))
    print(counts["value"]["release"], " ".join(f"{r['dest']}={r['prices']['water']}" for r in counts["value"]["rows"]))
    print(counts["catalog"]["release"], " ".join(f"{s['name']}={s['bodies']}" for s in counts["catalog"]["sources"]),
          f"measured={counts['catalog']['measured_diameters']}")
    print("Mars"," ".join(f"{m}={v['accuracy']}" for m, v in counts["mars"]["models"].items()))
    print("spacecost", counts["launch"]["version"], " ".join(f"{r['name']}={r['usd_per_kg']}" for r in counts["launch"]["rows"][:5]))


if __name__ == "__main__":
    main()
