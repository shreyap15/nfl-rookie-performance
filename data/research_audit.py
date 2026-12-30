"""Regular-season feasibility audit. Run as python -m data.research_audit."""
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

from .data_load import data_dir, load_small_tables

OUT = Path(__file__).resolve().parents[1] / "audit"
ID = "nfl_id"
PLAY = ["game_id", "play_id"]
KEY = PLAY + [ID]
POS = "nfl_position"
YEAR = "draft_year"
DRILL = "drill"
BLOCK = ["pressure_allowed", "peak_pressure_probability_allowed", "dropback_duration"]
PRESS = ["time_to_pressure", "quick_pressure"]
CATS = ["route_ran", "team_coverage_man_zone", "team_coverage_type"]
MEASURES = BLOCK + PRESS + ["player_get_off", "separation_at_pass_forward"] + CATS
TESTS = ["short_shuttle", "three_cone", "forty"]
LEVELS = [1, 20, 50, 100]


def save(name, rows):
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.5g")
    return df


def quantiles(values, prefix):
    return {f"{prefix}_p{q}": values.quantile(q / 100) for q in (10, 25, 50, 75, 90)}


def physical(root, roster):
    frames = pd.read_csv(root / "combine_tracking.csv")
    f = frames.loc[frames.entity_type.eq("PLAYER")].copy()
    assert f[ID].isin(roster[ID]).all()
    assert f[YEAR].eq(f[ID].map(roster.set_index(ID)[YEAR])).all()
    name = f.drill_name.str.replace("-", "_", regex=False).replace({
        "LINE": "LINE_DRILL",
        "OVER_THE_SHOULDER_ADJUST": "OVER_SHOULDER_ADJUST",
        "SPEED_OUT_LEFT": "SPEED_OUT_ROUTE_LEFT",
    })
    group = f.drill_type.str.removeprefix("SKILL_DRILLS_")
    f[DRILL] = (group + "/" + name).where(group != name, name)
    f["time"] = pd.to_datetime(f.time, errors="coerce")
    keys = [DRILL, ID, "event_id"]
    assert f[keys].notna().all().all()
    f = f.sort_values(keys + ["time"])
    clips = f.groupby(keys)
    delta = clips.time.diff().dt.total_seconds()
    f["gap"] = delta.notna() & delta.ne(.1)
    f["missing_xy"] = f.x.isna() | f.y.isna()
    f["invalid_xy"] = ~f.missing_xy & (~f.x.between(-20, 140) | ~f.y.between(-20, 74))
    f["missing_s"] = f.s.isna()
    f["invalid_s"] = ~f.missing_s & ~f.s.between(0, 13)
    f["jump"] = np.hypot(clips.x.diff(), clips.y.diff()).gt(1.5) & delta.eq(.1)
    f["still"] = f.s.lt(.5)
    flags = ["gap", "missing_xy", "invalid_xy", "missing_s", "invalid_s", "jump"]
    f["bad"] = f[flags].any(axis=1) | f.time.isna()
    attempts = clips.agg(start=("time", "min"), end=("time", "max"),
                         bad=("bad", "any"), still=("still", "mean"),
                         gaps=("gap", "sum")).reset_index()
    attempts["seconds"] = (attempts.end - attempts.start).dt.total_seconds()
    typical = attempts.groupby(DRILL).seconds.transform("median")
    attempts["short"] = attempts.seconds.lt((typical / 2).clip(lower=1))
    attempts["valid"] = ~attempts.bad & ~attempts.short & attempts.still.lt(.9)
    valid = attempts.loc[attempts.valid, [DRILL, ID]].drop_duplicates()
    rows = []
    for drill, a in attempts.groupby(DRILL):
        part = f.loc[f[DRILL].eq(drill)]
        n = a.groupby(ID).size()
        rows.append(dict(drill=drill, raw_names="|".join(sorted(part.drill_name.unique())),
                         players=len(n), valid_players=a.loc[a.valid, ID].nunique(),
                         attempts=len(a), valid_attempts=a.valid.sum(), frames=len(part),
                         **quantiles(n, "attempts"), max_attempts=n.max(),
                         **quantiles(a.seconds, "seconds"), still_pct=100*part.still.mean(),
                         short_clips=a.short.sum(), mostly_still=a.still.ge(.9).sum(),
                         discontinuous_clips=a.gaps.gt(0).sum(), missing_time=part.time.isna().sum(),
                         **part[flags].sum().to_dict()))
    save("physical", rows)
    return valid


def overlap(roster, valid):
    # Use all players in the Combine group, including those without any clip.
    rows = []
    for drill, subset in valid.groupby(DRILL):
        if "/" not in drill:
            continue
        group = drill.split("/")[0]
        participants = valid.loc[valid.drill.str.startswith(group + "/"), ID]
        population = roster[roster.combine_position.eq(group) | roster[ID].isin(participants)]
        for pos, part in [("ALL", population), *population.groupby(POS)]:
            has = part[ID].isin(subset[ID])
            for test in TESTS:
                missing = part[test].isna()
                rows.append(dict(drill=drill, position=pos, test=test, players=len(part),
                                 missing_valid=(missing & has).sum(),
                                 missing_no_valid=(missing & ~has).sum(),
                                 observed_valid=(~missing & has).sum(),
                                 observed_no_valid=(~missing & ~has).sum()))
    save("overlap", rows)


def samples(roster, valid, counts):
    # One record per distinct player and drill before expanding to strata.
    joined = valid.merge(roster[[ID, POS, YEAR]], on=ID, validate="m:1").join(counts, on=ID)
    indicators = pd.concat([joined[MEASURES].ge(k).add_suffix(f"_n{k}")
                            for k in LEVELS], axis=1)
    parts = []
    for dims in ([], [YEAR], [POS], [YEAR, POS]):
        fields = [DRILL] + dims
        grouped = indicators.groupby([joined[c] for c in fields])
        table = grouped.sum()
        table["valid_players"] = grouped.size()
        parts.append(table.reset_index())
    wide = pd.concat(parts, ignore_index=True)
    wide[YEAR] = wide[YEAR].astype("Int64").astype("string").fillna("ALL")
    wide[POS] = wide[POS].fillna("ALL")
    return save("samples", wide[[DRILL, YEAR, POS, "valid_players"] +
                                [f"{m}_n{k}" for m in MEASURES for k in LEVELS]])


def outcomes(pp, positions=None):
    groups = pp.groupby(POS).groups
    if positions is None:
        positions = sorted(groups)
    offense = pp.team_abbr.eq(pp.possession_team)
    defense = ~offense
    forward = pp.pass_result.isin(["C", "I", "IN"])
    pressure = pp[PRESS].notna().any(axis=1)
    blocker = pp.pass_rushers_encountered.notna()
    route = pp.route_ran.notna()
    rows, categories, counts = [], [], {}
    for m in MEASURES:
        observed = pp[m].notna()
        # Independent role tags where available. No assumed negatives for
        # unmarked rushers, routes or plays with unknown coverage.
        if m in BLOCK:
            impossible, evidence = defense, blocker
        elif m in PRESS:
            impossible, evidence = offense, pressure
        elif m == "player_get_off":
            impossible, evidence = offense, observed
        elif m == "route_ran":
            impossible, evidence = defense, pp.separation_at_pass_forward.notna()
        elif m == "separation_at_pass_forward":
            impossible = defense | pp.pass_result.isin(["S", "R"])
            evidence = route & forward
        else:
            impossible = pd.Series(False, index=pp.index)
            evidence = pp[CATS[1:]].notna().any(axis=1)
        eligible = (evidence | observed) & ~impossible
        usable = eligible & observed
        counts[m] = pp.loc[usable].groupby(ID).size()
        flags = pd.DataFrame(dict(eligible=eligible, usable=usable, null=~observed,
                                  eligible_null=eligible & ~observed,
                                  ineligible=impossible, conflicting=impossible & observed,
                                  unknown=~eligible & ~impossible))
        for pos in positions:
            idx = groups.get(pos, pp.index[:0])
            part = flags.loc[idx]
            valid = pp.loc[part.index[part.usable], [ID, "game_id", m]]
            values = valid[m]
            binary = m in ("pressure_allowed", "quick_pressure")
            if m in CATS:
                for label, n in values.value_counts().items():
                    categories.append(dict(position=pos, outcome=m, category=label,
                                           plays=n, share=n/len(values)))
            numeric = m not in CATS
            zeros = values.eq(0).sum() if numeric else None
            positive = values.gt(0) if numeric else None
            rows.append(dict(position=pos, outcome=m, player_plays=len(idx),
                             **part.sum().to_dict(),
                             eligible_players=pp.loc[part.index[part.eligible], ID].nunique(),
                             measured_players=valid[ID].nunique(), unique_games=valid.game_id.nunique(),
                             **quantiles(valid.groupby(ID).size(), "plays"),
                             zeros=zeros, positive=positive.sum() if numeric else None,
                             positive_share=positive.mean() if numeric else None,
                             event_players=valid.loc[positive, ID].nunique() if binary else None,
                             median_value=values.median() if numeric and len(values) else None))
    save("categories", categories)
    save("outcomes", rows)
    return pd.DataFrame(counts).fillna(0)


def read_plays(root, games, roster):
    cols = KEY + MEASURES + ["team_abbr", "possession_team", "pass_result",
                             "pass_rushers_encountered", "play_nullified_by_penalty"]
    pp = pd.read_csv(root / "player_play.csv", usecols=cols, low_memory=False)
    assert pp.game_id.isin(games.game_id).all()
    pp = pp.merge(games.loc[games.season_type.eq("REG"), ["game_id", "season"]],
                  validate="m:1")
    assert pp[KEY + ["team_abbr", "possession_team"]].notna().all().all()
    assert not pp.duplicated(KEY).any()
    assert pp[ID].isin(roster[ID]).all()
    return pp.merge(roster[[ID, POS, YEAR]], on=ID, validate="m:1")


def tracking(root, games, roster, pp):
    rows, events, missing, checks = [], [], [], []
    all_players = set()
    for season, g in games[games.season_type.eq("REG")].groupby("season"):
        raw = pl.read_csv(root / f"game_tracking_{season}.csv", null_values="NA",
                          infer_schema_length=10000)
        assert set(raw["game_id"].unique()) <= set(games.game_id)
        frames = raw.filter(pl.col("game_id").is_in(g.game_id.tolist()))
        del raw
        missing.append(dict(season=season, frames=frames.height, **frames.null_count().row(0, named=True)))
        for e in frames.filter(pl.col("event").is_not_null()).group_by("event").agg(
            pl.len().alias("frames"), pl.struct(PLAY).n_unique().alias("plays"),
            pl.struct(KEY).n_unique().alias("player_plays")
        ).sort("event").to_dicts():
            events.append(dict(season=season, **e))
        t = frames.group_by(KEY).agg(pl.len().alias("frames"),
                                     pl.col("time").n_unique().alias("ticks"),
                                     pl.col("event").eq("ball_snap").any().alias("snap"),
                                     pl.col("event").eq("pass_forward").any().alias("pass_frame"),
                                     pl.any_horizontal(pl.col("x","y","s").is_null()).any().alias("missing_motion"))
        lengths = t.group_by(PLAY).agg(pl.col("frames").n_unique().alias("lengths"))
        play_frames = frames.group_by(PLAY).agg(pl.col("time").n_unique().alias("timestamps"))
        del frames
        t = t.sort(KEY).to_pandas()
        all_players.update(t[ID].dropna())
        season_pp = pp.loc[pp.season.eq(season)]
        both = season_pp[KEY + ["team_abbr"]].merge(t, on=KEY, how="outer",
                                                     validate="1:1", indicator=True)
        both = both.merge(roster[[ID, POS, YEAR]], on=ID, how="left", validate="m:1")
        matched = both[both._merge.eq("both")]
        play_groups = both.groupby(PLAY)
        no_pp = play_groups.team_abbr.transform("count").eq(0)
        no_tracking = play_groups.frames.transform("count").eq(0)
        teams = matched.groupby(PLAY).team_abbr.nunique()
        paired = matched.merge(teams.rename("clubs"), on=PLAY, validate="m:1")
        both_sides = paired[paired.clubs.eq(2)]
        checks.append(dict(season=season, tracked_players=t[ID].nunique(),
                           tracked_plays=len(play_frames), tracked_player_plays=len(t),
                           pp_only=both._merge.eq("left_only").sum(),
                           tracking_only=both._merge.eq("right_only").sum(), matched=len(matched),
                           tracking_rows_without_pp_play=no_pp.sum(),
                           pp_rows_without_tracked_play=no_tracking.sum(),
                           unknown_player=both[POS].isna().sum(),
                           two_teams=teams.eq(2).sum(),
                           player_plays_with_opponent=len(both_sides),
                           max_tracked_players=t.groupby(PLAY).size().max(),
                           unequal_lengths=lengths.filter(pl.col("lengths") > 1).height,
                           duplicate_times=int((t.frames-t.ticks).sum()),
                           nullified=season_pp.play_nullified_by_penalty.eq("Y").sum(),
                           **quantiles(play_frames["timestamps"].to_pandas(), "play_ticks")))
        for dims in ([POS], [POS, YEAR]):
            for labels, part in both.groupby(dims):
                tracked = part[part.frames.notna()]
                base = part[part.team_abbr.notna()]
                found = base[base.frames.notna()]
                rows.append(dict(season=season, position=labels[0],
                                 draft_year=labels[1] if len(labels)>1 else "ALL",
                                 pp_players=base[ID].nunique(), tracked_players=tracked[ID].nunique(),
                                 player_rate=found[ID].nunique()/base[ID].nunique() if len(base) else None,
                                 pp=len(base), matched=len(found), tracked=len(tracked),
                                 pp_rate=len(found)/len(base) if len(base) else None,
                                 plays=len(tracked[PLAY].drop_duplicates()),
                                 snap=tracked.snap.sum(), pass_frame=tracked.pass_frame.sum(),
                                 missing_motion=tracked.missing_motion.sum(),
                                 **quantiles(tracked.frames, "frames")))
    for row in checks:
        row["all_seasons_distinct_players"] = len(all_players)
    save("events", events)
    save("frames", missing)
    save("tracking", rows)
    return save("consistency", checks)


def highlights(table, checks):
    """Render selected questions from the same aggregate counts as the CSVs."""
    questions = [
        ("OL/PASS_PRO_MIRROR_DRILL", "ALL", "pressure_allowed"),
        ("OL/PASS_PRO_MIRROR_DRILL", "ALL", "peak_pressure_probability_allowed"),
        ("OL/PASS_PRO_MIRROR_DRILL", "T", "pressure_allowed"),
        ("OL/PASS_PRO_MIRROR_DRILL", "G", "pressure_allowed"),
        ("DL/PASS_RUSH_DRILL", "ALL", "player_get_off"),
        ("DL/PASS_RUSH_DRILL", "ALL", "quick_pressure"),
        ("DL/PASS_RUSH_DRILL", "ALL", "time_to_pressure"),
        ("WR/GAUNTLET_DRILL", "WR", "separation_at_pass_forward"),
        ("WR/SLANT_ROUTE_LEFT", "WR", "route_ran"),
        ("TE/GAUNTLET_DRILL", "TE", "separation_at_pass_forward"),
        ("DB/W_DRILL", "CB", "team_coverage_type"),
    ]
    lines = [
        "# Selected feasibility counts",
        "",
        "Each threshold counts distinct players, pooled across regular seasons.",
        "The last column splits the 100+ group by draft year in chronological order.",
        "",
        "| Drill | NFL position | Measure | Valid | 1+ | 20+ | 50+ | 100+ | 2023 / 24 / 25 |",
        "|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    indexed = table.set_index([DRILL, POS, YEAR])
    for drill, pos, measure in questions:
        if (drill, pos, "ALL") not in indexed.index:
            continue
        row = indexed.loc[(drill, pos, "ALL")]
        by_year = indexed[f"{measure}_n100"]
        split = " / ".join(str(by_year.get((drill, pos, str(y)), 0)) for y in range(2023, 2026))
        cells = [drill, pos, measure, row.valid_players, *[row[f"{measure}_n{k}"] for k in LEVELS], split]
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    lines += [
        "", "## Regular-season tracking", "",
        f"Across seasons, {checks.all_seasons_distinct_players.iloc[0]} distinct players were tracked.",
        "Match counts include nullified plays. Both clubs requires a matched player on each side.",
        "",
        "| Season | Players | Plays | Median ticks | Matched player-plays | Untracked | Tracking only | Both clubs on play |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for c in checks.itertuples():
        lines.append(f"| {c.season} | {c.tracked_players} | {c.tracked_plays:,} | "
                     f"{c.play_ticks_p50:g} | {c.matched:,} | {c.pp_only:,} | "
                     f"{c.tracking_only:,} | {c.two_teams:,} |")
    (OUT / "tables.md").write_text("\n".join(lines) + "\n")


def main():
    root = data_dir()
    tables = load_small_tables()
    roster = tables["players"].merge(tables["combine_results"], on=[ID, YEAR], validate="1:1")
    assert len(roster) == len(tables["players"]) == roster[ID].nunique()
    OUT.mkdir(exist_ok=True)
    valid = physical(root, roster)
    overlap(roster, valid)
    pp = read_plays(root, tables["games"], roster)
    counts = outcomes(pp[pp.play_nullified_by_penalty.eq("N")], sorted(roster[POS].unique()))
    table = samples(roster, valid, counts)
    checks = tracking(root, tables["games"], roster, pp)
    highlights(table, checks)


if __name__ == "__main__":
    main()
