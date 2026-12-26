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
assert "PORPAG" not in modal and "Torvik Shot Profile" in modal
assert "tracked attempts" in modal and "nan vs avg" not in modal
assert modal.count('class="stat-cell"') == 24
print("Matched", len(linked), "of", len(ratings), "ratings to D-I profiles")
