"""Count what an AsteroidCatalog release knows about its asteroids (tools/catalog_profile.json),
for the coverage chart (coverage.py).

For each property in PROPERTIES: how many bodies have a value a survey supplied, which
surveys supplied them, and how many more the catalog fills in by estimate (a diameter from
brightness and an assumed albedo, a taxonomy class from albedo or orbit, a mass and a
density from those). Properties the catalog doesn't estimate have no estimated count.

Run by hand with each new catalog release, like belt_profile.py: it needs the release's
asteroid_catalog.parquet on disk and pyarrow, which CI hasn't got, so coverage.py reads the
JSON this writes instead. It also writes the README's sentence above the chart and its alt
text (coverage.update_readme); run coverage.py afterwards to redraw the chart. `check.py
--fresh` says when the catalog has a newer release than this JSON counts.

    gh release download data-2026-12-01 -R loggger101/AsteroidCatalog -p asteroid_catalog.parquet -D <folder>
    python tools/catalog_profile.py <folder>/asteroid_catalog.parquet data-2026-12-01
"""
import json
import sys
from pathlib import Path

import pyarrow.compute as pc
import pyarrow.parquet as pq

from safe_write import all_or_nothing, write

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "catalog_profile.json"

# key: (the column that is set where a survey supplied the value, or a boolean column true
# there; the column naming the survey that supplied it, if the catalog keeps one; the column
# set wherever the catalog has a value, estimated or not, if it estimates the rest).
PROPERTIES = {
    "orbit": ("semi_major_axis_au", "orbit_provider", None),
    "brightness": ("absolute_magnitude_h", "h_provider", None),
    "proper": ("proper_semi_major_axis_au", None, None),
    "taxonomy": ("spectral_complex", None, "spectral_type"),
    "diameter": ("diameter_provider", "diameter_provider", "diameter_km"),
    "albedo": ("albedo_provider", "albedo_provider", "albedo_assumed_for_diameter"),
    "family": ("family", None, None),
    "rotation": ("rotation_period_provider", "rotation_period_provider", None),
    # Gaia DR4 alone: a spin pole fitted together with the shape's axis ratios.
    "pole": ("gaia_pole_lon_deg", None, None),
    "mass": ("mass_measured", "mass_provider", "estimated_mass_kg"),
    "density": ("density_measured", None, "density_gcm3"),
}


def has(table, column):
    """Rows where column holds a value: true, for a boolean column."""
    col = table.column(column)
    return pc.fill_null(col, False) if col.type == "bool" else pc.is_valid(col)


def profile(table):
    """{key: {measured, estimated, providers}} for each of PROPERTIES."""
    out = {}
    for key, (known, provider, filled) in PROPERTIES.items():
        measured = has(table, known)
        n = pc.sum(measured).as_py() or 0
        row = {"measured": n, "estimated": None, "providers": {}}
        if filled:
            # Filled in but not supplied: what the catalog estimates.
            row["estimated"] = pc.sum(pc.and_(has(table, filled), pc.invert(measured))).as_py() or 0
        if provider:
            counts = pc.value_counts(pc.filter(table.column(provider), measured)).to_pylist()
            row["providers"] = {d["values"]: d["counts"] for d in sorted(counts, key=lambda d: -d["counts"]) if d["values"]}
        out[key] = row
    return out


def main():
    parquet, release = Path(sys.argv[1]), sys.argv[2]
    columns = sorted({c for spec in PROPERTIES.values() for c in spec if c} | {"catalog_date"})
    table = pq.read_table(parquet, columns=columns)
    dates = pc.unique(table.column("catalog_date")).to_pylist()
    if len(dates) != 1 or not release.startswith(f"data-{dates[0]}"):
        sys.exit(f"{parquet.name} was built on {dates}, which isn't release {release}")
    props = profile(table)
    if any(p["measured"] > table.num_rows for p in props.values()) or props["orbit"]["measured"] < 0.99 * table.num_rows:
        sys.exit(f"the counts don't look right: {props}")
    readme_path = ROOT / "README.md"
    with all_or_nothing(OUT, readme_path):
        write(OUT, json.dumps({"release": release, "rows": table.num_rows, "properties": props}, indent=1) + "\n")
        import coverage     # reads the counts just written
        write(readme_path, coverage.update_readme(readme_path.read_text(encoding="utf-8")))
    print(f"{OUT.name}: {release}, {table.num_rows:,} rows; "
          + ", ".join(f"{k} {p['measured']:,}" for k, p in props.items()))


if __name__ == "__main__":
    main()
