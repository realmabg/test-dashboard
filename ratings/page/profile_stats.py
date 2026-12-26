"""Per-session profile values from accepted Ratings boxes, independent of board filters."""
import pandas as pd

EXTRA = {"tpg": ("tov", "TOV"), "pfpg": ("pf", "FOUL"), "spg": ("spg", "STL"),
         "bpg": ("bpg", "BLK"), "pf_per_40": ("pf_per_40", "PF/40")}


def profile_stats(board):
    if board is None or board.empty or "efficiency_through_date" not in board:
        return None
    def number(key):
        return pd.to_numeric(board.get(key, pd.Series(index=board.index, dtype=float)), errors="coerce")

    games = number("bpm_games")
    valid = games.gt(0) & number("bpm").notna() & board["efficiency_through_date"].notna()
    if not valid.any():
        return None
    values = pd.DataFrame({
        "gp": games, "mpg": number("bpm_minutes") / games.where(games.gt(0)),
        **{key: number(key) for key in ("bpm", "ppg", "rpg", "apg")},
        "tp": number("actual_three"), "ft": number("actual_ft"), "usg": number("actual_usage"),
        "ftr": number("actual_ftr") * 100,
        **{key + "_pct": number("actual_" + key) * 100 for key in ("ast", "orb", "drb", "stl", "blk")},
        "tov_pct": number("actual_personal_tov") * 100,
    })
    share = number("actual_share")
    two = number("actual_two").mask(share.eq(1), 0) * (1 - share)
    three = values.tp.mask(share.eq(0), 0) * share
    values["fg"] = two + three
    values["efg"] = two + 1.5 * three
    for source, (key, _) in EXTRA.items():
        values[key] = number(source)
    averages = values.loc[valid].mean()
    unique = board.profile_id.notna() & ~board.profile_id.duplicated(keep=False)
    values.index = board.profile_id
    return values.loc[(valid & unique).to_numpy()], averages, board.efficiency_through_date[valid].iloc[0]


def profile_display(row, averages, stats, snapshot_date):
    if stats is None or row["id"] not in stats[0].index:
        return row, averages, f"Torvik snapshot · {snapshot_date} · No unique Ratings box score match"
    values, means, cutoff = stats
    live = values.loc[row["id"]]
    row = row.copy()
    averages = averages.copy()
    fallback = ["PORPAG", "TS%", "assisted shots", "shot locations", "archetypes"]
    for source, (key, label) in EXTRA.items():
        if pd.isna(live[key]):
            fallback.append(label)
    for key, value in live.items():
        if pd.notna(value):
            row[key] = value
            averages[key] = means[key]
        elif key not in {item[0] for item in EXTRA.values()}:
            row[key] = float("nan")
    note = f"Ratings through {cutoff} · Torvik snapshot {snapshot_date} for " + ", ".join(fallback)
    return row, averages, note
