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
from ratings.page.profile_stats import profile_stats, profile_display
profiles = app.d1_df
ratings["profile_id"] = linked_profile_ids(
    list(zip(ratings.player_name, ratings.team)), 2027, profiles, app.normalize_team_lookup_key,
    projections_for_season(2027)["names"])
stats = profile_stats(ratings)
print("Matched D-I profiles", len(stats[0]), "of", len(profiles), flush=True)
assert len(stats[0]) > 0.95 * len(profiles)
sample = ratings[ratings.profile_id.isin(stats[0].index) & ratings.actual_three.notna()].iloc[0]
original = profiles.loc[profiles.id == sample.profile_id].iloc[0]
display, means, note = profile_display(original, app.d1_league_avg, stats, app.D1["retrieved_at"].tz_convert("America/Los_Angeles").date())
assert display.ppg == sample.ppg and display.tp == sample.actual_three
assert display.gp == sample.bpm_games and display.mpg == sample.bpm_minutes / sample.bpm_games
assert display.tov_pct == 100 * sample.actual_personal_tov
assert "Ratings through" in note and "Torvik" in note
assert means["ppg"] == ratings.loc[ratings.bpm.notna(), "ppg"].mean()
modal = str(app.make_detail_modal(sample.profile_id, profiles, app.d1_league_avg, app.d1_similar_to, "D-I", set(), profile_data=stats))
assert note in modal and "nan vs avg" not in modal
assert profile_display(original, app.d1_league_avg, None, "snapshot")[0] is original
print("Ratings profile checks passed")

# Per-game totals are distinct from per-possession efficiency fields.
expanded = ratings.assign(tpg=1.2, pfpg=2.0, spg=0.8, bpg=0.3, pf_per_40=3.1)
extra, _, note = profile_display(original, app.d1_league_avg, profile_stats(expanded), "snapshot")
assert extra.tov == 1.2 and extra.pf == 2.0 and extra.spg == 0.8 and extra.bpg == 0.3
assert extra.pf_per_40 == 3.1 and "PF/40" not in note
