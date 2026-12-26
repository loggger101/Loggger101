"""Count my commits to each repo the profile lists, week by week, for the activity panel
(activity.py draws it from what this writes).

Reads each repo's default branch on GitHub through a commit-only clone (no trees or files,
so even General_Research comes down in seconds) and deletes it. A commit counts if its
author's name or email holds "loggger101"; every name and address I commit under does,
and the bots (the website's deploy workflow, General_Research's cron) don't. Nor do the
commits a repo inherited from economicspace when it was split out (INHERITED). Weeks start
on Monday and are dated by the commit's author date.

Writes "activity" in tools/counts.json: the date it ran, and for each repo the date of my
first and last commits, my commits in every week between, by the week's Monday, and, for
a public repo, the moment of the last one and my last RECENT commits other than merges
(hash, moment, subject line) for the README's list of latest commits, which needs the time
of day to order a day's commits. A private repo's commit messages and times are never kept. Then
writes the activity panel's alt text and that list, and each sparkline's alt text, into the
README; run activity.py and sparks.py afterwards to redraw them. The private repos (aspirecures, SistersHopeFoundation) need your own GitHub
login to clone; with --public-only, which the weekly workflow uses, they keep what is
stored.

    python tools/refresh_activity.py                 # every repo
    python tools/refresh_activity.py --public-only   # skip the private ones
"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from loc import GIT, REPOS
from safe_write import all_or_nothing, write

ROOT = Path(__file__).resolve().parent.parent
COUNTS = ROOT / "tools" / "counts.json"
# Every repo with a row in the README: loc.py's, plus Hermes_Skills, which has no line count
# but is still my work.
ACTIVITY_REPOS = {name: private for name, (_, private, _) in REPOS.items()} | {"Hermes_Skills": False}
AUTHOR = "loggger101"
# Repos split out of economicspace that kept its history: the last commit each inherited.
# economicspace still has those commits, so counting starts after them, or they count twice.
INHERITED = {
    "spacemission": "f9734caab30a8050207fa03f33c3a656ca12b4a8",
    "spaceruns": "dbfb24ac780e2537dbe9a618bfe0ba448872b69a",
    "spacesheet": "8c095b340ec4886bd58d52702dcc67e1fa4e567f",
    "spaceview": "97e9fb06c6be4fad3d3c05c02b9734a9f613c0db",
}
RECENT = 3      # latest commits kept from each public repo


def monday(day):
    return day - dt.timedelta(days=day.weekday())


def repo_activity(name, private):
    with tempfile.TemporaryDirectory() as tmp:
        url = f"https://github.com/loggger101/{name}.git"
        subprocess.run([*GIT, "clone", "--quiet", "--bare", "--filter=tree:0", url, "r"],
                       cwd=tmp, check=True, capture_output=True)
        span = f"{INHERITED[name]}..HEAD" if name in INHERITED else "HEAD"
        # --author matches the name or the email.
        log = lambda *a: subprocess.run([*GIT, "-C", "r", "log", f"--author={AUTHOR}", *a, span],
                                        cwd=tmp, check=True, capture_output=True, text=True, encoding="utf-8").stdout
        times = log("--format=%aI").split()
        recent = [] if private else [line.split("\t", 2) for line in log("--no-merges", f"-n{RECENT}", "--format=%H%x09%aI%x09%s").splitlines()]
    days = [dt.date.fromisoformat(t[:10]) for t in times]     # each by its own clock, as git's short dates are
    if not days:
        sys.exit(f"{name}: no commits by {AUTHOR}; has the author check stopped matching?")
    weeks = {}
    for day in days:
        key = monday(day).isoformat()
        weeks[key] = weeks.get(key, 0) + 1
    out = {"first": min(days).isoformat(), "last": max(days).isoformat(), "weeks": dict(sorted(weeks.items()))}
    if not private:
        out["last_at"] = max(map(dt.datetime.fromisoformat, times)).astimezone(dt.timezone.utc).isoformat()
        out["recent"] = recent
    return out


def main():
    public_only = "--public-only" in sys.argv[1:]
    today = dt.datetime.now(dt.timezone.utc).date()
    data = json.loads(COUNTS.read_text(encoding="utf-8"))
    stored = data.get("activity", {}).get("repos", {})
    repos = {}
    for name, private in ACTIVITY_REPOS.items():
        if private and public_only:
            if name not in stored:
                sys.exit(f"{name} is private and has no stored activity; run without --public-only once")
            repos[name] = stored[name]
            continue
        repos[name] = repo_activity(name, private)
        print(f"{sum(repos[name]['weeks'].values()):>6,} commits, last {repos[name]['last']}  {name}")
    data["activity"] = {"as_of": today.isoformat(), "repos": repos}
    readme_path = ROOT / "README.md"
    with all_or_nothing(COUNTS, readme_path):
        write(COUNTS, json.dumps(data, indent=2) + "\n")
        import activity     # these two read the counts just written
        import sparks
        readme = activity.update_readme(readme_path.read_text(encoding="utf-8"))
        write(readme_path, sparks.update_readme(readme))


if __name__ == "__main__":
    main()
