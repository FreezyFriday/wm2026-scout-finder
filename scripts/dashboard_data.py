"""Build merged fantasy + Transfermarkt dataset for the interactive dashboard."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (
    APPEARANCE_STATS_CSV,
    SOFASCORE_FANTASY_CSV,
    TM_APPEARANCES_GZ,
    TM_CLUBS_GZ,
    TM_PLAYERS_GZ,
)
from utils import add_fantasy_features, add_percentile_scores, build_player_frame, load_appearance_stats, normalize_name, normalize_position

MIN_MATCH_SCORE = 88

TM_COLS = [
    "nationality",
    "age",
    "club",
    "goals_per_90",
    "assists_per_90",
    "performance_score",
    "minutes_played",
    "market_value_eur",
]


def merge_fantasy_with_transfermarkt(fantasy: pd.DataFrame, tm: pd.DataFrame) -> pd.DataFrame:
    tm = tm.copy()
    tm["name_key"] = tm["player_name"].map(normalize_name)
    tm = tm.drop_duplicates(subset=["name_key"], keep="first")
    keys = tm["name_key"].tolist()
    key_to_row = tm.set_index("name_key")

    rows = []
    for _, frow in fantasy.iterrows():
        row = frow.to_dict()
        row["position"] = normalize_position(str(frow.get("fantasy_position") or "UNK"))
        row["has_tm_stats"] = False
        row["match_score"] = 0

        name_key = normalize_name(str(frow.get("player_name", "")))
        if name_key:
            hit = process.extractOne(name_key, keys, scorer=fuzz.token_sort_ratio)
            if hit and hit[1] >= MIN_MATCH_SCORE:
                tm_row = key_to_row.loc[hit[0]]
                for col in TM_COLS:
                    row[col] = tm_row.get(col)
                row["has_tm_stats"] = True
                row["match_score"] = hit[1]
                if pd.isna(row.get("position")) or row["position"] == "UNK":
                    row["position"] = tm_row.get("position", row["position"])

        rows.append(row)

    return pd.DataFrame(rows)


def load_dashboard_players() -> pd.DataFrame:
    if not SOFASCORE_FANTASY_CSV.exists():
        raise FileNotFoundError(f"Missing {SOFASCORE_FANTASY_CSV} — run the pipeline first.")

    fantasy = pd.read_csv(SOFASCORE_FANTASY_CSV)
    stats = load_appearance_stats(TM_APPEARANCES_GZ, APPEARANCE_STATS_CSV)
    tm = build_player_frame(TM_PLAYERS_GZ, TM_CLUBS_GZ, stats, max_age=None)
    merged = merge_fantasy_with_transfermarkt(fantasy, tm)
    merged = add_percentile_scores(merged)
    merged = add_fantasy_features(merged)
    merged["stat_strength"] = (
        merged["goals_per_90"].fillna(0) * 0.55
        + merged["assists_per_90"].fillna(0) * 0.45
        + merged["performance_score"].fillna(0) * 0.25
    )
    return merged.sort_values("value_per_million", ascending=False, na_position="last")
