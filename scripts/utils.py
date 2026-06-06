"""Shared helpers for loading and scoring scout data."""

from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

from config import (
    APPEARANCES_SINCE,
    ASSISTS_WEIGHT,
    CITIZENSHIP_ALIASES,
    FILTER_WM_NATIONS_ONLY,
    GOALS_WEIGHT,
    MAX_AGE_YOUNG_GEM,
    MIN_LAST_SEASON,
    MIN_MINUTES,
    POSITION_FANTASY_WEIGHTS,
    POSITION_MAP,
    PRICE_TIERS,
    SOFASCORE_POSITION_MAP,
    WORLD_CUP_2026_NATIONS,
)


def normalize_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    text = unicodedata.normalize("NFKD", name)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return " ".join(text.split())


def normalize_nation(country: str) -> str:
    if not isinstance(country, str):
        return ""
    country = country.strip()
    return CITIZENSHIP_ALIASES.get(country, country)


def normalize_position(position: str) -> str:
    if not isinstance(position, str):
        return "UNK"
    pos = position.strip()
    if pos in SOFASCORE_POSITION_MAP:
        return SOFASCORE_POSITION_MAP[pos]
    return POSITION_MAP.get(pos, pos[:2].upper())


def assign_price_tier(price: float) -> str:
    if pd.isna(price):
        return "Unknown"
    for label, low, high in PRICE_TIERS:
        if low <= price < high:
            return label
    return PRICE_TIERS[-1][0]


def add_fantasy_features(df: pd.DataFrame) -> pd.DataFrame:
    """SofaScore-oriented value metrics for draft planning."""
    df = df.copy()

    attack = df["goals_per_90"].fillna(0) * 0.6 + df["assists_per_90"].fillna(0) * 0.4

    if "form" in df.columns:
        form_norm = pd.to_numeric(df["form"], errors="coerce").rank(pct=True).fillna(0.5)
    else:
        form_norm = df.groupby("position")["performance_score"].rank(pct=True).fillna(0.5)

    if "average_score" in df.columns:
        avg = pd.to_numeric(df["average_score"], errors="coerce")
        df["sofascore_avg"] = avg
        rating_norm = avg.rank(pct=True).fillna(form_norm)
    else:
        df["sofascore_avg"] = np.nan
        rating_norm = form_norm

    attack_w = df["position"].map(
        lambda p: POSITION_FANTASY_WEIGHTS.get(p, POSITION_FANTASY_WEIGHTS["MF"])["attack"]
    )
    form_w = df["position"].map(
        lambda p: POSITION_FANTASY_WEIGHTS.get(p, POSITION_FANTASY_WEIGHTS["MF"])["form"]
    )
    df["fantasy_score_proxy"] = attack_w * attack + form_w * rating_norm

    if "fantasy_price" in df.columns:
        df["price_tier"] = df["fantasy_price"].map(assign_price_tier)
        df["value_per_million"] = df["fantasy_score_proxy"] / df["fantasy_price"].replace(0, np.nan)
    else:
        df["price_tier"] = "Unknown"
        df["value_per_million"] = np.nan

    return df


def load_appearance_stats(path, cache_path) -> pd.DataFrame:
    if cache_path.exists():
        return pd.read_csv(cache_path)

    usecols = ["player_id", "date", "goals", "assists", "minutes_played"]
    apps = pd.read_csv(path, compression="gzip", usecols=usecols)
    apps["date"] = pd.to_datetime(apps["date"], errors="coerce")
    apps = apps[apps["date"] >= pd.Timestamp(APPEARANCES_SINCE)]
    stats = (
        apps.groupby("player_id", as_index=False)
        .agg(goals=("goals", "sum"), assists=("assists", "sum"), minutes_played=("minutes_played", "sum"))
    )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    stats.to_csv(cache_path, index=False)
    return stats


def build_player_frame(players_gz, clubs_gz, stats: pd.DataFrame, max_age: float | None = None) -> pd.DataFrame:
    players = pd.read_csv(players_gz, compression="gzip")
    players["date_of_birth"] = pd.to_datetime(players["date_of_birth"], errors="coerce")
    players["age"] = ((pd.Timestamp.today() - players["date_of_birth"]).dt.days / 365.25).round(1)
    players = players[players["last_season"] >= MIN_LAST_SEASON].copy()
    players = players.merge(stats, on="player_id", how="left")
    players[["goals", "assists", "minutes_played"]] = players[["goals", "assists", "minutes_played"]].fillna(0)

    clubs = pd.read_csv(clubs_gz, compression="gzip")[["club_id", "domestic_competition_id"]]
    players = players.merge(clubs, left_on="current_club_id", right_on="club_id", how="left")

    players["player_name"] = players["name"]
    players["nationality"] = players["country_of_citizenship"].map(normalize_nation)
    players["position"] = players["position"].map(normalize_position)
    players["club"] = players["current_club_name"]
    players["league"] = players["domestic_competition_id"]
    players["market_value_eur"] = players["market_value_in_eur"]

    players = players[players["minutes_played"] >= MIN_MINUTES]
    players = players[players["market_value_eur"].notna() & (players["market_value_eur"] > 0)]

    age_cap = MAX_AGE_YOUNG_GEM if max_age is None else max_age
    if age_cap is not None:
        players = players[players["age"] <= age_cap]

    if FILTER_WM_NATIONS_ONLY:
        players = players[players["nationality"].isin(WORLD_CUP_2026_NATIONS)]

    players["goals_per_90"] = players["goals"] / players["minutes_played"] * 90
    players["assists_per_90"] = players["assists"] / players["minutes_played"] * 90
    players["performance_score"] = (
        GOALS_WEIGHT * players["goals_per_90"] + ASSISTS_WEIGHT * players["assists_per_90"]
    )
    players["name_key"] = players["player_name"].map(normalize_name)
    return players.reset_index(drop=True)


def add_percentile_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    def pct(series: pd.Series) -> pd.Series:
        return series.rank(pct=True) * 100

    df["performance_percentile"] = df.groupby("position")["performance_score"].transform(pct)
    df["tm_value_percentile"] = df.groupby("position")["market_value_eur"].transform(pct)

    if "fantasy_price" in df.columns and df["fantasy_price"].notna().any():
        df["fantasy_price_percentile"] = df.groupby("position")["fantasy_price"].transform(pct)
    else:
        df["fantasy_price_percentile"] = np.nan

    df["underdog_score"] = df["performance_percentile"] - df["tm_value_percentile"]
    df["value_gap_score"] = df["performance_percentile"] - df["fantasy_price_percentile"]
    return df
