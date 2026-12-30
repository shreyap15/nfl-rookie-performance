# How to read the audit

## NFL outcomes

[Outcomes](outcomes.csv) uses the roster NFL position, even when a player
lined up elsewhere. The unit is a unique game, play and NFL player ID.
Keep regular-season games only and exclude plays nullified by penalty
from outcomes and drill thresholds. Count all observed seasons together.
A draft-year split refers to entry cohort, not the season of the play.

| Measure | Eligibility evidence | Known exclusions |
|---|---|---|
| Pressure allowed, peak probability allowed, dropback duration | Pass rushers encountered is recorded, including zero, or the measure is recorded | Defense |
| Time to pressure, quick pressure | Either pressure field is recorded | Offense |
| Player get-off | Get-off is recorded | Offense |
| Route ran | Route or forward-pass separation is recorded | Defense |
| Separation at forward pass | Tagged route on completion, incompletion or interception, or separation observed | Defense, sacks and scrambles |
| Team coverage labels | Either coverage tag is present | Neither side excluded |

The source has no complete independent role or eligibility flag. These rules
give conservative observable denominators. An unmarked defender may have
rushed without pressure or been in coverage. A missing route may mean blocking.
Neither is a known negative. The audit separates these cases as follows.

- **Ineligible** counts known exclusions. Conflicting values are reported separately within this group.
- **Unknown** counts plays with insufficient evidence. **Eligible null** counts missing measures despite eligibility evidence.
- **Null** counts all missing source values across groups. **Usable** counts eligible, nonmissing values, including false and zero.
- Eligible players have at least one evidenced opportunity. Measured players,
  games and play-count percentiles use usable observations. Percentiles
  exclude players with zero observations. The threshold table retains them in the valid trajectory denominator.
- Positive share is the event rate for booleans and the fraction above zero for continuous measures.
  The latter is a distribution check, not an event probability. [Categories](categories.csv)
  gives each observed route and coverage label's share within position and measure.
  Team labels are repeated across players, so these shares are player-play weighted.

## Combine

[Physical quality](physical.csv) excludes BALL rows. Count distinct event IDs
within player and drill, because attempt ordinals can recur. Raw names are
listed alongside normalized names. Normalize hyphens to underscores, LINE to
LINE_DRILL, OVER_THE_SHOULDER_ADJUST to OVER_SHOULDER_ADJUST and SPEED_OUT_LEFT
to SPEED_OUT_ROUTE_LEFT. Preserve direction, group and numbered variants.
Confirm equivalence across years before pooling protocols.

A usable clip has 100 ms consecutive timestamps after sorting, no missing
time, coordinates or speed, and no jumps exceeding 1.5 yards per tick.
Screen x within −20 to 140, y within −20 to 74 yards and speed within 0 to
13 yards per second. The padded bounds allow off-field drills. These are
plausibility checks, not calibrated limits. Duration is last minus first time
and must reach both one second and half the drill median. Fewer than 90%
of frames may have speed below 0.5 yards per second. Still percentage is
frame weighted. Quantiles include all clips before filtering. Gap counts
are irregular intervals, including duplicate timestamps.

[Samples](samples.csv) counts unique players with at least one passing clip
and at least the indicated number of usable player-plays for each measure.
Join by NFL ID after verifying draft year. A missing stratum has no valid
trajectory players. ALL rows are marginal totals and must not be added to
their components. No NFL tracking match is required for a player-play outcome.

[Overlap](overlap.csv) cross-tabulates test result availability with valid
skill clips. Each denominator includes everyone in the corresponding
Combine position plus players observed with a valid drill in that group.
LB has no standalone Combine roster category, so its denominator is limited
to observed LB participants. NFL position is shown separately. Missing test
results do not establish why a player skipped a test.

## Game tracking

[Consistency](consistency.csv) compares all regular-season player-plays,
including nullified plays, by game_id, play_id and nfl_id. Play ticks count
distinct timestamps across tracked players. Two teams means matched tracked
players from both clubs appeared on the same play. It does not identify a
specific matchup. [Tracking](tracking.csv) reports player and player-play
match fractions by season, NFL position and draft year. Frames are per
tracked player-play. Snap and pass_frame count player-plays containing
those events. [Frames](frames.csv) reports null cells per field. An empty
event typically denotes an unlabeled tick. [Events](events.csv) counts
frame rows and distinct plays and player-plays for each available label.
