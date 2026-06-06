"""
Import SofaScore Fantasy prices from browser export (JSON list or API response).

Usage:
    python scripts/import_fantasy_paste.py
    python scripts/import_fantasy_paste.py data/raw/sofascore_fantasy_api.json
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA_RAW, SOFASCORE_FANTASY_CSV

DEFAULT_INPUT = DATA_RAW / "sofascore_fantasy_paste.json"


def parse_sofascore_players_response(data: dict) -> pd.DataFrame:
    """Parse SofaScore fantasy API page: {\"players\": [...], \"hasNextPage\": ...}."""
    items = data.get("players")
    if not isinstance(items, list):
        return pd.DataFrame()

    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        fp = item.get("fantasyPlayer") or {}
        player = fp.get("player") or {}
        name = player.get("name")
        price = item.get("price", fp.get("price"))
        if not name or price is None:
            continue
        rows.append(
            {
                "player_name": str(name),
                "fantasy_price": float(price),
                "sofascore_id": player.get("id"),
                "fantasy_position": fp.get("position") or player.get("position"),
                "team_name": (fp.get("team") or {}).get("name"),
                "average_score": fp.get("averageScore"),
                "total_score": fp.get("totalScore"),
                "form": fp.get("form"),
                "owned_pct": fp.get("ownedPercentage"),
                "price_source": "sofascore_api",
            }
        )
    return pd.DataFrame(rows)


def _flatten_api(obj, rows=None):
    """Recursively find dicts that look like fantasy player entries."""
    if rows is None:
        rows = []
    if isinstance(obj, dict):
        name = (
            obj.get("name")
            or obj.get("playerName")
            or obj.get("webName")
            or obj.get("shortName")
        )
        price = (
            obj.get("price")
            or obj.get("fantasyPrice")
            or obj.get("value")
            or obj.get("cost")
            or obj.get("marketValue")
        )
        if name and price is not None:
            try:
                rows.append(
                    {
                        "player_name": str(name),
                        "fantasy_price": float(price),
                        "price_source": "sofascore_api",
                    }
                )
            except (TypeError, ValueError):
                pass
        for v in obj.values():
            _flatten_api(v, rows)
    elif isinstance(obj, list):
        for item in obj:
            _flatten_api(item, rows)
    return rows


def load_rows(path: Path) -> pd.DataFrame:
    data = json.loads(path.read_text(encoding="utf-8"))

    if isinstance(data, list):
        df = pd.DataFrame(data)
        if "fantasy_price" not in df.columns and "price" in df.columns:
            df = df.rename(columns={"price": "fantasy_price"})
        if "player_name" not in df.columns and "name" in df.columns:
            df = df.rename(columns={"name": "player_name"})
        return df

    if isinstance(data, dict) and "players" in data:
        api_df = parse_sofascore_players_response(data)
        if not api_df.empty:
            return api_df

    flat = _flatten_api(data)
    if flat:
        return pd.DataFrame(flat)

    raise ValueError("Could not parse JSON — expected a list or nested API response with player prices.")


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    if not src.exists():
        raise FileNotFoundError(f"Missing {src}")

    df = load_rows(src)
    required = {"player_name", "fantasy_price"}
    if not required.issubset(df.columns):
        raise ValueError(f"Need columns {required}, got {list(df.columns)}")

    df = df.drop_duplicates(subset=["player_name"])
    if "price_source" not in df.columns:
        df["price_source"] = "sofascore_browser_export"

    DATA_RAW.mkdir(parents=True, exist_ok=True)
    df.to_csv(SOFASCORE_FANTASY_CSV, index=False)
    print(f"Saved {len(df)} players → {SOFASCORE_FANTASY_CSV}")
    print(df[["player_name", "fantasy_price"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
