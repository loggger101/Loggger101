# How the profile is made

Apart from a one-pixel spacer, nothing in `docs/` is drawn by hand. Each picture on the
profile comes from a script in this folder, most of them from data the scripts fetch from
the repos themselves, and a weekly workflow (`.github/workflows/refresh-counts.yml`,
Mondays) fetches it again and redraws them.

| on the profile | drawn by | from | refreshed |
|---|---|---|---|
| banner, typing line, link buttons, section icons | `banner.py`, `typing_line.py`, `links.py`, `icons.py` | the scripts alone | when changed |
| footer | `belt_profile.py`, `footer.py` | the AsteroidCatalog release the paper pins (`pyarrow`), binned into `belt_profile.json` | by hand, with a new catalog release |
| stat tiles | `tiles.py` | General_Research's `sources.csv`, Hermes_Skills' README and AsteroidCatalog's release manifest and asteroid-belt-gradient's `results/summary.json` (`refresh_counts.py`); the catalog tile's strip, `belt_profile.json` | weekly |
| gallery cards | `gallery.py`, `sim_clip.py` | the project clones: screenshots, figures, map layouts, a demo video, the simulator running, and the AsteroidCatalog release the paper pins (`pyarrow`) | by hand |
| figure grids in Deep learning, Simulation and Planetary science | `gallery.py` (`FIGURES`) | the two classifiers' confusion matrices, the scenes the simulator's own `make_screenshots.py` draws, the paper's figures, and a map panel from four of the Mars project's layout sheets | by hand |
| repo diagram | `pipeline.py` | its arrows and marks, `LINKS`, `CITES` and `MARKED` in the script; its counts, `counts.json` | counts weekly; arrows by hand, checked weekly |
| line counts under each repo, the languages panel | `loc.py`, `languages.py` | each repo's default branch | weekly; the two private repos by hand |
| sparklines, the activity panel, the latest commits | `refresh_activity.py`, `sparks.py`, `activity.py` | each repo's commit history | weekly; the two private repos by hand |
| break-even chart | `refresh_counts.py`, `breakeven.py` | the destinations table in economicspace's README | weekly |
| crossover chart in Planetary science | `refresh_counts.py`, `crossover.py` | asteroid-belt-gradient's `results/summary.json` | weekly |
| landform chart in Planetary science | `refresh_counts.py`, `landforms.py` | the Mars project's `score_metrics_v3_unet.json` and `_svm.json` | weekly |
| sources chart in Space economics | `refresh_counts.py`, `sources.py` | General_Research's `sources.csv`: each source's domain and tier | weekly |
| surveys chart in Space economics | `refresh_counts.py`, `surveys.py` | the manifest of AsteroidCatalog's latest release | weekly |
| coverage chart in Space economics | `catalog_profile.py`, `coverage.py` | the latest AsteroidCatalog release's parquet (`pyarrow`), counted into `catalog_profile.json` | by hand, with a new catalog release |
| value chart in Space economics | `refresh_counts.py`, `value.py` | the price tables in spacevalue's newest `prices-YYYY-MM-DD` release (a day's later ones add a letter: `-02b`, `-02c`) | weekly |
| launch chart in Space economics | `refresh_counts.py`, `launch.py` | spacecost's `reference/launch_vehicles.csv` | weekly |
| flyby chart | `refresh_flybys.py`, `flybys.py` | NASA/JPL's close-approach API | weekly |
| badges under each project | `badges.py` | shields.io, which draws what `BADGES` lists; the README shows the copies in `docs/badges`, so a shields or proxy hiccup can't break an image on the profile | weekly |

Run from the repo root. Fetch the data first (each writes `counts.json` and the README's
alt text):

```bash
python tools/refresh_counts.py         # research sources, agent skills, the catalog's size and surveys, economicspace's destinations, the paper's crossover fits, the sources by domain and tier, the catalog's surveys and their wording, the coverage chart's wording, spacevalue's prices, spacecost's launch prices, the Mars maps' scores
python tools/loc.py                    # lines of code and total lines per repo, and by language (--public-only skips the private two)
python tools/refresh_activity.py       # every commit of mine to each repo, by week, and the latest few (--public-only as above)
python tools/refresh_flybys.py         # NASA/JPL's close approaches to Earth for the week ahead
```

then draw:

```bash
python tools/tiles.py docs/stats       # stat tiles, plus the -compact versions phones get
python tools/pipeline.py docs          # the repo diagram, plus -compact
python tools/breakeven.py docs         # economicspace's cost per dollar earned for each destination, plus -compact
python tools/crossover.py docs         # where the belt turns from S-types to C-types, raw and corrected, plus -compact
python tools/landforms.py docs         # how the Mars project's U-Net and SVM score on each landform, plus -compact
python tools/sources.py docs           # General_Research's sources by domain, split by tier, plus -compact
python tools/surveys.py docs           # the bodies each survey supplies to the catalog, and its measured diameters, plus -compact
python tools/coverage.py docs          # what the catalog knows from a survey and what it estimates, property by property, plus -compact
python tools/value.py docs             # what a kilogram of water, iron and platinum is worth at each of spacevalue's destinations, plus -compact
python tools/launch.py docs            # what a kilogram to LEO costs on each rocket any buyer can book, from spacecost, plus -compact
python tools/activity.py docs          # every commit so far as orbits, plus -compact
python tools/sparks.py docs/sparks     # the commits-per-week line under each repo's name
python tools/languages.py docs         # lines of code by language, plus -compact
python tools/flybys.py docs            # the week's close approaches, plus -compact
python tools/gallery.py docs/gallery   # project cards (three animated) and, into docs/figures, the figure grids; name some (mars sim-launch) to make only those
python tools/banner.py docs            # the banner, plus -compact
python tools/typing_line.py docs/typing.svg
python tools/catalog_profile.py <parquet> <tag>  # what a catalog release knows, counted for the coverage chart (needs the release on disk)
python tools/belt_profile.py           # the main belt, binned for the footer (needs the release on disk, as gallery.py does)
python tools/footer.py docs            # the strip that closes the page, plus -compact
python tools/links.py docs/links       # the link buttons (Website, CV, LinkedIn, Kaggle, Contact form)
python tools/icons.py docs/icons       # the icons beside the section headings
python tools/badge_logos.py docs/logos # Astropy, pygame and MATLAB badge icons
python tools/badges.py docs/badges     # the badges, fetched from shields.io (online), with each repo's latest release
```

Before committing, run

```bash
python tools/check.py           # add --links to also check every link in the README, --facts every figure quoted from another repo (both online)
python tools/test_loc.py        # loc.py's counting rules
python tools/test_tools.py      # the economicspace, spacevalue and JPL readers, the break-even verdict, the crossover fits and their wording, the Mars scores and their wording, the sources by domain and tier, the value chart's wording, flyby alt text, shields' error badges, commit subjects and their order, the sparklines, anchors, the panel frame, text that would run past it, the repo diagram's arrows, the all-or-nothing writes
```

`check.py` reruns the generators and fails if anything in `docs/` differs from their output,
if a `docs/` file is missing or unused, if the README's numbers or alt text disagree with
`counts.json`, if a section link names no heading, or if an OneDrive conflict copy is
present. CI runs all three on every push (`check.yml`), and the weekly workflow runs
`check.py` before committing and, in a separate job, `check.py --links --fresh --facts`: every link
answers (a 503 or 429, which github.com gives a burst of requests from CI, is asked again
after 5, 15 and 45 seconds before it counts), the flyby and activity data are no more than eight days old (so the flyby step,
which is allowed to fail, can't fail week after week unnoticed), and every figure the
profile quotes from another repo (`FACTS` in `check.py`: 84.3%, 161,659, "fifteen real
launch complexes" and the rest) is still in that repo's README. So is everything the repo
diagram shows: in `pipeline.py`, `LINKS` names for each solid arrow the file that shows it (a
module that imports the other repo, a README that says it needs a checkout of it) and the words
it shows it in, and `CITES` does the same for the dashed ones, `MARKED` for the repos that carry
samebytes' mark and `CARD_FACTS` for the figures written on the cards by hand. The files these
repos list their packages in (`INSTALLS`) are read too, and one that installs another repo of
mine without the diagram showing it is reported. When a project changes a
result, that job turns red until the profile catches up. So does a phrase that is true only
until a date (`DATED` in `check.py`, such as a deadline: "due 8 December"), the day after.
The rows describe what each project does and found, so `DATED` is best left empty.

A refresh can't leave the profile half-changed. Each fetch script checks what it read before
writing anything, then writes `README.md` and `counts.json` through `safe_write.py`: every
file goes to a temporary copy that is renamed over the old one (so a crash, a kill or an
OneDrive lock can't leave a file cut off), and if the run stops part way, Ctrl+C included,
every file it touched goes back as it was. The weekly workflow commits only `README.md`,
`docs/` and `counts.json`, and fails rather than commit if anything else changed.

The wide panels (activity, languages, break-even, crossover, landforms, sources, surveys, coverage, value, launch, flybys, repo diagram) open with
`panel.background` from `panel.py`: the frame, the stars and the reduced-motion rule, which
stops every class a panel names as animated. Change the frame there. `panel.keep_clear`
then takes out the stars that would land on a panel's text or marks, and the bright, twinkling
ones within 44px of one; the tiles place theirs in the space their text leaves. The repo
diagram's cards sit so that no arrow crosses another or runs under a card, and `test_tools.py`
fails if one does. To add an arrow, add it to `LINKS` or `CITES` and to both layouts' paths.

The banner, footer, tiles, repo diagram and the panels move, with CSS animations in each
SVG: stars twinkle everywhere; the tiles' numbers roll up like an odometer; points of light
run along the diagram's data arrows and its citation dashes creep; the activity panel's
dots come in round the orbit in time order; the week's asteroids drift in to their places on
the flyby dial; the banner's asteroid belt turns, its inner lanes faster; and the bars grow in. The odometer places each
character itself, using Segoe UI Bold's widths (`ADVANCE` in `tiles.py`), since CI has no
fonts to measure with. Each SVG stops it all under `prefers-reduced-motion`, and every
animation's resting state is the finished picture, so a still render (reduced motion, a
thumbnail) shows everything. Anything that shows only while moving, like the banner's
shooting star or the diagram's points of light, is hidden when still. The typing line
is the exception: it types with SMIL, which CSS can't stop, so `typing_line.py` also writes
`typing-still.svg`, which the README's `<picture>` gives to anyone who asks for reduced motion.

`links.py` and `icons.py` draw their glyphs from `glyphs.py`.

`banner.py` and `footer.py` draw the same star and orbit from `star.py`; change it
there and rerun both. The banner also draws `star.belt()`, from the catalog's profile
(`belt_profile.json`): four lanes of rocks, the real belt's stretches between the 3:1, 5:2,
7:3 and 2:1 Kirkwood gaps, each holding rocks in proportion to its bodies and colouring
them by the measured bright share at their distance, so gold S-types inside give way to
blue-grey C-types outside. Each lane turns at its Kepler period. A lane is a circle in a group squashed to the orbit's tilt, so a plain
rotation carries it along its ellipse, and each rock turns back as fast so it stays round.

The footer's star is the Sun of a side view drawn to scale across: Earth at 1 au, Mars at
1.52, then the belt to 3.5 au as points drawn in proportion to the catalog's proper
semimajor axes, so the Kirkwood gaps open at 2.50, 2.82, 2.95 and 3.27 au, over a faint haze
as bright as the belt is dense. Each point is gold or blue by the share of bright and dark
bodies (p_V 0.10, as in asteroid-belt-gradient's `albedo.py`) with a measured albedo at its
distance. `belt_profile.py` bins the release into `belt_profile.json`, which `footer.py`
reads, so CI can redraw the footer without the catalog. `refresh_counts.py` keeps the
release the paper's `summary.json` pins, and `check.py --fresh` turns red when it isn't the
one `belt_profile.json` was binned from, so a re-pinned paper can't leave the belt behind.

`gallery.py` reads each project's images from the local clones under
the `GitHub` folder this repo sits in and needs Pillow and numpy. The satellite, Mars and
drone cards also come animated (`-motion.webp`, listed in `MOTION`):
- satellite: one ISS orbit recorded from the simulator itself by `sim_clip.py`, which
  needs the simulator's clone and pygame;
- Mars: Ius Chasma's three type-area layouts (visible, night IR, Iso Cluster classes),
  which share one map frame, crossfading into the still card's ±60° landform map;
- drone: five seconds of the website's demo video, cut with ffmpeg.

The README shows them to everyone but those who ask for reduced motion, who get the still
card through a `<picture>` source. A full run takes about twelve minutes, nearly all of it
WebP compressing the animations; name cards after the output folder to make only those.

The belt number (the asteroids with a published taxonomy that the paper analyzes) comes from
the paper repo's `results/summary.json`, so it changes only when the paper pins a new catalog
release; the tile, the repo diagram and the paper's row all quote it. The catalog's size comes from
its latest release's manifest, and the tile, the intro, the AsteroidCatalog row and the
repo diagram all write it the same way (`millions()` in `refresh_counts.py`).
The sources and skills numbers are in `counts.json`, which `refresh_counts.py` rewrites from
General_Research's `sources.csv` and Hermes_Skills' README, along with the README text that quotes
them. A weekly workflow (`.github/workflows/refresh-counts.yml`) runs it and `tiles.py`, along
with `loc.py`, `refresh_activity.py` and the two panels, and commits whatever changed.

`breakeven.py` draws the destinations table in economicspace's README (its latest
full-catalog run for each place the pipeline delivers to), which `refresh_counts.py` reads
into `counts.json`, keeping the winning asteroid but not its vehicle. If that table changes
shape, `refresh_counts.py` stops with an error instead of publishing a half-read chart.
Whether any destination breaks even is read from the numbers too, so the day one does, the
chart's subtitle, its alt text and the README's sentence above it all say so.

`crossover.py` draws what the asteroid-belt-gradient paper found: for the raw count and each
corrected sample, where C-types reach half (with its bootstrap interval) and the 10-90%
transition, against the main belt and the snow line. `refresh_counts.py` reads the fits from
the paper repo's `results/summary.json` into `counts.json` (`"belt"`), and stops if they're
missing or out of range. Whether the corrected turn sits inside or beyond the snow line, and
whether it is wider than the belt, is read from the numbers, so the chart's subtitle, its alt
text and the README's "What it found" sentence follow a rerun of the paper. The paper's own
reading of it ("from beyond Jupiter") is in `FACTS`, checked against `paper/main.tex`.

`landforms.py` draws how the Mars project's two lead landform maps score, one row for each
of its seven classes: the U-Net, which sees each pixel's surroundings, as a filled blue dot,
and the support vector machine, held to one pixel's seven bands, as an open gold ring, so
they read apart without colour. The score is F1 out of 100 on the held-out polygons the
project's README quotes (237, from its second label set), beside each landform's share of
that area, since a landform that covers almost none of it is scored on very few pixels.
`refresh_counts.py` reads the project's `build/logs/score_metrics_v3_unet.json` and
`_svm.json` into `counts.json` (`"mars"`), taking from each the one seven-class map scored
on those polygons (its key ends `_on_v2_labels.json`), and stops if there isn't exactly
one, if the two were scored on different polygons or classes, or if a score is out of
range. On how many landforms the U-Net leads, where the gap is widest and which landform
it maps worst are read from the numbers, so the README's sentence above the chart and its
alt text follow a rescored map. The overall 87.6% and 39.1% the chart heads with are also
in `FACTS`, checked against the project's README.

`sources.py` draws what the pipeline's numbers rest on: General_Research's registry, one
bar for each domain, split into its four tiers of authority. T1 to T3 are steps of one blue,
lighter for more authority, and T4 (grey sources) is hollow, so the tiers read apart without
colour; the phone version shows the ten largest domains and counts the rest. `refresh_counts.py`
counts `sources.csv` by domain and tier into `counts.json` (`"research"`), stopping on a row
with no domain or an unknown tier. The README's sentences above it (the total, the share in
T1 and T2, and what the largest domain leans on) are written from the same counts. A new
domain gets a name from its folder; `NAMES` in `sources.py` shortens the long ones.

`surveys.py` draws what AsteroidCatalog's latest release is built from: one bar for each
source survey, across the whole catalog, filled for the bodies it supplies (JPL's SBDB, the
backbone every row is keyed to, fills it), and below them the share of the catalog with a
measured diameter, gold, against the rest, hollow, which the catalog estimates from
brightness and an assumed albedo. Its headline is that share. `refresh_counts.py` reads it
all from the release's `manifest.json` (the same file the catalog tile's size comes from)
into `counts.json` (`"catalog"`), and stops if the release tag isn't a `data-` tag, a
survey supplies more bodies than the catalog holds, or a count is missing. What each survey
supplies is `SUPPLIES` in `surveys.py`, from the catalog's README; a new survey is drawn
without one. The README's sentence above the chart and its alt text follow a new release.

`coverage.py` draws what the catalog knows about its asteroids, one row for each property,
the best known first: the bar is filled gold up to the bodies a survey supplied the
property for, and runs on hollow to those the catalog estimates it for (a diameter from
brightness and an assumed albedo, a taxonomy class from albedo or orbit, a mass and a
density from those), as on the surveys chart. The axis is logarithmic, from 100 bodies to
just past the whole catalog, since everything has an orbit and only a few hundred bodies
have a measured mass, the chart's headline. Counting it needs the whole release, so it is
done by hand, like the footer's belt: download the latest release's
`asteroid_catalog.parquet` and run `catalog_profile.py` on it with the release's tag, which
writes `catalog_profile.json` (each property's counts, and which surveys supplied it;
`PROPERTIES` there says which columns count) and the README's sentence and alt text, then
`coverage.py`, which redraws the chart. `check.py --fresh` turns red when the manifest the weekly
refresh reads names a newer release than the JSON counts.

`value.py` draws what spacevalue's price tables say a kilogram is worth at each place they
price it, from Earth's surface out to the surface of Mars, for three things an asteroid
holds: water, iron and platinum (`MATERIALS` in `refresh_counts.py`). That is eight rows, the
same places as the break-even chart. Each
material has a colour and a shape of its own, so they read apart without colour; a filled
mark is sold or used where it is, and an open one is flown home, less the trip. Prices run
on a log scale with a slot of its own for $0, where platinum lands on the surface of Mars:
the trip home costs more than it sells for. When the chart loads, each mark slides out from
its Earth price. `refresh_counts.py` reads the newest release tagged `prices-YYYY-MM-DD`
(spacevalue's code releases, like `v0.1.0`, carry no tables) through GitHub's releases API,
then its manifest and its eight CSVs, into `counts.json` (`"value"`), and stops if a material
is missing, unpriced on Earth, negative, or on a route it doesn't know. Where water is worth
more than platinum, and where platinum is worth nothing, is read from the numbers, so the
README's sentence above the chart and its alt text follow a new release.

`launch.py` draws what spacecost says a kilogram to low Earth orbit costs on each of its
operational rockets that any buyer can book (`availability` is `open`), cheapest first: the
bar is the low-to-high range spacecost states for the price, the mark its geometric centre,
as spacecost derives it. A mark is filled where the price is published, contracted or
reported and open where it is an estimate or a target, and rockets that bring part of
themselves back are gold diamonds, the rest blue circles. The log axis runs to the first tick
past the dearest row it shows, so the phone version, which shows the cheapest twelve and
counts the rest, reads finer. `refresh_counts.py` reads `reference/launch_vehicles.csv` and
the version in `pyproject.toml` from spacecost's main branch into `counts.json` (`"launch"`),
counting the operational rockets that are export-restricted, government-only or sold out,
and stops on a row whose price isn't inside its own range or an availability it doesn't know.
The README's paragraph above the chart is written from the same numbers: the cheapest and
dearest you can book, how many more can't be booked and why, and whether the cheapest of
those undercuts them.

`flybys.py` draws the asteroids passing Earth within 20 lunar distances in the week after
`refresh_flybys.py` last ran, from JPL's close-approach API, on a dial round Earth: the week
runs clockwise, distance outward on a square-root scale (so the Moon's ring clears Earth's
glow), and a numbered list beside it gives each one's numbers. Sizes come from H at albedos
0.25 to 0.05 unless JPL has a measured diameter. The API is the one outside source the
weekly workflow can't vouch for, so that step may fail without stopping the others; the
chart prints its week, so a stale one is plainly dated.

`activity.py` and `languages.py` draw only from `counts.json`, so `check.py` can rerun them
offline. Each also has an `update_readme()` that writes its panel's numbers into the
README's alt text, which `refresh_activity.py` and `loc.py` call after a refresh and
`check.py` checks, so a screen reader hears what the image shows. `activity.py`'s also
writes the list of my latest commits under the panel, between the `latest commits`
markers: the newest six across the public repos, two at most from any one, merges left
out. Private repos' commit messages are never fetched into `counts.json`.

`refresh_activity.py` counts the commits whose author name or email holds
`loggger101`, which leaves out the bots (the website's deploy workflow, General_Research's
cron), from a commit-only clone of each repo. The repos split out of
economicspace with its history (`INHERITED` in `refresh_activity.py`) are counted from the split,
since economicspace still has the commits before it. The panel's rings follow `SECTIONS` in
`activity.py`; a repo added to the README goes there too, or `activity.py` stops with an
error. The orbit runs from my first commit to the week `refresh_activity.py` last ran, so
the weekly workflow commits a new panel every Monday. Past 60 weeks a dot takes in several
weeks (`MAX_DOTS`), so the rings stay readable as the history grows.

`loc.py` counts each repo's default branch on GitHub, not the local clone, by the usual
rules: cloc's for lines, GitHub Linguist's for files.

- A line of code isn't blank and isn't only a comment; a trailing comment doesn't stop a
  line counting. Python docstrings are comments (cloc's default). Comment markers inside
  strings are not comments.
- Programming and markup languages count, including Dockerfiles and extensionless scripts
  found by their `#!` line. Data and prose (JSON, YAML, TOML, CSV, Markdown, TeX) don't.
- Files a repo's `.gitattributes` marks `linguist-generated`, `-vendored` or
  `-documentation` don't count. That is why the two classifiers count `src/` only: both mark
  their notebooks as documentation. Vendored folders, minified files and duplicate files
  (counted once) are left out too.
- What a repo generates, archives or hosts without marking it is listed in `REPOS`, with
  the reason beside each.

The "total lines" under each count are every line of every text file of the repo owner's own:
code with its blank and comment lines, notebooks (all cells, no outputs), docs, the paper's
TeX, data, config and logs. Binary files don't count, nor does anything lines of code leave
out for being built, archived, hosted or vendored (notebooks marked documentation do count).
`TOTAL_EXCLUDE` in `loc.py` lists the rest that's left out, with the reason beside each:
other people's text (licences, a downloaded SDSS table, the AAS LaTeX template, fetched
paper abstracts), machine output (ArcGIS metadata, generated sitemaps and feeds, lock files),
the frozen copy of the Mars report The Mars Papers keeps, which the coursework repo counts,
and what the asteroid pipeline's runs wrote (logs, records, frozen tables).

Hermes_Skills has no count, because many of its skills were ported from other repos. The
workflow runs `loc.py` with `--public-only`, since its token can't clone aspirecures or
SistersHopeFoundation; run it locally to refresh those two.
The arrows in `pipeline.py` run from a repo to one that uses or cites it: follow what a repo
installs, imports, downloads or reads, not what its README mentions, and name the file that shows
it when adding or moving one.
