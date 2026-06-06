"""
Build the WM 2026 scout master dataset from Transfermarkt tables.

Run:
    python scripts/01_build_dataset.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (
    APPEARANCE_STATS_CSV,
    SCOUT_MASTER_CSV,
    TM_APPEARANCES_GZ,
    TM_CLUBS_GZ,
    TM_PLAYERS_GZ,
)
from utils import add_percentile_scores, build_player_frame, load_appearance_stats


def main() -> None:
    for path in (TM_PLAYERS_GZ, TM_APPEARANCES_GZ, TM_CLUBS_GZ):
        if not path.exists():
            raise FileNotFoundError(f"Missing {path} — run: python scripts/00_download_data.py")

    stats = load_appearance_stats(TM_APPEARANCES_GZ, APPEARANCE_STATS_CSV)
    players = build_player_frame(TM_PLAYERS_GZ, TM_CLUBS_GZ, stats)
    players = add_percentile_scores(players)

    SCOUT_MASTER_CSV.parent.mkdir(parents=True, exist_ok=True)
    players.to_csv(SCOUT_MASTER_CSV, index=False)

    print(f"Saved {len(players)} WM-relevant players → {SCOUT_MASTER_CSV}")
    print(
        players[["player_name", "nationality", "position", "performance_score", "underdog_score"]]
        .sort_values("underdog_score", ascending=False)
        .head(10)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
