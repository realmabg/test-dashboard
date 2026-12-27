"""Build current D-I shooting totals independently of the Torvik refresh."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ratings.projections.player_projections import projections_for_season, name_key

SEASON = 2027
KEY = ["contest_id", "player_1_id"]
ZONES = ("rim", "mid", "three", "dunk")
COUNTS = [f"pbp_{zone}_{stat}" for zone in ZONES for stat in ("made", "missed", "assisted")]


def classify(frame):
    """Empirical 2026-27 approximation. Dunks are a subset of rim attempts."""
    two = frame.shot_value.eq(2)
    finish = frame.event_type.isin(["Layup", "Dunk", "Tip In"])
    x, y = frame.shot_x.abs(), frame.shot_y
    located = np.isfinite(x) & np.isfinite(y)
    near = np.hypot(x, y - .25) <= 4.5
    # At this rounded NCAA location, ESPN's description disambiguates short jumpers.
    boundary = np.isclose(x, 2) & np.isclose(y, 4.4)
    short = frame.feet.le(4)
    rim = two & (finish | near | ((boundary | ~located) & short))
    unknown = two & ~finish & ~located & frame.feet.isna()
    result = pd.DataFrame(index=frame.index)
    for zone, mask in zip(ZONES, (rim, two & ~rim & ~unknown, ~two, two & frame.is_dunk)):
        result[f"pbp_{zone}_made"] = mask & frame.is_made_shot
        result[f"pbp_{zone}_missed"] = mask & ~frame.is_made_shot
        result[f"pbp_{zone}_assisted"] = mask & frame.is_made_shot & frame.assisted
    result["unknown"] = unknown
    return result


def build(folder):
    def read(file, columns):
        return pd.read_parquet(folder / (file + ".parquet"), columns=columns.split())
    teams = read("ncaa_mbb_team_ids", "id team season")
    if len(teams) < 300 or not teams.season.eq(SEASON).all():
        raise ValueError("Invalid Division I team list")
    names = teams.set_index(teams.id.astype(str)).team
    p = read("ncaa_mbb_pbp", """contest_id player_1_id player_1_clean_name game_date period clock
        event_type is_field_goal is_made_shot shot_value player_1 player_2 event_team_ncaa_team_id
        home_ncaa_team_id away_ncaa_team_id espn_game_id event_team_espn_team_id season""")
    p = p[p.is_field_goal & p.shot_value.isin([2, 3]) & p.home_ncaa_team_id.isin(names.index)
          & p.away_ncaa_team_id.isin(names.index) & p.season.eq(SEASON)].copy()
    p["date"] = pd.to_datetime(p.game_date, format="%m/%d/%Y")
    # The source sometimes publishes partial replays under a second contest ID.
    games = p.groupby(["date", "home_ncaa_team_id", "away_ncaa_team_id", "contest_id"]).size()
    games = games.reset_index(name="shots").sort_values(["shots", "contest_id"])
    keep = games.drop_duplicates(["date", "home_ncaa_team_id", "away_ncaa_team_id"], keep="last")
    p = p[p.contest_id.isin(keep.contest_id)].copy()
    p["team"] = p.event_team_ncaa_team_id.map(names)
    p["assisted"] = p.player_2.notna()
    p["is_dunk"] = p.event_type.eq("Dunk")
    p["name"] = p.player_1_clean_name.fillna(p.player_1).fillna("").map(name_key)
    # Match coordinates only when shot count and make/miss sequence agree for this shooter.
    shots = read("ncaa_mbb_shots", """contest_id shooter_player_id point_value period sec_left
        made shot_x shot_y season""").rename(columns={"shooter_player_id": "player_1_id"})
    shots = shots[shots.player_1_id.notna() & shots.point_value.eq(2) & shots.season.eq(SEASON)].sort_values(
        ["period", "sec_left"], ascending=[True, False], kind="stable")
    twos = p[p.shot_value.eq(2) & p.player_1_id.notna()].copy()
    twos["row"] = twos.index
    for f in (twos, shots):
        f["seq"] = f.groupby(KEY).cumcount()
        f["total"] = f.groupby(KEY).contest_id.transform("size")
    joined = twos.merge(shots, on=KEY + ["seq", "total"], validate="one_to_one")
    joined["ok"] = joined.made.eq(joined.is_made_shot)
    joined = joined[joined.groupby(KEY).ok.transform("all")].set_index("row")
    p[["shot_x", "shot_y"]] = joined[["shot_x", "shot_y"]]
    espn = read("espn", """game_id team_id shooter_player_name period_number clock_display_value
        scoring_play points_attempted text season""")
    espn = espn[(espn.points_attempted == 2) & (espn.season == SEASON)].copy()
    espn["name"] = espn.shooter_player_name.fillna("").map(name_key)
    espn["feet"] = pd.to_numeric(espn.text.str.extract(r"(\d+)-foot", expand=False), errors="coerce")
    for frame, game, team, clock in [(p,"espn_game_id","event_team_espn_team_id","clock"),
                                      (espn,"game_id","team_id","clock_display_value")]:
        frame["event"] = pd.to_numeric(frame[game], errors="coerce")
        frame["club"] = pd.to_numeric(frame[team], errors="coerce")
        frame["time"] = frame[clock].str.lstrip("0")
    espn = espn.rename(columns={"period_number":"period", "scoring_play":"is_made_shot"})
    keys = ["event", "club", "period", "time", "name", "is_made_shot"]
    espn = espn[~espn.duplicated(keys, keep=False) & espn.name.ne("")].dropna(subset=keys)
    p = p.join(espn.set_index(keys).feet, on=keys)
    p.loc[p.duplicated(keys, keep=False), "feet"] = np.nan
    lookup = projections_for_season(SEASON)["names"]
    people = p[["team", "name"]].drop_duplicates().copy()
    people["pid"] = [lookup.get(t, {}).get(n) for t,n in zip(people.team, people.name)]
    p = p.merge(people, on=["team","name"], how="left", validate="many_to_one")
    stats = classify(p)
    stats["pid"] = p.pid
    totals = stats.groupby("pid").sum()
    # Reject ambiguous player matches or incomplete location data for the whole profile.
    ids = p.groupby("pid").player_1_id.nunique()
    totals = totals[ids.eq(1) & totals.unknown.eq(0)].drop(columns="unknown").astype(int)
    totals.index = totals.index.astype(int)
    totals["games_with_attempts"] = p.groupby("pid").contest_id.nunique()
    totals["last_attempt"] = p.groupby("pid").date.max().dt.strftime("%Y-%m-%d")
    totals["through"] = p.date.max().date().isoformat()
    totals["games"] = p.contest_id.nunique()
    print(len(totals), "profiles,", len(p), "attempts,", stats.unknown.sum(), "unlocated,",
          p.pid.isna().sum(), "unmatched attempts,", p.date.max(), p.contest_id.nunique(), "games")
    return totals


if __name__ == "__main__":
    output = ROOT / "data/current/shooting-2027.csv"
    totals = build(Path(sys.argv[1]))
    if len(totals) < 3000 or totals.games.iloc[0] < 2000:
        raise ValueError("Incomplete season feed")
    if output.exists():
        old = pd.read_csv(output, index_col="pid")
        if totals.through.max() < old.through.max() or totals.games.max() < old.games.max():
            raise ValueError("Coverage went backwards")
        if len(totals) < .98 * len(old):
            raise ValueError("Unexpected loss of player coverage")
        # Retain the last complete player record if one shot is unresolved today.
        attempts = [c for c in COUNTS if "dunk" not in c and "assisted" not in c]
        preserve = old[attempts].sum(axis=1) > totals[attempts].sum(axis=1).reindex(old.index, fill_value=0)
        totals = pd.concat([totals.drop(index=old.index[preserve], errors="ignore"), old[preserve]]).sort_index()
    totals.to_csv(output)
