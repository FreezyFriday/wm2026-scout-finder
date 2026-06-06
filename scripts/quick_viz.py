"""
Quick peek at real Transfermarkt data (dcaribou/transfermarkt-datasets).

Run from project root:
    python scripts/quick_viz.py

Creates three PNG charts in outputs/quick_viz/
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLAYERS_GZ = PROJECT_ROOT / "data" / "raw" / "players.csv.gz"
OUT_DIR = PROJECT_ROOT / "outputs" / "quick_viz"

# Active-ish players only (last season 2024 or later)
MIN_SEASON = 2024
SAMPLE_SIZE = 5000  # random subset for scatter (full file is ~37k rows)


def load_players() -> pd.DataFrame:
    if not PLAYERS_GZ.exists():
        raise FileNotFoundError(
            f"{PLAYERS_GZ} not found. Run: python scripts/00_download_data.py"
        )

    df = pd.read_csv(PLAYERS_GZ, compression="gzip")
    df["date_of_birth"] = pd.to_datetime(df["date_of_birth"], errors="coerce")
    df["age"] = ((pd.Timestamp.today() - df["date_of_birth"]).dt.days / 365.25).round(1)
    df = df[df["last_season"] >= MIN_SEASON].copy()
    df = df[df["market_value_in_eur"].notna() & (df["market_value_in_eur"] > 0)]
    return df


def plot_age_distribution(df: pd.DataFrame) -> None:
    plt.figure(figsize=(9, 5))
    sns.histplot(df["age"].dropna(), bins=25, kde=True, color="#2ecc71")
    plt.title(f"Age distribution — active players (last_season >= {MIN_SEASON})")
    plt.xlabel("Age")
    plt.ylabel("Number of players")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "01_age_distribution.png", dpi=150)
    plt.close()


def plot_market_value_by_position(df: pd.DataFrame) -> None:
    top_positions = df["position"].value_counts().head(6).index
    subset = df[df["position"].isin(top_positions)]
    plt.figure(figsize=(10, 6))
    sns.boxplot(data=subset, x="position", y="market_value_in_eur", hue="position", palette="Set2", legend=False)
    plt.yscale("log")
    plt.title("Market value by position (log scale)")
    plt.xlabel("Position")
    plt.ylabel("Market value (EUR)")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "02_market_value_by_position.png", dpi=150)
    plt.close()


def plot_value_vs_age_sample(df: pd.DataFrame) -> None:
    sample = df.dropna(subset=["age", "market_value_in_eur"]).sample(
        n=min(SAMPLE_SIZE, len(df)), random_state=42
    )
    plt.figure(figsize=(9, 6))
    sns.scatterplot(
        data=sample,
        x="age",
        y="market_value_in_eur",
        hue="position",
        alpha=0.6,
        palette="tab10",
    )
    plt.yscale("log")
    plt.title(f"Market value vs age (random sample of {len(sample)} players)")
    plt.xlabel("Age")
    plt.ylabel("Market value (EUR)")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "03_market_value_vs_age.png", dpi=150)
    plt.close()


def main() -> None:
    sns.set_theme(style="whitegrid")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading players from Transfermarkt dataset...")
    df = load_players()
    print(f"  Rows after filter: {len(df):,}")
    print(f"  Median age: {df['age'].median():.1f}")
    print(f"  Median market value: EUR {df['market_value_in_eur'].median():,.0f}")
    print(f"  Top nationalities:\n{df['country_of_citizenship'].value_counts().head(5)}")

    print("\nCreating charts...")
    plot_age_distribution(df)
    plot_market_value_by_position(df)
    plot_value_vs_age_sample(df)

    print(f"\nDone! Open these files:\n  {OUT_DIR}")


if __name__ == "__main__":
    main()
