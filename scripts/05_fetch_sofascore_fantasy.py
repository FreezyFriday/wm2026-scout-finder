"""
Fetch all SofaScore Fantasy prices automatically.

Setup: paste ONE URL into data/raw/sofascore_url.txt
       (Network tab → players?page=... → Copy URL)

Run:
    python scripts/05_fetch_sofascore_fantasy.py
"""

import json
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA_RAW, SOFASCORE_FANTASY_CSV, SOFASCORE_URL_FILE, SOFASCORE_USER_AGENT
from import_fantasy_paste import load_rows

PROJECT_COPY = DATA_RAW / "sofascore_fantasy_api.json"
DOWNLOAD_CANDIDATES = [
    Path.home() / "Downloads" / "sofascore_fantasy_all_players.json",
    Path.home() / "OneDrive" / "Desktop" / "players.json",
]


def import_download_if_present() -> bool:
    """Pick up a browser download without manual copy."""
    for src in DOWNLOAD_CANDIDATES:
        if not src.exists() or src.stat().st_size < 50_000:
            continue
        DATA_RAW.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, PROJECT_COPY)
        print(f"Found {src.name} -> copied to {PROJECT_COPY}")
        return True
    return False


def read_url_file() -> str | None:
    if not SOFASCORE_URL_FILE.exists():
        return None
    for line in SOFASCORE_URL_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "http" not in line:
            continue
        # Allow pasted lines with trailing comments after the URL
        url = line.split()[0].split("#")[0].strip()
        if url.startswith("http"):
            return url
    return None


def cache_is_complete(path: Path) -> bool:
    """One API page is ~600KB but only ~30 players — size alone is misleading."""
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    players = data.get("players") or []
    if len(players) >= 500:
        return True
    if data.get("pagesFetched", 0) >= 10 and not data.get("hasNextPage"):
        return True
    if len(players) >= 30 and not data.get("hasNextPage"):
        return True
    return False


def fetch_all_pages(sample_url: str, pause_s: float = 0.25) -> dict:
    from curl_cffi import requests as http

    parsed = urlparse(sample_url)
    query = parse_qs(parsed.query)
    session = http.Session(impersonate="chrome120")
    headers = {
        "User-Agent": SOFASCORE_USER_AGENT,
        "Accept": "application/json",
        "Referer": "https://www.sofascore.com/",
    }

    all_players = []
    page = 1
    has_next = True

    while has_next:
        query["page"] = [str(page)]
        url = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))
        resp = session.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        batch = data.get("players") or []
        all_players.extend(batch)
        has_next = bool(data.get("hasNextPage"))
        print(f"  page {page}: +{len(batch)} -> total {len(all_players)}")
        page += 1
        if has_next:
            time.sleep(pause_s)

    return {"players": all_players, "hasNextPage": False, "pagesFetched": page - 1}


def main() -> None:
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    if not cache_is_complete(PROJECT_COPY):
        import_download_if_present()

    if cache_is_complete(PROJECT_COPY):
        n = len(json.loads(PROJECT_COPY.read_text(encoding="utf-8")).get("players", []))
        print(f"Using cached {PROJECT_COPY.name} ({n} players)")
    else:
        url = read_url_file()
        if not url:
            print(
                f"\nNeed SofaScore data — paste URL into:\n  {SOFASCORE_URL_FILE}\n"
                f"(Network tab -> players?page=... -> Copy URL)\n\n"
                f"Then: python scripts/run_pipeline.py\n"
            )
            sys.exit(1)
        print("Fetching all pages from SofaScore API...")
        merged = fetch_all_pages(url)
        PROJECT_COPY.write_text(json.dumps(merged), encoding="utf-8")
        print(f"Saved {len(merged['players'])} players -> {PROJECT_COPY}")

    df = load_rows(PROJECT_COPY)
    df = df.drop_duplicates(subset=["player_name"])
    df.to_csv(SOFASCORE_FANTASY_CSV, index=False)
    print(f"Saved {len(df)} players -> {SOFASCORE_FANTASY_CSV}")


if __name__ == "__main__":
    main()
