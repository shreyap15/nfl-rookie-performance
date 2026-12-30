"""Read official competition files in place."""
import os
from pathlib import Path

import pandas as pd
import polars as pl

COMPETITION = "nfl-big-data-bowl-2027"
TABLES = ("players", "combine_results", "player_career_successes", "games")


def data_dir() -> Path:
    """Prefer an explicit directory, then the local cache, then KaggleHub."""
    override = os.getenv("NFL_BDB_DATA_DIR")
    cache = Path(os.getenv("KAGGLEHUB_CACHE") or "~/.cache/kagglehub").expanduser()
    root = Path(override).expanduser() if override else cache / "competitions" / COMPETITION
    if not override and not root.is_dir():
        import kagglehub

        root = Path(kagglehub.competition_download(COMPETITION))
    for directory in (root, root / COMPETITION):
        if (directory / "players.csv").is_file():
            return directory
    raise FileNotFoundError(f"No players.csv under {root}. Check NFL_BDB_DATA_DIR.")


def get_file_path(filename: str) -> str:
    path = data_dir() / filename.removeprefix(f"{COMPETITION}/")
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}. Check the cache or NFL_BDB_DATA_DIR.")
    return str(path)


def load_small_tables() -> dict[str, pd.DataFrame]:
    return {name: pd.read_csv(get_file_path(f"{name}.csv")) for name in TABLES}


def load_tracking_lazy(filename: str) -> pl.LazyFrame:
    """Scan a locally available tracking file only when requested."""
    return pl.scan_csv(get_file_path(filename), null_values="NA")
