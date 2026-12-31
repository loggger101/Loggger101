"""Refresh the whole profile: fetch every number it shows, then redraw every image from them.

    python tools/refresh.py                 # everything, the two private repos included
    python tools/refresh.py --public-only   # leave those two as stored (the weekly workflow)
    python tools/refresh.py --draw          # only redraw, from the stored numbers; offline

FETCHES and DRAWINGS below are the one list of the profile's scripts. This runs them,
check.py checks what they made, and each fetch script asks it which charts' words to
rewrite (write_words), so adding a chart means adding one line here. test_tools.py fails
if a generator is missing from it.

Not here, because they need more than the internet (tools/README.md says when to run them):
gallery.py, belt_profile.py and catalog_profile.py.

A fetch that reads an outside service (JPL, shields.io) may fail: last week's data stays,
and check.py --fresh notices if that goes on. Any other failure stops the run. Each script
changes all of its files or none, but the ones before it have already written theirs, so
after a stop either run this again or put everything back with
`git restore README.md docs tools/counts.json`.
"""
import importlib
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

TOOLS = Path(__file__).resolve().parent


class Fetch(NamedTuple):
    """A script that reads something online into counts.json and the README."""
    script: str
    args: tuple = ()
    private: bool = False       # reads the two private repos too, unless given --public-only
    optional: bool = False      # reads an outside service, which may be down


class Drawing(NamedTuple):
    """A script that draws images from what is stored; it is given the folder they go in."""
    script: str
    folder: str = "docs"
    words: str = ""             # the script that writes its alt text and sentences into the README
    needs: Path | None = None   # a file only some machines have, without which it can't draw


class Step(NamedTuple):
    script: str
    args: tuple = ()
    optional: bool = False


FETCHES = (
    Fetch("refresh_counts"),
    Fetch("loc", private=True),
    Fetch("refresh_activity", private=True),
    Fetch("refresh_flybys", optional=True),
    Fetch("badges", ("docs/badges",), optional=True),
)
DRAWINGS = (
    Drawing("banner"),
    Drawing("typing_line"),
    Drawing("links", "docs/links", needs=Path(r"C:\Windows\Fonts\segoeuib.ttf")),   # measures its labels
    Drawing("icons", "docs/icons"),
    Drawing("badge_logos", "docs/logos"),
    Drawing("tiles", "docs/stats"),
    Drawing("pipeline", words="refresh_counts"),
    Drawing("surveys", words="refresh_counts"),
    Drawing("coverage", words="catalog_profile"),
    Drawing("value", words="refresh_counts"),
    Drawing("launch", words="refresh_counts"),
    Drawing("breakeven", words="refresh_counts"),
    Drawing("sources", words="refresh_counts"),
    Drawing("crossover", words="refresh_counts"),
    Drawing("landforms", words="refresh_counts"),
    Drawing("activity", words="refresh_activity"),
    Drawing("sparks", "docs/sparks", words="refresh_activity"),
    Drawing("languages", words="loc"),
    Drawing("flybys", words="refresh_flybys"),
    Drawing("footer"),
)


def can_draw(drawing):
    return drawing.needs is None or drawing.needs.exists()


def steps(public_only=False, draw_only=False):
    """What a run does, in order: every fetch, then every drawing this machine can make."""
    fetches = () if draw_only else FETCHES
    return [*(Step(f.script, f.args + (("--public-only",) if public_only and f.private else ()), f.optional) for f in fetches),
            *(Step(d.script, (d.folder,)) for d in DRAWINGS if can_draw(d))]


def write_words(readme, script):
    """The README with the alt text and sentences of every chart that script feeds rewritten
    from the counts it just stored. A chart reads counts.json when it is imported, so call
    this only after writing it."""
    for d in DRAWINGS:
        if d.words == script:
            readme = importlib.import_module(d.script).update_readme(readme)
    return readme


def call(step):
    """Run one script from the repo root, and return its exit code."""
    # A Windows console's cp1252 can't print what some of them do ("D ≥ 53 km").
    env = os.environ | {"PYTHONUTF8": "1"}
    return subprocess.run([sys.executable, str(TOOLS / f"{step.script}.py"), *step.args], cwd=TOOLS.parent, env=env).returncode


def run(todo, call=call):
    """Run each step. Returns the optional ones that failed; stops at any other that does."""
    on_github = os.environ.get("GITHUB_ACTIONS") == "true"
    failed = []
    for step in todo:
        print(f"{'::group::' if on_github else '== '}{' '.join((step.script, *step.args))}", flush=True)
        code = call(step)
        if on_github:
            print("::endgroup::", flush=True)
        if code and not step.optional:
            sys.exit(f"{step.script}.py failed, so the refresh stopped there")
        if code:
            failed.append(step.script)
            print(f"{'::warning::' if on_github else ''}{step.script}.py failed; what it last fetched stays", flush=True)
    return failed


def main():
    options = {"--public-only", "--draw"}
    if unknown := set(sys.argv[1:]) - options:
        sys.exit(f"unknown option {', '.join(sorted(unknown))}; it takes {' or '.join(sorted(options))}")
    todo = steps(public_only="--public-only" in sys.argv[1:], draw_only="--draw" in sys.argv[1:])
    failed = run(todo)
    print(f"{len(todo) - len(failed)} of {len(todo)} steps done" + (f"; still on old data: {', '.join(failed)}" if failed else ""))


if __name__ == "__main__":
    main()
