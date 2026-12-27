"""Use one source per current player, never add overlapping season snapshots."""
from pathlib import Path
import pandas as pd


def apply_shooting(raw, snapshot):
    path = Path(snapshot).with_name("shooting-2027.csv")
    raw["shot_through"] = ""
    raw["shot_games"] = 0
    if not path.is_file():
        return
    shots = pd.read_csv(path, dtype={"pid": str}).set_index("pid", verify_integrity=True)
    shots = shots.reindex(raw.pid).set_axis(raw.index)
    counts = [f"pbp_{zone}_{stat}" for zone in ("rim", "mid", "three", "dunk")
              for stat in ("made", "missed", "assisted")]
    use = shots[counts].ge(0).all(axis=1) & shots.through.notna()
    attempts = {}
    for zone in ("rim", "mid", "three", "dunk"):
        made = shots[f"pbp_{zone}_made"]
        attempts[zone] = made + shots[f"pbp_{zone}_missed"]
        use &= shots[f"pbp_{zone}_assisted"].le(made)
    # Do not drop known attempts when the independent feed is running behind.
    use &= (attempts["rim"] + attempts["mid"]).ge(raw["2PA"])
    use &= attempts["three"].ge(raw["3PA"])
    raw.loc[use, counts] = shots.loc[use, counts]
    raw.loc[use, "shot_through"] = shots.loc[use, "through"]
    raw.loc[use, "shot_games"] = shots.loc[use, "games_with_attempts"].astype(int)
    total = attempts["rim"] + attempts["mid"] + attempts["three"]
    raw.loc[use, "total_known_fga"] = total[use]
    for zone in ("rim", "mid", "three"):
        raw.loc[use, zone + "_share"] = (attempts[zone] / total)[use]
    for zone in ("rim", "mid", "dunk"):
        raw.loc[use, zone + "_pct"] = (
            shots["pbp_" + zone + "_made"] / attempts[zone].replace(0, float("nan"))
        ).fillna(0)[use]
    raw.loc[use, "dunks_attempts"] = attempts["dunk"][use]
