"""Check display units and missing values for every row of a released feed."""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ratings.page.ratings_tab import bundled_ratings, checked_snapshot, ratings_detail, with_stat_percentiles

board = with_stat_percentiles(checked_snapshot(bundled_ratings()))
data = board.assign(mpg=board.bpm_minutes / board.bpm_games)
data["pf40"] = 40 * data.pfpg / data.mpg.replace(0, float("nan"))
season = "mpg ppg rpg apg topg pfpg spg bpg fg actual_three actual_ft".split()
eff = "efg actual_orb actual_drb actual_ast actual_stl actual_blk actual_three actual_usage actual_ft actual_ftr actual_personal_tov pf40".split()
for i, player in board.iterrows():
    profile = ratings_detail(board, player)
    for field in ("bpm", "epm"):
        assert profile[field] == (f"{player[field]:+.1f}" if pd.notna(player[field]) else "—")
    for panel, keys in (("season", season), ("efficiency", eff)):
        for cell, key in zip(profile[panel], keys, strict=True):
            value = data.at[i, key]
            scale = 100 if key in ("fg", "efg") or (key.startswith("actual_") and key != "actual_ftr") else 1
            expected = f"{value * scale:.1f}" if pd.notna(value) else "—"
            assert cell.children[0].children[0] == expected, (i, key, expected)
    for label, value, avg, _, fmt in profile["bars"]:
        key = {"TS%": "ts", "3P%": "actual_three"}.get(label, label.lower())
        assert value == player[key] and fmt(value) == format(value, ".1%" if label.endswith("%") else ".1f")
print("All profile values verified for", len(board), "ratings rows")
