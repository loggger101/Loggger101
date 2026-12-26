"""Check the profile is consistent with itself. Runs offline, in a few seconds; CI runs it on
every push (.github/workflows/check.yml).

1. Every generated image in docs/ is what its generator makes today, so nothing was edited
   by hand or left behind after a generator changed. gallery.py is skipped (its cards in
   docs/gallery and figures in docs/figures): it reads the project clones, which CI
   doesn't have. So is badges.py (docs/badges), which asks shields.io. So is links.py where
   Segoe UI isn't installed (CI again); it says so when it does.
2. Every docs/ file the README uses exists, and every file in docs/ is used.
3. The README's numbers are the ones in tools/counts.json: rewriting the README from the
   stored counts, with refresh_counts.py's, loc.py's, activity.py's, languages.py's,
   breakeven.py's, crossover.py's, landforms.py's, sources.py's, surveys.py's, coverage.py's, value.py's,
   launch.py's, flybys.py's, pipeline.py's and sparks.py's own code (all but the first two also
   write the images' alt text), changes nothing. And each
   repo's lines of code by language (the languages panel) add up to its lines of code.
4. The typing line's <img width> matches the SVG's width, and the Astropy, pygame and
   MATLAB badges carry the logos badge_logos.py draws.
5. Every SVG in docs/ is valid XML, every <img> in the README has alt text, and the
   README's HTML tags are balanced.
6. No OneDrive conflict copies (*-DESKTOP-*) are in the repo.
7. Every link to a place in the README (href="#...") names a heading's anchor, so renaming
   a section can't leave the section links pointing nowhere.
8. With --links (online; the weekly workflow): every link in the README answers.
9. Every figure the README quotes from another repo (FACTS) is still in the README as
   written, so the list can't go on checking a sentence that's gone.
10. With --facts (online; the weekly workflow): each of those figures is still in its own
   repo's README, so a project that changes a result can't leave the profile quoting the
   old one. And everything the repo diagram shows is still backed by the file that says so
   (LINKS, CITES, MARKED and CARD_FACTS in pipeline.py), and no repo there installs another
   without the diagram showing it.
11. With --fresh (the weekly workflow): the week-by-week data was refreshed within FRESH_DAYS.
   The flyby step may fail without stopping the others, so this is what notices if it
   keeps failing; a week the whole refresh missed shows here too. And no phrase in DATED
   is still in the README after its last day, so a "due 8 December" can't outlive its day.
   And the coverage chart, counted by hand, counts AsteroidCatalog's latest release.

Prints each problem and exits 1 if there are any.
"""
import base64
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
DOCS = ROOT / "docs"

# generator: the path under docs/ it is given (a file or a directory)
GENERATORS = {
    "banner.py": ".",
    "typing_line.py": "typing.svg",
    "footer.py": ".",
    "tiles.py": "stats",
    "pipeline.py": ".",
    "links.py": "links",
    "badge_logos.py": "logos",
    "icons.py": "icons",
    "activity.py": ".",
    "languages.py": ".",
    "breakeven.py": ".",
    "crossover.py": ".",
    "landforms.py": ".",
    "sources.py": ".",
    "surveys.py": ".",
    "coverage.py": ".",
    "value.py": ".",
    "launch.py": ".",
    "flybys.py": ".",
    "sparks.py": "sparks",
}
# Generators that need something only the Windows machines have. Where it's missing (CI),
# the check says it skipped them and doesn't look at their files.
NEEDS = {"links.py": Path(r"C:\Windows\Fonts\segoeuib.ttf")}   # measures labels in Segoe UI Bold
# In docs/ but not made by a generator above.
NOT_GENERATED = {"spacer.svg"}
# In docs/ but not referenced by path: the logos reach the README inside their badges.
LOGO_BADGES = ("astropy", "pygame", "matlab")
UNREFERENCED_OK = {f"logos/{name}.svg" for name in LOGO_BADGES}

problems = []


def lf(data):
    return data.replace(b"\r\n", b"\n")


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_generated():
    made, skipped = set(), []
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        for script, target in GENERATORS.items():
            if script in NEEDS and not NEEDS[script].exists():
                print(f"skipped {script}: needs {NEEDS[script]}, which this machine doesn't have")
                skipped.append(target)
                continue
            dest = out / target
            if target.endswith(".svg"):
                dest.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([sys.executable, str(TOOLS / script), str(dest)], cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                problems.append(f"{script} failed:\n{r.stderr.strip()}")
        for f in sorted(p for p in out.rglob("*") if p.is_file()):
            rel = f.relative_to(out).as_posix()
            made.add(rel)
            have = DOCS / rel
            if not have.exists():
                problems.append(f"docs/{rel} is generated but not committed")
            elif lf(have.read_bytes()) != lf(f.read_bytes()):
                problems.append(f"docs/{rel} differs from what tools/ makes; rerun its generator")
    for f in sorted(p for p in DOCS.rglob("*") if p.is_file()):
        rel = f.relative_to(DOCS).as_posix()
        if any(rel.startswith(t + "/") for t in skipped):
            continue
        if rel not in made and rel not in NOT_GENERATED and not rel.startswith(("gallery/", "figures/", "badges/")):
            problems.append(f"docs/{rel} has no generator; add it to GENERATORS or NOT_GENERATED")


def check_references(readme):
    used = set(re.findall(r'(?:src|srcset)="docs/([^"]+)"', readme))
    for rel in sorted(used):
        if not (DOCS / rel).is_file():
            problems.append(f"README uses docs/{rel}, which doesn't exist")
    for f in sorted(p for p in DOCS.rglob("*") if p.is_file()):
        rel = f.relative_to(DOCS).as_posix()
        if rel not in used and rel not in UNREFERENCED_OK:
            problems.append(f"docs/{rel} isn't used by the README")


def check_counts(readme):
    counts = json.loads((TOOLS / "counts.json").read_text(encoding="utf-8"))
    for name, update in (("refresh_counts", lambda m: m.update_readme(readme, counts)),
                         ("loc", lambda m: m.update_readme(readme, counts["loc"], counts["lines"])),
                         ("activity", lambda m: m.update_readme(readme)),
                         ("languages", lambda m: m.update_readme(readme)),
                         ("breakeven", lambda m: m.update_readme(readme)),
                         ("crossover", lambda m: m.update_readme(readme)),
                         ("landforms", lambda m: m.update_readme(readme)),
                         ("sources", lambda m: m.update_readme(readme)),
                         ("surveys", lambda m: m.update_readme(readme)),
                         ("coverage", lambda m: m.update_readme(readme)),
                         ("value", lambda m: m.update_readme(readme)),
                         ("launch", lambda m: m.update_readme(readme)),
                         ("flybys", lambda m: m.update_readme(readme)),
                         ("pipeline", lambda m: m.update_readme(readme)),
                         ("sparks", lambda m: m.update_readme(readme))):
        try:
            rewritten = update(load(name))
        except SystemExit as e:
            problems.append(f"{name}.py can't find its place in the README: {e}")
            continue
        if rewritten != readme:
            rerun = {"activity": "refresh_activity", "languages": "loc", "breakeven": "refresh_counts",
                     "crossover": "refresh_counts", "landforms": "refresh_counts", "sources": "refresh_counts", "surveys": "refresh_counts", "coverage": "catalog_profile", "value": "refresh_counts", "launch": "refresh_counts",
                     "flybys": "refresh_flybys", "pipeline": "refresh_counts", "sparks": "refresh_activity"}.get(name, name)
            problems.append(f"README numbers differ from tools/counts.json (rerun {rerun}.py)")
    for repo, n in counts["loc"].items():
        by_language = sum(counts.get("languages", {}).get(repo, {}).values())
        if by_language != n:
            problems.append(f"{repo}: {n:,} lines of code but {by_language:,} by language in counts.json (rerun loc.py)")


def check_typing_and_badges(readme):
    m = re.search(r'src="docs/typing\.svg" width="(\d+)"', readme)
    svg = re.search(r'<svg[^>]* width="(\d+)"', (DOCS / "typing.svg").read_text(encoding="utf-8"))
    if not m or not svg or m[1] != svg[1]:
        problems.append(f"typing line: README width {m and m[1]} but typing.svg is {svg and svg[1]}")
    for name in LOGO_BADGES:
        logo = (DOCS / "logos" / f"{name}.svg").read_text(encoding="utf-8").strip()
        if base64.b64encode(logo.encode()).decode() not in (DOCS / "badges" / f"{name}.svg").read_text(encoding="utf-8"):
            problems.append(f"docs/badges/{name}.svg doesn't carry docs/logos/{name}.svg; rerun badges.py")


def check_markup(readme):
    """Every SVG parses (GitHub shows a broken image otherwise), every <img> has alt text,
    and the README's HTML tags are balanced."""
    import xml.etree.ElementTree as ET
    from html.parser import HTMLParser
    for f in sorted(DOCS.rglob("*.svg")):
        try:
            ET.parse(f)
        except ET.ParseError as e:
            problems.append(f"docs/{f.relative_to(DOCS).as_posix()} isn't valid XML: {e}")

    class Tags(HTMLParser):
        VOID = {"img", "br", "source", "hr", "meta", "input"}

        def __init__(self):
            super().__init__()
            self.stack = []

        def handle_starttag(self, tag, attrs):
            line = self.getpos()[0]
            if tag == "img":
                if "alt" not in dict(attrs):
                    problems.append(f"README line {line}: <img> without alt")
                # GitHub turns any other image into a link to the image file.
                if not any(t in ("a href", "picture") for t, _ in self.stack):
                    problems.append(f"README line {line}: <img> is neither in a link nor in a <picture>, "
                                    "so GitHub makes it a link to the image file")
            if tag not in self.VOID:
                self.stack.append(("a href" if tag == "a" and "href" in dict(attrs) else tag, line))

        def handle_endtag(self, tag):
            if tag in self.VOID:
                return
            if not self.stack or self.stack[-1][0].split()[0] != tag:
                problems.append(f"README line {self.getpos()[0]}: </{tag}> doesn't close "
                                f"{'<%s> from line %d' % self.stack[-1] if self.stack else 'anything'}")
                return
            self.stack.pop()

    # Markdown lines aren't HTML; only the HTML blocks, and the HTML in headings, are parsed.
    def html_part(line):
        if line.lstrip().startswith("<"):
            return line
        heading = re.match(r"#+\s+(<.*)", line)
        return heading[1] if heading else ""
    html = "\n".join(html_part(l) for l in readme.splitlines())
    parser = Tags()
    parser.feed(html)
    for tag, line in parser.stack:
        problems.append(f"README line {line}: <{tag}> is never closed")


def anchor(heading):
    """The anchor GitHub gives a heading: its text without markup, lower case, punctuation
    other than hyphens dropped, spaces as hyphens. The icon in front of the section names
    leaves a space, hence their leading hyphen ("#-space-economics")."""
    text = re.sub(r"<[^>]+>", "", heading).lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def check_anchors(readme):
    anchors = {anchor(m[1]) for m in re.finditer(r"(?m)^#+ (.*)$", readme)}
    for target in sorted(set(re.findall(r'href="#([^"]+)"', readme))):
        if target not in anchors:
            problems.append(f"README links to #{target}, which no heading has; headings give {sorted(anchors)}")


def check_conflict_copies():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    on_disk = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*-DESKTOP-*") if ".git" not in p.parts]
    for f in sorted(set(on_disk) | {t for t in tracked if "-DESKTOP-" in t}):
        problems.append(f"OneDrive conflict copy: {f}")


# Figures the README quotes from other repos: (the README's words, the repo, what its own
# README must still say). The source's wording is often more exact ("84.30%" for "84.3%").
# A repo given with a path ("repo/paper/main.tex") is checked against that file instead.
FACTS = [
    ("runs in Rust by default where it's installed", "spacemission/rust/es_core/README.md",
     "the default wherever it is installed"),
    ("answering bit for bit as the Python does but faster", "spacemission/rust/es_core/README.md",
     "It answers bit-identically to the Python and is"),
    ("every input cited and every step written out", "spacesheet/verification_sheet.py",
     "every input is TAGGED and CITED"),
    ("holds every figure to what the pipeline computed", "spacesheet", "holds every figure to"),
    ("Runs Stage 4 on the whole catalog, keeps the record and publishes the results", "spaceruns",
     "a tool that starts, checks, records and publishes them"),
    ("whole or as a small copy that opens in spaceview", "spaceruns",
     "as a small copy that [spaceview](https://github.com/loggger101/spaceview) shows"),
    ("It's the Results page of economicspace's dashboard", "spaceview", "shows a run's results with the same page"),
    ("without installing the pipeline", "spaceview", "It needs nothing of the model and none of its inputs"),
    ("how much ore and how far to concentrate it", "spacemission", "how much ore and how far to"),
    ("ranked by what a mission costs for each dollar it earns", "spacemission/MODEL.md",
     "**Rank by `total_cost_usd / gross_value_usd`, not `profit_usd`.**"),
    ("which had drifted apart as separate copies", "samebytes", "Five copies of each had drifted"),
    ("six reference tables for mission cost and mass", "spacecost", "Six tables,"),
    ("The code is MIT-licensed and the paper's text CC BY 4.0", "asteroid-belt-gradient",
     "Creative Commons Attribution 4.0 International (CC BY 4.0)"),
    ("An audit of 17 repos I'd starred", "starred-repos", "17 starred repositories"),
    ("against JPL's NHATS and against optimized Lambert transfers", "starred-repos", "NHATS"),
    ("and then of 194 more", "starred-repos", "the 194 stars added"),
    ("a guessed taxonomy is right about half the time", "starred-repos", "a guessed class is right about half the time"),
    ("42 of the 69 near-Earth asteroids", "starred-repos", "42 of the 69 top-100 NEOs"),
    ("the 1.39 km/s gap to JPL's outbound legs", "starred-repos", "JPL's outbound leg sits 1.39 km/s above shipped"),
    ("sits only 0.36 km/s above", "starred-repos", "sits only 0.36 above it"),
    ("carbonaceous asteroids carried in from beyond Jupiter", "asteroid-belt-gradient/paper/main.tex",
     "implantation of carbonaceous bodies from beyond Jupiter"),
    ("the paper favors C-types carried in from beyond Jupiter", "asteroid-belt-gradient/paper/main.tex",
     "implantation of carbonaceous bodies from beyond Jupiter"),
    ("scoring 73.8% on areas", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "73.8%"),
    ("from four classes to seven", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "Classification, seven classes"),
    ("which sees each pixel's surroundings", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "a network that sees surroundings"),
    ("the thermal bands add 1.4 to 2.0 points", "Mars_Terrestrial_GlobalMosaic_GIS-Data",
     "the thermal bands add 1.4 to 2.0 points overall"),
    ("lava flows can't be told apart in these bands", "Mars_Terrestrial_GlobalMosaic_GIS-Data",
     "Lava flows are not separable in these bands"),
    ("three of the project's four hypotheses aren't supported", "Mars_Terrestrial_GlobalMosaic_GIS-Data",
     "Three of the prospectus' four hypotheses are not supported"),
    ("The work is finished", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "The project is complete"),
    ("the maps, data, paper and deck are all final", "Mars_Terrestrial_GlobalMosaic_GIS-Data",
     "The maps and data are final"),
    ("a larger third label set", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "On a third label set of 10,269 training polygons"),
    ("scores 87.6% on the held-out areas","Mars_Terrestrial_GlobalMosaic_GIS-Data", "a U-Net scores 87.6 %, κ 0.844 on the 237 held-out polygons"),
    ("against 39.1% for the SVM", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "the SVM there scores 39.1 %"),
    ("only 49.6% on a random sample", "Mars_Terrestrial_GlobalMosaic_GIS-Data", "49.6 % on a probability sample"),
    ("which runs 51 pages", "The-Mars-Papers", "the final report (51 pages"),
    ("8-bit products stretched region by region", "The-Mars-Papers", "8-bit products stretched region by"),
    ("track calibrated thermal inertia only weakly", "The-Mars-Papers", "track calibrated thermal inertia only weakly"),
    ("All three go to Icarus together", "The-Mars-Papers", "All three go to *Icarus* together"),
    ("papers](https://github.com/loggger101/The-Mars-Papers) for *Icarus*", "The-Mars-Papers",
     "All three go to *Icarus* together"),
    ("fails any number in a paper that the report doesn't state", "The-Mars-Papers",
     "every number in a paper's text is one the report states"),
    ("On 14k held-out cutouts", "star-spectral-classifier", "14,406"),
    ("gets the letter right 84.3% of the time", "star-spectral-classifier", "84.30%"),
    ("98.4% within its top two guesses", "star-spectral-classifier", "98.41%"),
    ("About a quarter of those cutouts also have a copy in the training set", "star-spectral-classifier",
     "27.4% of the test images have an identical copy in training"),
    ("82.3% of 6,944 A, B, F and G stars", "star-spectral-classifier", "**82.3% top-1** (5,717 of 6,944)"),
    ("it calls most of the much fainter K and M stars G", "star-spectral-classifier", "The model mostly calls them G (K recall 45.5%"),
    ("with its errors in blocks along the diagonal", "star-spectral-classifier", "block-diagonal"),
    ("On a 27k held-out test set", "drone-target-id", "27,362"),
    ("87.1% on fine class", "drone-target-id", "87.08%"),
    ("91.3% on valid/invalid", "drone-target-id", "91.31%"),
    ("27,362 held-out targets", "drone-target-id", "27,362"),
    ("the Sentinel-1A and 1C radar satellites and their phasing", "Satellite-Space-Flight",
     "1C and their constellation phasing against ESA's precise orbits"),
    ("gravity to degree 70", "Satellite-Space-Flight", "**EGM2008** field to degree and order 70"),
    ("drag through NRLMSIS", "Satellite-Space-Flight", "**NRLMSIS 2.1** driven by"),
    ("sunlight and Earth-light pressure, tides, relativity", "Satellite-Space-Flight",
     "**Earth's albedo and infrared** pushing on the"),
    ("within 9 to 10 m along-track a day later", "Satellite-Space-Flight", "within about 9-10 m along-track"),
    ("eleven months of ESA's precise orbit files", "Satellite-Space-Flight",
     "Eleven months of them (July 2025 to May 2026) are studied"),
    ("IERS Earth-orientation data and measured space weather", "Satellite-Space-Flight", "IERS polar motion and UT1"),
    ("on a MATLAB port of the whole engine", "Satellite-Space-Flight", "It carries a MATLAB port of the whole"),
    ("turns any run into a MATLAB script", "Satellite-Space-Flight", "turns any simulation into a MATLAB live script"),
    ("Finished November 2026", "Satellite-Space-Flight", "**Status (2026-11-26): complete."),
    ("fifteen real launch complexes", "Satellite-Space-Flight", "fifteen real launch complexes"),
    ("runs again inside MATLAB", "Satellite-Space-Flight", "runs it again inside MATLAB"),
    ("rocket ascents included", "Satellite-Space-Flight", "the rocket ascent from pad to separation"),
    ("plays the run back twice", "Satellite-Space-Flight", "the run back twice: the ground track beside the orbits"),
    ("to within meters over hours", "Satellite-Space-Flight", "within centimetres to metres over hours"),
    ("1,584 Starlink satellites in one shell", "Satellite-Space-Flight", "1,584-satellite Walker shell"),
    ("tested on Windows, Linux and macOS", "quietlaunch", "CI runs all three"),
    ("28-job model campaign", "quietqueue", "28-job"),
    ("at eight places you could deliver it", "spacevalue", "of eight places you could deliver it"),
    ("each dated release carries all eight tables as CSVs", "spacevalue", "carries all eight as CSVs"),
    ("which off Earth saves launching it there", "spacevalue", "the launch cost it avoids"),
    ("flown home and sold, less the trip", "spacevalue", "its Earth price, less the cost of the trip down"),
    ("the center of its stated range, with the range as a bar", "spacecost", "Launch prices are the centre of a stated range"),
    ("CI runs it on Windows, Linux and macOS", "samebytes", "CI runs Windows, Linux and macOS"),
    ("it needs only the standard library", "samebytes", "**No dependencies**"),
    ("whose releases are argued from bit-identical output", "samebytes", "whose every release is argued from bit-identical output"),
    ("ships a git hook that repairs git's stat cache", "samebytes", "git hook that repairs git's stat cache"),
    ("it uses only the standard library", "quietlaunch", "standard library only"),
    ("stops the server and its children when closed", "quietlaunch", "stops the server and its children when it is closed"),
    ("a closed shell, a stray Ctrl+C, a reboot", "quietqueue", "a closed shell, a stray Ctrl+C, a reboot"),
    ("a cited composition estimate for each taxonomy class", "AsteroidCatalog", "cited composition estimate per taxonomy class"),
    ("Releases are frozen so other projects can pin one", "AsteroidCatalog", "Releases are never overwritten"),
    ("with a citation on every row", "spacecost", "every row carrying an inline citation"),
    ("how many ships to fly how many times", "spacemission", "how many ships to fly how many times"),
    ("everything in it is billed", "spacemission", "kilogram and service in it is billed"),
    ("The runs from before I split it out of economicspace", "spaceruns", "the runs from before this tool, moved here from economicspace"),
    ("the same command picks it up again after an interruption", "spaceruns", "starts it again after a restart or a kill: finished cells are skipped"),
    ("It prints the mission as a worksheet", "spacesheet", "a pen-and-paper worksheet"),
    ("found two errors that partly cancel", "starred-repos", "F1's error partly cancels it"),
    ("from two public input files", "asteroid-belt-gradient", "AsteroidCatalog release + Nesvorný families"),
    ("Paper III is the detectors", "The-Mars-Papers", "Paper 3 is the detectors"),
    ("The text is CC BY 4.0 and the code MIT-licensed", "The-Mars-Papers", "Text, figures and data are under [CC BY 4.0]"),
    ("YOLO finds and segments targets", "drone-target-id", "segmentation front-end for real-time video"),
    ("from anywhere on Earth, or from one of", "Satellite-Space-Flight", "Launching from anywhere on Earth"),
    ("A MATLAB toolkit builds scenarios and plots the results", "Satellite-Space-Flight", "results back as tables and plots"),
]


def check_fact_phrases(readme):
    for phrase, repo, _ in FACTS:
        if readme.count(phrase) != 1:
            problems.append(f"FACTS quotes {phrase!r} ({repo}), which the README says {readme.count(phrase)} times, "
                            "not once; update FACTS with the README")


def readme_of(repo):
    import urllib.request
    repo, _, path = repo.partition("/")
    url = f"https://raw.githubusercontent.com/loggger101/{repo}/HEAD/{path or 'README.md'}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def check_facts(fetch=readme_of):
    """Each quoted figure is still in its repo's README. Online, so only with --facts."""
    sources = {}
    for phrase, repo, backing in FACTS:
        if repo not in sources:
            try:
                sources[repo] = fetch(repo)
            except OSError as e:
                problems.append(f"{repo}'s README couldn't be read to check the profile's figures: {e}")
                sources[repo] = None
        if sources[repo] is not None and backing not in sources[repo]:
            problems.append(f"the README says {phrase!r}, but {repo}'s README no longer says {backing!r}")
    print(f"checked {len(FACTS)} figures against {len(sources)} repos")


def check_arrows(fetch=readme_of):
    """Each relation the repo diagram shows, by a solid arrow (LINKS), a dashed one (CITES) or
    samebytes' mark (MARKED), is still backed by the file it names; the figures written on its
    cards by hand (CARD_FACTS) still hold; and a repo of mine that another installs (INSTALLS)
    is shown, unless only a check there needs it (CHECK_ONLY). Online, so only with --facts."""
    diagram = load("pipeline")
    title = {key: node[0] for key, node in diagram.NODES.items()}
    sources = {}

    def read(source):
        if source not in sources:
            try:
                sources[source] = fetch(source)
            except OSError as e:
                problems.append(f"{source} couldn't be read to check the repo diagram: {e}")
                sources[source] = None
        return sources[source]

    claims = [(f"has {title[a]} feeding {title[b]} {what}", *where) for (a, b), (what, *where) in diagram.LINKS.items()]
    claims += [(f"has {title[b]} citing {title[a]}", *where) for (a, b), where in diagram.CITES.items()]
    claims += [(f"marks {title[key]} as running samebytes' checks", *where) for key, where in diagram.MARKED.items()]
    claims += [(f"says {words!r}", *where) for words, *where in diagram.CARD_FACTS]
    for claim, source, backing in claims:
        if read(source) is not None and backing not in read(source):
            problems.append(f"the repo diagram {claim}, but {source} no longer says {backing!r}")
    shown = {(title[a], title[b]) for a, b in [*diagram.LINKS, *diagram.CITES]} | {("samebytes", title[key]) for key in diagram.MARKED}
    for source in diagram.INSTALLS:
        repo = source.partition("/")[0]
        for installed in sorted(set(re.findall(r"github\.com/loggger101/([\w.-]+?)(?:\.git)?@", read(source) or "")) - {repo}):
            only = diagram.CHECK_ONLY.get((installed, repo))
            if (installed, repo) not in shown and not (only and only in read(source)):
                problems.append(f"{source} installs {installed}, but the repo diagram doesn't show {repo} using {installed}")
    print(f"checked {len(claims)} claims in the repo diagram against {len(sources)} files")


# The weekly refresh runs every 7 days; a day's grace for a late run.
FRESH_DAYS = 8

# phrase in the README: the last day it's true. FACTS checks a phrase is still backed;
# this checks it hasn't simply come and gone. Best kept empty: the rows describe projects,
# not deadlines.
DATED = {
}


def check_fresh(today=None, readme=None):
    """The flyby chart, the activity data and the badges are no older than FRESH_DAYS, no
    phrase in DATED has outlived its day, and the two catalog counts made by hand (the
    coverage chart's, the belt's) are of the releases they should be."""
    import datetime as dt
    today = today or dt.datetime.now(dt.timezone.utc).date()
    readme = (ROOT / "README.md").read_text(encoding="utf-8") if readme is None else readme
    for phrase, last in DATED.items():
        if phrase in readme and today > dt.date.fromisoformat(last):
            problems.append(f"the README still says {phrase!r}, true only until {last}; bring it up to date")
    counts = json.loads((TOOLS / "counts.json").read_text(encoding="utf-8"))
    for what, day, step in (("the flyby chart", counts["flybys"]["from"], "refresh_flybys.py"),
                            ("the activity data", counts["activity"]["as_of"], "refresh_activity.py"),
                            ("the badges", counts["badges"]["as_of"], "badges.py")):
        age = (today - dt.date.fromisoformat(day)).days
        if age > FRESH_DAYS:
            problems.append(f"{what} was last refreshed on {day}, {age} days ago: is {step} failing in the weekly workflow?")
    check_catalog_counted(counts["catalog"]["release"])
    check_belt_pinned(counts["belt"].get("release"))


def check_belt_pinned(pinned, binned=None):
    """The footer's and banner's belt (belt_profile.json, binned by hand) comes from the
    release the paper pins. The weekly refresh reads that pin from the paper's summary.json,
    so a re-pinned paper, whose numbers the tile and the crossover chart follow at once,
    can't leave the belt drawn from the old release unnoticed."""
    if binned is None:
        binned = json.loads((TOOLS / "belt_profile.json").read_text(encoding="utf-8"))["release"]
    binned = binned.removeprefix("asteroid_catalog_")
    if pinned is None:
        problems.append("tools/counts.json doesn't say which catalog release the paper pins: rerun refresh_counts.py")
    elif pinned != binned:
        problems.append(f"asteroid-belt-gradient now pins {pinned}, but the footer's belt is binned from {binned}: "
                        "put that release's parquet in the paper's data/, set RELEASE in belt_profile.py and rerun it, "
                        "then banner.py and footer.py")


def check_catalog_counted(latest, counted=None):
    """The coverage chart counts the catalog's latest release. It is counted by hand from
    the release's parquet (catalog_profile.py); the weekly refresh reads the latest
    release's manifest, so it knows when there is a newer one to count."""
    if counted is None:
        counted = json.loads((TOOLS / "catalog_profile.json").read_text(encoding="utf-8"))["release"]
    if counted != latest:
        problems.append(f"AsteroidCatalog's latest release is {latest}, but the coverage chart counts {counted}: "
                        "download its parquet and rerun catalog_profile.py, then coverage.py")


# LinkedIn answers every script with 999; a 999 from it says nothing about the link.
LINK_STATUS_OK = {"www.linkedin.com": {999}}


# Answers that say "try again later", not "this link is broken": github.com meets a burst of
# requests from a CI runner with 503s (it failed eleven good links at once on 17 Nov 2026).
# These, and a link that doesn't answer at all, are asked again after each wait; one is
# reported only if it lasts through all of them.
TRANSIENT = {429, 500, 502, 503, 504}
RETRY_WAITS = (5, 15, 45)


def link_status(url):
    """The HTTP status url answers with, or the error that kept it from answering."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url.replace("&amp;", "&"), headers={"User-Agent": "Mozilla/5.0 (profile link check)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, TimeoutError) as e:
        return e


def check_links(readme, status_of=link_status, wait=None):
    """Every link in the README answers. Online, so only with --links."""
    import time
    import urllib.parse
    wait = wait or time.sleep
    urls = sorted(set(re.findall(r'(?:href|src)="(https?://[^"]+)"', readme)))
    for url in urls:
        status = status_of(url)
        for delay in RETRY_WAITS:
            if not (isinstance(status, Exception) or status in TRANSIENT):
                break
            wait(delay)
            status = status_of(url)
        if isinstance(status, Exception):
            problems.append(f"link unreachable: {url} ({status})")
        elif status >= 400 and status not in LINK_STATUS_OK.get(urllib.parse.urlsplit(url).hostname, set()):
            problems.append(f"link answers {status}: {url}")
    print(f"checked {len(urls)} links")


def main():
    # A problem quotes the README ("κ 0.844", "D ≥ 53 km"), which a Windows console's cp1252
    # can't encode; without this the report dies on the first such problem and loses the rest.
    sys.stdout.reconfigure(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check_generated()
    check_references(readme)
    check_counts(readme)
    check_typing_and_badges(readme)
    check_markup(readme)
    check_conflict_copies()
    check_anchors(readme)
    check_fact_phrases(readme)
    if "--facts" in sys.argv[1:]:
        check_facts()
        check_arrows()
    if "--links" in sys.argv[1:]:
        check_links(readme)
    if "--fresh" in sys.argv[1:]:
        check_fresh()
    for p in problems:
        print(f"- {p}")
    if problems:
        sys.exit(f"{len(problems)} problem(s)")
    print("profile checks pass")


if __name__ == "__main__":
    main()
