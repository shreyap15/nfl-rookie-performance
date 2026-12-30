# nfl-rookie-performance

## Data coverage

From the repository root, install the dependencies and run the audit.

```sh
python -m pip install -r requirements.txt
python -m data.audit
```

The loader reads the existing KaggleHub competition cache under
`~/.cache/kagglehub/competitions/nfl-big-data-bowl-2027` (or the cache
root set by `KAGGLEHUB_CACHE`). If the competition directory is absent,
it calls `kagglehub.competition_download("nfl-big-data-bowl-2027")`.
This may require Kaggle credentials, competition access and a large download.
An incomplete local directory produces an error to avoid an unexpected download.

To use a local copy without contacting Kaggle, set
`export NFL_BDB_DATA_DIR="/path/to/csv-folder"` before running the audit.
The folder can also be the parent of the nested `nfl-big-data-bowl-2027` folder.

```python
from data.data_load import load_small_tables

tables = load_small_tables()
players = tables["players"]
```

[Coverage summary](summaries/coverage.json) reports missing cell counts per
column for players, games, combine_results and player_career_successes.
Player counts use distinct roster nfl_id values. NFL and combine positions
use their respective source labels. Each drill count represents players with
a nonmissing result. Individual attempts are unavailable in these four tables.
Zero career totals count as observed outcomes. Positive games and snaps
are reported separately. Tracking files are outside this audit and can be
scanned separately with `load_tracking_lazy(filename)` when cached.

## Combine and NFL feasibility audit

See the [research audit](audit/README.md) for sample sizes, outcome
definitions, tracking checks and limitations. The full audit also requires
`combine_tracking.csv`, `player_play.csv` and `game_tracking_2023.csv`
through `game_tracking_2025.csv`. For a partial default cache, run the
KaggleHub download command below first. Skip that command when using
a complete local directory.

```sh
python -c 'import kagglehub; print(kagglehub.competition_download("nfl-big-data-bowl-2027"))'
python -m data.research_audit
python -m unittest discover -s tests
```

Run from the repository root. The full audit reads one tracking season at
a time. It writes only aggregated tables to `audit/`.
