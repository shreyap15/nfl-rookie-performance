"""Synthetic checks for audit denominators. No competition files required."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from data import research_audit as audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        out = patch.object(audit, "OUT", self.root)
        out.start()
        self.addCleanup(out.stop)

    def test_pressure_denominators(self):
        pp = pd.DataFrame(index=range(5), columns=audit.MEASURES)
        pp["game_id"] = 1
        pp["nfl_id"] = [1, 1, 1, 2, 2]
        pp["nfl_position"] = "G"
        pp["possession_team"] = "A"
        pp["team_abbr"] = ["A", "A", "A", "B", "B"]
        pp["pass_result"] = "C"
        pp["pass_rushers_encountered"] = [0, 1, None, None, None]
        pp["pressure_allowed"] = [False, None, None, None, None]
        pp["time_to_pressure"] = [None, None, None, 3, None]
        counts = audit.outcomes(pp)
        self.assertEqual(counts.loc[1, "pressure_allowed"], 1)
        report = pd.read_csv(self.root / "outcomes.csv").set_index("outcome")
        cols = ["zeros", "eligible_null", "unknown", "ineligible"]
        self.assertEqual(report.loc["pressure_allowed", cols].tolist(), [1, 1, 1, 2])
        self.assertEqual(report.loc["quick_pressure", "eligible_null"], 1)

    def test_clip_integrity(self):
        frames = []
        for i, name in enumerate(["PASS_PRO-MIRROR_DRILL", "PASS_PRO_MIRROR_DRILL",
                                  "PASS_PRO_MIRROR_DRILL"]):
            for tick in range(20):
                if i == 2 and tick == 5:
                    continue
                frames.append(dict(event_id=i, nfl_id=i+1, draft_year=2023, entity_type="PLAYER",
                                   time=pd.Timestamp("2023-01-01")+pd.Timedelta(milliseconds=100*tick),
                                   drill_name=name, drill_type="SKILL_DRILLS_OL", x=2, y=3, s=1))
        df = pd.DataFrame(frames)
        df.to_csv(self.root / "combine_tracking.csv", index=False)
        roster = df[["nfl_id", "draft_year"]].drop_duplicates()
        valid = audit.physical(self.root, roster)
        self.assertEqual(valid.drill.nunique(), 1)
        self.assertEqual(set(valid.nfl_id), {1, 2})

    def test_distinct_player_thresholds(self):
        roster = pd.DataFrame(dict(nfl_id=[1, 2, 3], nfl_position=["G", "G", "T"],
                                   draft_year=[2023, 2024, 2024]))
        valid = roster[["nfl_id"]].assign(drill="mirror")
        counts = pd.DataFrame({m: [20, 100] for m in audit.MEASURES}, index=[1, 2])
        table = audit.samples(roster, valid, counts)
        total = table.query('draft_year == "ALL" and nfl_position == "ALL"').iloc[0]
        self.assertEqual([total[f"route_ran_n{k}"] for k in audit.LEVELS], [2, 2, 1, 1])
        self.assertEqual(total.valid_players, 3)

    def test_tracking_keys_and_opponents(self):
        # Same play number in two games. Only the first has both teams tracked.
        roster = pd.DataFrame(dict(nfl_id=[1, 2], nfl_position=["G", "DE"],
                                   draft_year=[2023, 2023]))
        games = pd.DataFrame(dict(game_id=[11, 12], season=[2023, 2023],
                                  season_type=["REG", "REG"]))
        pp = pd.DataFrame(dict(game_id=[11, 11, 12], play_id=5, nfl_id=[1, 2, 1],
                               team_abbr=["A", "B", "A"], season=2023,
                               play_nullified_by_penalty="N"))
        frames = pp[audit.KEY].copy()
        frames.loc[2, "nfl_id"] = 2
        frames.assign(time="12:00", event="ball_snap", x=1, y=2, s=0).to_csv(
            self.root / "game_tracking_2023.csv", index=False)
        check = audit.tracking(self.root, games, roster, pp).iloc[0]
        self.assertEqual(check.two_teams, 1)
        self.assertEqual(check.matched, 2)
        self.assertEqual(check.pp_only, 1)
        self.assertEqual(check.tracking_only, 1)
        self.assertEqual(check.pp_rows_without_tracked_play, 0)
