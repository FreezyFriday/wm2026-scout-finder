"""
Download Transfermarkt tables from dcaribou/transfermarkt-datasets (public R2 CDN).

Source: https://github.com/dcaribou/transfermarkt-datasets
"""

import urllib.request
from pathlib import Path

BASE_URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/"
FILES = [
    "players.csv.gz",
    "appearances.csv.gz",
    "clubs.csv.gz",
    "countries.csv.gz",
    "national_teams.csv.gz",
]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "data" / "raw"


def download_file(filename: str) -> Path:
    dest = OUT_DIR / filename
    if dest.exists():
        print(f"  skip (exists): {filename} ({dest.stat().st_size / 1e6:.1f} MB)")
        return dest

    url = BASE_URL + filename
    req = urllib.request.Request(url, headers={"User-Agent": "wm2026-scout-finder/1.0"})
    print(f"  downloading: {filename} ...")
    with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
    print(f"  saved: {dest} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading to {OUT_DIR}\n")
    for name in FILES:
        download_file(name)
    print("\nAll files ready.")


if __name__ == "__main__":
    main()
