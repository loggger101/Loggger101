# How the profile is made

Apart from a one-pixel spacer, nothing in `docs/` is drawn by hand. Python scripts in this
folder fetch the numbers from the repos themselves, draw every picture from them, and write
the README's figures and alt text. A [weekly workflow](../.github/workflows/refresh-counts.yml)
does it again every Monday.

This page says how to run and change it. What each picture shows, and how it is worked out,
is at the top of the script that draws it.

- [Refresh it](#refresh-it)
- [Check it](#check-it)
- [What draws what](#what-draws-what)
- [By hand](#by-hand)
- [Change something](#change-something)
- [House style](#house-style)

## Refresh it

From the repo root:

```bash
python tools/refresh.py                 # fetch every number, then redraw everything
python tools/refresh.py --public-only   # leave the two private repos as stored
python tools/refresh.py --draw          # only redraw, offline, after changing a script
```

It needs Python 3.13 or later and git, and nothing installed but Pillow on Windows, for the
link buttons (elsewhere they are left as they are). The two private repos, aspirecures and
SistersHopeFoundation, need your own GitHub login to clone, so the workflow can't count
them: run it without `--public-only` now and then to bring those two up to date.

A refresh can't leave a file half-written, or a script's changes half-made. Each fetch script
checks what it read before writing anything, then writes through `safe_write.py`, which
renames a finished copy over the old file and puts everything back if the script stops part
way. If JPL or shields.io is down, last week's data stays and the rest goes ahead.

## Check it

Before committing:

```bash
python tools/check.py        # the profile agrees with itself; a few seconds, offline
python tools/test_loc.py     # the line-counting rules
python tools/test_tools.py   # everything that reads another repo's format or writes the README's words
```

CI runs all three on every pull request. `check.py` redraws every picture and fails if one
differs from what is committed, and fails too on a missing or unused file, a number or alt
text that disagrees with the stored counts, a link to no heading, unbalanced HTML, or a
OneDrive conflict copy. Three options go online, and the weekly workflow uses them all:

| option | fails when |
|---|---|
| `--links` | a link in the README doesn't answer |
| `--facts` | a figure the README quotes from another repo (`FACTS`), or a relation the repo diagram shows, is no longer in the file it came from |
| `--fresh` | the weekly data is more than eight days old, a dated phrase (`DATED`) has outlived its day, or a count made by hand is of an old catalog release |

So when a project changes a result, that job goes red until the profile catches up.

## What draws what

`refresh.py` holds the list of scripts, and runs all of these:

| on the profile | drawn by | from | fetched by |
|---|---|---|---|
| banner, typing line, link buttons, section icons | `banner.py`, `typing_line.py`, `links.py`, `icons.py` | the scripts alone; the banner's belt, `belt_profile.json` | |
| footer | `footer.py` | `belt_profile.json` | [by hand](#by-hand) |
| stat tiles | `tiles.py` | the newest catalog release, the belt paper's results, General_Research's `sources.csv`, Hermes_Skills' README | `refresh_counts.py` |
| repo diagram | `pipeline.py` | its arrows, in the script; its counts, as the tiles' | `refresh_counts.py` |
| break-even chart | `breakeven.py` | the destinations table in economicspace's README | `refresh_counts.py` |
| surveys chart | `surveys.py` | the manifest of AsteroidCatalog's newest release | `refresh_counts.py` |
| coverage chart | `coverage.py` | `catalog_profile.json` | [by hand](#by-hand) |
| value chart | `value.py` | the tables in spacevalue's newest `prices-` release | `refresh_counts.py` |
| launch chart | `launch.py` | spacecost's `reference/launch_vehicles.csv` | `refresh_counts.py` |
| sources chart | `sources.py` | General_Research's `sources.csv` | `refresh_counts.py` |
| crossover chart | `crossover.py` | asteroid-belt-gradient's `results/summary.json` | `refresh_counts.py` |
| landforms chart | `landforms.py` | the Mars project's two score files | `refresh_counts.py` |
| line counts, languages panel | `languages.py` | each repo's default branch | `loc.py` |
| sparklines, activity panel, latest commits | `sparks.py`, `activity.py` | each repo's commit history | `refresh_activity.py` |
| flyby chart | `flybys.py` | NASA/JPL's close-approach API | `refresh_flybys.py` |
| badges | shields.io | `BADGES` in `badges.py`, with the logos `badge_logos.py` draws | `badges.py` |

The fetched numbers are kept in `counts.json`, so a drawing changes only when they do. The
sentences above the charts are written from the same numbers, verdicts included: the day a
destination breaks even, the chart, its alt text and the README all say so.

## By hand

These need more than the internet, so nothing runs them for you.

| script | makes | run it when | needs |
|---|---|---|---|
| `gallery.py` | the project cards and the figure grids | a project's own figures change | the project clones beside this repo, Pillow, numpy; ffmpeg and pygame for the animated cards |
| `catalog_profile.py` | `catalog_profile.json`, for the coverage chart | AsteroidCatalog has a new release | that release's parquet, pyarrow |
| `belt_profile.py` | `belt_profile.json`, for the footer and banner | the belt paper pins a new catalog release | that release's parquet, pyarrow, numpy |

`check.py --fresh` says when either catalog count is due. After one, run `refresh.py --draw`.

## Change something

**Add a chart.** Write a script with a `files()` that returns `{file name: svg}` and, if it
has words in the README, an `update_readme(readme)` that writes them. Add one line to
`DRAWINGS` in `refresh.py`. The refresh, the workflow and `check.py` all read that list, and
`test_tools.py` fails if a generator isn't on it.

**Add a repo.** Give it a row in the README, then an entry in `REPOS` (`loc.py`) and
`SECTIONS` (`activity.py`). If it was split out of another repo and kept its history, put the
last commit it inherited in `INHERITED` (`refresh_activity.py`), or those count twice.

**Quote a figure from another repo.** Add it to `FACTS` in `check.py`, with the words that
repo says it in. Rows describe what a project does and found, not deadlines, so `DATED` is
best left empty.

**Move an arrow in the repo diagram.** An arrow runs from a repo to one that uses or cites it:
follow what a repo installs, imports, downloads or reads, not what its README mentions. Add
it to `LINKS` or `CITES` in `pipeline.py`, with the file that shows it, and to both layouts'
paths. No arrow may cross another or run under a card; `test_tools.py` checks.

**Add a badge.** Add it to `BADGES` in `badges.py` and run `python tools/badges.py docs/badges`.
The README shows the copies in `docs/badges`, so a hiccup at shields.io can't break an image.

**Change what counts as a line of code.** The rules are cloc's for lines and GitHub Linguist's
for files; `loc.py` says how, and lists what is left out of each repo with the reason.
Hermes_Skills has no count, because many of its skills were ported from other repos.

## House style

- **Shared pieces.** The font, colours and panel frame are in `panel.py`, the star and orbit in
  `star.py`, the icons in `glyphs.py`. Change them there, then `refresh.py --draw`.
- **Phones.** Every wide picture has a `-compact` version with larger text and less in it, which
  the README swaps in with `<picture>` under 600px.
- **Motion.** A picture's resting state is the finished picture, and it stops moving under
  `prefers-reduced-motion`. `panel.background` writes that rule for the classes a panel
  names. The typing line moves with SMIL, which CSS can't stop, so it has a still copy.
- **Colour.** Never the only sign of anything: marks also differ in shape, or in being filled
  or open.
- **Stars.** `panel.keep_clear` removes the background stars that would land on a word or a
  mark, where one could pass for a data point.
