# Which Combine questions have enough NFL observations?

Start with **offensive line mirror movement and pressure allowed**, **defensive
line pass-rush movement and get-off**, and **wide receiver gauntlet movement and
separation**. These have the strongest combination of independent players and
repeated observations among the questions below. They warrant exploratory
analysis. Counts alone cannot establish statistical power or measurement validity.

[Selected counts and year splits](tables.md) · [All drill and outcome combinations](samples.csv) · [Definitions and file guide](methods.md)

| Question | Players with 100+ measured plays | Main limitation |
|---|---:|---|
| OL mirror and pressure allowed | 66 | Only 8 centers, 29 guards and 29 tackles. Account for role and time in protection. |
| DL pass rush and get-off | 66 | Get-off is also recorded on non-pass plays. Define the snap type before interpreting it as pass rush. |
| WR gauntlet and separation, NFL WR only | 62 | Route mix and coverage affect separation. A throw is required. |
| TE gauntlet and separation, NFL TE only | 21 | Small cohort even before route splits. |
| DL pass rush and time to pressure | 6 | Only 16 players reach 50 pressures. No 2025 player reaches 50. |

## Outcome information

Of 249,269 regular-season player-plays, 8,857 were nullified, leaving
240,412. Pressure allowed has 4,140 positives in 49,200 observations
(8.4%). Peak probability is absent on 2,373 of those opportunities. Quick
pressure has 961 positives among 2,945 observations (32.6%). Ten additional
pressure times lack that flag. This estimates quickness conditional on a
recorded pressure. It cannot measure the chance of pressure per rush.

Team coverage and route labels describe scheme and usage. A DB with many
team coverage labels does not necessarily have individual coverage outcomes.
Dropback duration is shared play context. Avoid interpreting it as a blocker
grade. The five players listed at the generic NFL position DB have no usable
regular-season player-plays. Their roster label differs from the Combine DB group.

## Measurement and selection

Nine of 6,310 player clips fail the short-duration screen. No irregular
intervals or missing motion fields were found. Stationary time varies from
drill to drill, reaching 21.1% in TE block explosion. Inspect motion onset,
clip boundaries, orientation and field alignment before comparing movement.
OL mirror has one clip per player, so within-player repeatability cannot be
estimated there. Test sensitivity to duration thresholds, year and drill
aliases before treating small timing differences as meaningful.

| Valid trajectory | Missing shuttle | Missing three-cone | Missing forty |
|---|---:|---:|---:|
| OL mirror (121) | 57 | 60 | 26 |
| WR gauntlet (107) | 69 | 74 | 10 |
| DL pass rush (114) | 69 | 71 | 24 |

Requiring complete tests would discard many usable trajectories. Participation,
roster survival and thresholds on future playing time all select players.
Compare included and excluded cohorts. Later drafts have shorter follow-up.
Use a common exposure window for comparisons.

## Leakage and independence

- Keep every clip, attempt and NFL season of a player in one split. Hold out
  a later draft cohort and fit preprocessing only on training players.
  Thousands of plays still represent tens of independent players.
- Account for shared games, plays and teams. Avoid attributing a team label
  to individual talent. Recheck sample sizes after any matchup or role filter.
- For a Combine-time question, exclude future snaps, career outcomes, draft
  results, NFL tracking and post-snap fields from predictors. Pressure
  probability and realized dropback duration can reveal the outcome.
- Preselect questions and features before testing many drills. Treat sparse
  position-by-year cells as descriptive and report player-level uncertainty.

## Can tracking support opponent-level analysis?

Only partially. Of 92,450 tracked regular-season plays, 54,448 have matched
players on both teams. At most 11 players appear on any play, so the nearest
observed defender may not be the actual nearest defender. Do not reconstruct
full formations or infer individual assignments from proximity alone.

The three-key join matches 248,874 of 249,269 player-plays (99.84%).
Of 395 unmatched player-plays, 97 occur on plays entirely absent from
tracking. There are also 2,233 tracking-only player-plays. Use a validated
join and report attrition for each analysis. Across 18,108,111 frames,
only event labels have missing values. Four plays have different clip
lengths across players. Align by timestamp before measuring interactions.
