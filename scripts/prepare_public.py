"""Stage only the public runtime. Never export the repository root."""
from pathlib import Path
from shutil import copy2
import sys

root = Path(__file__).resolve().parents[1]
dest = Path(sys.argv[1]).resolve()
dest.mkdir(parents=True, exist_ok=False)
patterns = [
    "app.py", "data_engine.py", "archetype_process_explainer.md", "www/styles.css",
    "current_d2_all_players_10mpg_dashboard_schema.csv", "d3_data_cleaned.csv",

    "data/current/division-i-2027.csv", "data/current/shooting-2027.csv", "data/historical/d1_historical_player_index.csv.gz",
    "pages/__init__.py", "pages/source_dates.py", "pages/division_i/*.*",
    "pages/triton_zone/*.*", "pages/historical_players/*.*", "ratings/__init__.py",
    "ratings/daily/efficiency.py", "ratings/page/*.*", "ratings/projections/__init__.py",
    "ratings/projections/player_projections.py", "ratings/projections/projection_keys.py",
    "ratings/projections/player_projections.json", "ratings/projections/validate.py",
]
if (root / "dashboard_source_dates.json").exists():
    patterns.append("dashboard_source_dates.json")
for pattern in patterns:
    files = list(root.glob(pattern))
    if not files:
        raise FileNotFoundError(pattern)
    for path in files:
        target = dest / path.relative_to(root)
        target.parent.mkdir(exist_ok=True, parents=True)
        copy2(path, target)

# Generate transfer and recruiting tags without shipping either raw cache.
sys.path.insert(0, str(root))
import pandas as pd
from data_engine import _load_recruiting_tags, _load_transfer_tags
snapshot = dest / "data/current/division-i-2027.csv"
raw = pd.read_csv(snapshot, dtype={"pid": str})
tags = pd.concat([
    raw[["pid"]],
    _load_transfer_tags(root / "transfer_portal_cache.csv", raw),
    _load_recruiting_tags(root / "recruiting_rankings_cache.csv", raw, season_end_year=2027),
], axis=1)
tags.to_csv(snapshot.with_suffix(".tags.csv"), index=False)
