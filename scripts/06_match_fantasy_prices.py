"""
Fuzzy-match SofaScore fantasy data onto the Transfermarkt scout dataset.

Run:
    python scripts/06_match_fantasy_prices.py
"""

import sys
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import SCOUT_MASTER_CSV, SOFASCORE_FANTASY_CSV, SOFASCORE_MATCHED_CSV
from utils import add_fantasy_features, add_percentile_scores, normalize_name

MIN_MATCH_SCORE = 88
FANTASY_COLS = [
    "fantasy_price",
    "average_score",
    "total_score",
    "form",
    "owned_pct",
    "fantasy_position",
    "team_name",
]


def match_fantasy_prices(scout: pd.DataFrame, fantasy: pd.DataFrame) -> pd.DataFrame:
    fantasy = fantasy.copy()
    fantasy["name_key"] = fantasy["player_name"].map(normalize_name)
    fantasy = fantasy.drop_duplicates(subset=["name_key"], keep="first")

    keys = fantasy["name_key"].tolist()
    key_to_row = fantasy.set_index("name_key")

    matched = {col: [] for col in FANTASY_COLS + ["sofascore_name", "match_score"]}

    for name_key in scout["name_key"]:
        if not name_key:
            for col in FANTASY_COLS:
                matched[col].append(None)
            matched["sofascore_name"].append(None)
            matched["match_score"].append(0)
            continue

        hit = process.extractOne(name_key, keys, scorer=fuzz.token_sort_ratio)
        if hit and hit[1] >= MIN_MATCH_SCORE:
            row = key_to_row.loc[hit[0]]
            for col in FANTASY_COLS:
                matched[col].append(row[col] if col in row.index else None)
            matched["sofascore_name"].append(row["player_name"])
            matched["match_score"].append(hit[1])
        else:
            for col in FANTASY_COLS:
                matched[col].append(None)
            matched["sofascore_name"].append(None)
            matched["match_score"].append(hit[1] if hit else 0)

    out = scout.copy()
    for col, values in matched.items():
        out[col] = values
    out["price_source"] = out["fantasy_price"].apply(
        lambda x: "sofascore_matched" if pd.notna(x) else None
    )
    out = add_percentile_scores(out)
    return add_fantasy_features(out)


def main() -> None:
    for path in (SCOUT_MASTER_CSV, SOFASCORE_FANTASY_CSV):
        if not path.exists():
            raise FileNotFoundError(f"Missing {path} — run earlier pipeline steps first.")

    scout = pd.read_csv(SCOUT_MASTER_CSV)
    fantasy = pd.read_csv(SOFASCORE_FANTASY_CSV)
    merged = match_fantasy_prices(scout, fantasy)

    SOFASCORE_MATCHED_CSV.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(SOFASCORE_MATCHED_CSV, index=False)
    merged.to_csv(SCOUT_MASTER_CSV, index=False)

    n_matched = merged["fantasy_price"].notna().sum()
    print(f"Matched {n_matched}/{len(merged)} players -> {SOFASCORE_MATCHED_CSV}")
    if n_matched:
        sample = merged[merged["fantasy_price"].notna()].sort_values("value_per_million", ascending=False)
        cols = ["player_name", "position", "price_tier", "fantasy_price", "value_per_million", "form"]
        cols = [c for c in cols if c in sample.columns]
        print(sample[cols].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
