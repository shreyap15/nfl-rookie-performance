"""Run with python -m data.audit from the project root."""
import json
from pathlib import Path

from .data_load import load_small_tables

DRILLS = ["ten_yd_split", "forty", "vertical", "broad_jump", "three_cone",
          "short_shuttle", "bench_reps"]
OUTPUT = Path(__file__).resolve().parents[1] / "summaries" / "coverage.json"


def coverage(tables):
    players = tables["players"]
    ids = players["nfl_id"].dropna().unique()
    combine = tables["combine_results"]
    combine = combine[combine.nfl_id.isin(ids)]
    outcomes = tables["player_career_successes"].set_index("nfl_id")
    if not outcomes.index.is_unique:
        raise ValueError("Expected one career record per nfl_id")
    matched = outcomes.reindex(ids)
    snaps = matched[["career_offensive_snaps", "career_defensive_snaps",
                     "career_special_teams_snaps"]]
    return {
        "unique_players": len(ids),
        "players_by_nfl_position": players.groupby("nfl_position").nfl_id.nunique().to_dict(),
        "players_by_combine_position": combine.groupby("combine_position").nfl_id.nunique().to_dict(),
        "drill_attempts": {
            "individual_attempt_counts": None,
            "note": "Combine results do not distinguish repeated attempts.",
            "players_with_recorded_result": {
                drill: int(combine.loc[combine[drill].notna(), "nfl_id"].nunique())
                for drill in DRILLS
            },
        },
        "nfl_outcomes": {
            "matched_players": len(matched.index.intersection(outcomes.index)),
            "players_with_any_outcome": int(matched.notna().any(axis=1).sum()),
            "players_with_all_outcomes": int(matched.notna().all(axis=1).sum()),
            "players_active_in_a_game": int(matched.career_games_active.gt(0).sum()),
            "players_with_snaps": int(snaps.gt(0).any(axis=1).sum()),
        },
        "tables": {
            name: {"rows": len(df), "missing_by_column": df.isna().sum().to_dict()}
            for name, df in tables.items()
        },
    }


if __name__ == "__main__":
    report = coverage(load_small_tables())
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(OUTPUT)
