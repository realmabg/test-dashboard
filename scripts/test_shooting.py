import unittest

import pandas as pd

from scripts.build_shooting import classify, COUNTS
from pages.division_i.shooting import apply_shooting
from pathlib import Path
from tempfile import TemporaryDirectory


class ShootingTests(unittest.TestCase):
    def test_rim_rule_and_assisted_makes(self):
        rows = pd.DataFrame([
            ("Dunk", 9, 3, None), ("Layup", 8, 4, None), ("Tip In", 5, 5, None),
            ("Hook", 2, 2, None), ("Hook", 0, 7, 7), ("Two Point Jumper", 2, 4.4, 4),
            ("Two Point Jumper", -2, 4.4, 5), ("Three Point Jumper", 0, 0, None),
            ("Two Point Jumper", None, None, 3), ("Hook", None, None, None),
        ], columns=["event_type", "shot_x", "shot_y", "feet"])
        rows["is_dunk"] = rows.event_type.eq("Dunk")
        rows["shot_value"] = 2
        rows.loc[7, "shot_value"] = 3
        rows["is_made_shot"] = rows.index != 4
        rows["assisted"] = True
        out = classify(rows)
        self.assertEqual(out.index[out.pbp_rim_made].tolist(), [0,1,2,3,5,8])
        self.assertEqual(out.pbp_dunk_made.sum(), 1)
        self.assertEqual(out.pbp_mid_assisted.sum(), 1)
        self.assertTrue(out.loc[4, "pbp_mid_missed"])
        self.assertTrue(out.loc[7, "pbp_three_made"])
        self.assertTrue(out.loc[9, "unknown"])

    def test_incomplete_or_missing_player_keeps_snapshot(self):
        with TemporaryDirectory() as tmp:
            raw = pd.DataFrame({"pid":["1","2","3"],"2PA":[1,2,1],"3PA":[0,0,0]})
            for name in COUNTS:
                raw[name] = 0
            raw["pbp_mid_made"] = [1,2,1]
            shots = raw.loc[:1, ["pid"] + COUNTS].copy()
            shots["pbp_mid_made"] = 0
            shots["pbp_rim_made"] = 1
            shots["pbp_dunk_made"] = 1
            shots["through"] = "2026-12-23"
            shots["games_with_attempts"] = 1
            shots.to_csv(Path(tmp)/"shooting-2027.csv", index=False)
            apply_shooting(raw, Path(tmp)/"sample.csv")
            self.assertEqual(raw.pbp_mid_made.tolist(), [0,2,1])
            self.assertEqual(raw.shot_through.tolist(), ["2026-12-23","",""])
            self.assertEqual(raw.total_known_fga.iloc[0], 1)
