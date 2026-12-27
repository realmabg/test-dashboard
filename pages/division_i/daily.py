"""Apply season totals after the frozen archetypes and shot profiles are built."""
import numpy as np
import pandas as pd

# D-I sliders store some percentages as points and others as fractions.
DIRECT = dict(ppg="ppg", rpg="rpg", apg="apg", spg="spg", bpg="bpg", tov="topg",
              pf="pfpg", fg="fg", efg="efg", ts="ts", tp="actual_three", ft="actual_ft",
              two_pct="actual_two", three_share="actual_share", usg="actual_usage",
              orb="orpg", drb="drpg")
POINTS = dict(ftr="actual_ftr", orb_pct="actual_orb", drb_pct="actual_drb", ast_pct="actual_ast",
              tov_pct="actual_personal_tov", stl_pct="actual_stl", blk_pct="actual_blk",
              **{"3P_per_100_team_pos": "actual_three_freq"})


def aligned_feed(roster, board):
    ids = board["profile_id"]
    valid = ids.notna() & ids.ne("") & ~ids.duplicated(keep=False)
    feed = board.loc[valid].set_index("profile_id").reindex(roster["id"])
    feed.index = roster.index
    return feed


def daily_stops(roster, feed):
    """Retain the snapshot only for players without a verified daily value."""
    stops = pd.to_numeric(feed["stops_per_40"], errors="coerce")
    valid = feed["bpm_games"].gt(0) & feed["bpm_minutes"].gt(0) & np.isfinite(stops)
    return stops.where(valid, roster["stops_per_40"])


def daily_players(roster, board):
    result = roster.copy()
    feed = aligned_feed(roster, board)
    result["stops_per_40"] = daily_stops(roster, feed)
    games = pd.to_numeric(feed["bpm_games"], errors="coerce")
    matched = games.gt(0) & feed["ppg"].notna()
    result["daily_box"] = matched
    for col in ("epm", "bpm", "rapm"):
        result[col] = pd.to_numeric(feed[col], errors="coerce")
    for col, key in {**DIRECT, **POINTS}.items():
        if key in feed:
            values = pd.to_numeric(feed[key], errors="coerce")
            result[col] = (values * (100 if col in POINTS else 1)).where(matched, roster[col])
    result["tracking_gp"] = roster["gp"]
    result["gp"] = games.where(matched, roster["gp"]).astype(int)
    mpg = feed["bpm_minutes"] / games.where(matched)
    result["mpg"] = mpg.where(matched, roster["mpg"])
    result["low_sample_size"] = result["gp"].lt(5) | result["mpg"].lt(10)
    ratio = result["apg"] / result["tov"].replace(0, np.nan)
    result["ast_tov"] = ratio.where(matched, roster["ast_tov"])
    for key, source in (("pts", "ppg"), ("reb", "rpg"), ("ast", "apg"), ("stl", "spg"),
                        ("blk", "bpg"), ("tov", "tov"), ("pf", "pf")):
        col = key + "_per_40"
        result[col] = (40 * result[source] / mpg.where(mpg.gt(0))).where(matched, roster[col])
    return result
