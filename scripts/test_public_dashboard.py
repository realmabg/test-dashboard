"""Run against the prepared public tree before deploying to Pages."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
import app
from ratings.projections.player_projections import projections_for_season

assert Path(app.__file__).resolve().parent == root
assert not any('lineup' in p.name or 'password' in p.name or 'five_in_five' in p.name for p in root.rglob('*'))
ui = str(app.app_ui)
for label in ['Player Tracker','Player Mold','Division II (2025–26)','Division III (2025–26)']:
    assert label in ui, label
for label in ['UCSD Position','Triton Zone','Triton Tracker','localStorage','ucsd-lineup-frame']:
    assert label not in ui, label
assert len(app.ARCHETYPE_V2_ORDER) == 8
assert app.d1_df.archetype_v2_available.any()
assert len(app.triton_tracker_default_ideals()) == 3
assert 'Jake Hall' in str(app.make_triton_tracker_content([]))
assert projections_for_season(app.D1_CURRENT_SEASON)['players']
assert app.d1_df.triton_war.dropna().between(0, 100).all()
for conference in ['all', 'BW', 'B10', 'SEC', 'WCC']:
    matches = app.historical_comps_for_player(app.d1_df.iloc[12], 5, conference)
    assert len(matches) == 5
    if conference != 'all':
        assert all(m['next_conf'] == conference and m['next_season'] == m['season'] + 1 for m in matches)
print('Public dashboard checks passed')

from ratings.page.ratings_tab import bundled_ratings, checked_snapshot
ratings = checked_snapshot(bundled_ratings())
assert len(ratings) > 4000 and ratings["team"].nunique() > 300
assert ratings["epm"].notna().any()
print("Bundled ratings checked", len(ratings), ratings.iloc[0]["through_date"])

from ratings.page.ratings_tab import linked_profile_ids
from ratings.page.ratings_tab import ratings_detail
profiles = app.d1_df
ratings["profile_id"] = linked_profile_ids(
    list(zip(ratings.player_name, ratings.team)), 2027, profiles, app.normalize_team_lookup_key,
    projections_for_season(2027)["names"])
linked = ratings.profile_id.dropna()
assert linked.is_unique and len(linked) > .95 * len(ratings)
sample = ratings[ratings.profile_id.notna() & ratings.epm.notna()].iloc[0]
detail = ratings_detail(ratings, sample)
modal = str(app.make_detail_modal(sample.profile_id, profiles, app.d1_league_avg,
    app.d1_similar_to, "D-I", set(), profile_data=ratings))
assert detail["source"] in modal and detail["epm"] in modal
assert "PORPAG" not in modal and "Shot Profile" in modal
assert "tracked attempts" in modal and "nan vs avg" not in modal
assert modal.count('class="stat-cell"') == 24
print("Matched", len(linked), "of", len(ratings), "ratings to D-I profiles")

# Joins must preserve the independently calculated archetypes and tracked attempts.
import numpy as np
from pages.division_i.daily import daily_players
live = daily_players(app.d1_roster, ratings)
matched = live.loc[live.daily_box].set_index("id")
source = ratings.set_index("profile_id").loc[matched.index]
assert len(matched) > .95 * len(live)
assert "d1_epm" in ui and "d1_rapm" in ui and "d1_porpag" not in ui
assert not (root / "www/matchup").exists()
for col in live:
    if col.startswith(("archetype_v2_", "arch_pca_", "pbp_")):
        assert live[col].equals(app.d1_roster[col]), col
for col, key, scale in [
    ("ppg", "ppg", 1), ("bpm", "bpm", 1), ("epm", "epm", 1), ("rapm", "rapm", 1),
    ("orb", "orpg", 1), ("drb", "drpg", 1), ("ftr", "actual_ftr", 100),
    ("efg", "efg", 1), ("tp", "actual_three", 1), ("two_pct", "actual_two", 1),
    ("three_share", "actual_share", 1), ("tov_pct", "actual_personal_tov", 100),
    ("orb_pct", "actual_orb", 100), ("drb_pct", "actual_drb", 100),
]:
    np.testing.assert_allclose(matched[col], source[key] * scale, equal_nan=True, err_msg=col)
np.testing.assert_allclose(matched.orb + matched.drb, matched.rpg)
np.testing.assert_allclose(matched.mpg, source.bpm_minutes / source.bpm_games)
score = app.compute_triton_frame(matched)
assert score.triton_war.between(0, 100).all()
assert not live.loc[~live.daily_box, "id"].isin(score.index).any()
changed = ratings.copy()
changed.loc[sample.name, "actual_three"] = .123
updated = daily_players(app.d1_roster, changed).set_index("id")
assert updated.loc[sample.profile_id, "tp"] == .123
assert app.compute_triton_frame(updated.loc[matched.index]).at[sample.profile_id, "triton_val_three_pct"] == 12.3
print("Verified daily stats and Player Mold inputs for", len(matched), "players")

# A refresh must change both the saved card and its percentile, without a rebuild.
from ratings.page.ratings_tab import ratings_watchlist_id
changed["ratings_id"] = [ratings_watchlist_id(n, t) for n, t in zip(changed.player_name, changed.team)]
changed.loc[sample.name, "ppg"] = 123.4
watched = daily_players(app.d1_roster, changed)
for pid in (sample.profile_id, changed.loc[sample.name, "ratings_id"]):
    rows = app.watchlist_rows([pid], watched, changed)
    assert len(rows) == 1 and "123.4" in str(app.watchlist_stats(rows[0][1]))
    trace = app.make_watchlist_radar(rows, ["ppg", "rpg", "apg"]).data[0]
    assert trace.r[0] == 100 and trace.customdata[0][1] == "123.4"
from pages.source_dates import game_day
from pages.division_i.view import snapshot_note
import pandas as pd
stamp = pd.Timestamp("2026-12-27T02:44:03Z")
assert game_day("2027-01-03") == "Jan 3, 2027"
assert "Ratings through Dec 25, 2026 · Box scores through Dec 23, 2026 * Shot tracking and archetypes updated on Dec 26, 2026" in str(snapshot_note("2026-12-25", "2026-12-23", stamp))
assert "Updated on <time" in modal
assert ("Shot location data through" in modal or "Shot location data updated on" in modal) and "Torvik data retrieved" not in modal
assert "Shot locations and assists through" in ui
tracker = str(app.make_triton_tracker_content([]))
assert "Comparison box scores through" in tracker and "Shot tracking through" in tracker
print("Watchlist refresh and source label checks passed")

# Dunks are a detail within rim shooting, never another attempt or assist.
tracked = app.d1_roster
assert tracked.shot_through.ne("").sum() > 3000
assert tracked.rim_made_total.equals(tracked.pbp_rim_made)
assert tracked.rim_missed_total.equals(tracked.pbp_rim_missed)
assert tracked.rim_assisted_total.equals(tracked.pbp_rim_assisted)
assert (tracked.pbp_dunk_made <= tracked.rim_made_total).all()
assert (tracked.pbp_dunk_assisted <= tracked.rim_assisted_total).all()
makes = tracked.pbp_rim_made + tracked.pbp_mid_made + tracked.pbp_three_made
assists = tracked.pbp_rim_assisted + tracked.pbp_mid_assisted + tracked.pbp_three_assisted
np.testing.assert_allclose(tracked.assisted_fg_pct, (assists / makes.replace(0, np.nan)).fillna(0))

# A live Stops/40 refresh must reach comparisons and the same eight archetypes.
stops = source["stops_per_40"]
assert stops.notna().mean() > .99
np.testing.assert_allclose(matched.loc[stops.notna(), "stops_per_40"], stops.dropna())
pool_stops = app.HISTORICAL_CURRENT_POOL.set_index("id").stops_per_40
np.testing.assert_allclose(pool_stops.reindex(stops.dropna().index), stops.dropna())
eligible = matched.index[matched.archetype_v2_available & stops.notna() & matched.mpg.gt(15)]
probe = eligible[:8]
refresh = ratings.copy()
refresh.loc[refresh.profile_id.isin(probe), "stops_per_40"] += 3
rescored = app.players_with_daily_stops(refresh).set_index("id", drop=False)
np.testing.assert_allclose(rescored.loc[probe, "stops_per_40"], stops.loc[probe] + 3)
assert not np.allclose(rescored.loc[probe, app.ARCHETYPE_V2_ORDER], matched.loc[probe, app.ARCHETYPE_V2_ORDER])
assert app._current_compare_profile_from_row(rescored.loc[probe[0]])["stops_per_40"] == stops.loc[probe[0]] + 3
np.testing.assert_allclose(app.d1_roster.set_index("id").loc[probe, "stops_per_40"], stops.loc[probe])
print("Verified daily Stops/40 for", stops.notna().sum(), "profiles, including archetype rescoring")
updated_pool = app.comparison_data(rescored.reset_index(drop=True), "Dec 27, 2026")
assert updated_pool["cache"] is not app.BUNDLED_COMPARISONS["cache"]
np.testing.assert_allclose(updated_pool["pool"].set_index("id").loc[probe, "stops_per_40"], stops.loc[probe] + 3)
assert "Dec 27, 2026" in str(app.make_triton_tracker_content([], updated_pool))
