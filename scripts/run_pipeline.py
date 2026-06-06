"""
One command runs the full scout pipeline.

Setup (once):
  1. Open sofascore.com/fantasy in Chrome
  2. F12 → Network → filter "players"
  3. Right-click any "players?page=..." → Copy → Copy URL
  4. Paste into: data/raw/sofascore_url.txt  (replace everything in that file)

Then run:
    python scripts/run_pipeline.py
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
if not PYTHON.exists():
    PYTHON = Path(sys.executable)

SCRIPTS = [
    ("Downloading Transfermarkt data", "00_download_data.py"),
    ("Building scout dataset", "01_build_dataset.py"),
    ("Fetching SofaScore fantasy prices", "05_fetch_sofascore_fantasy.py"),
    ("Matching prices to players", "06_match_fantasy_prices.py"),
    ("Creating dashboard", "04_visualize.py"),
]


def main() -> None:
    print("WM 2026 Scout Finder — full pipeline\n")
    for label, script in SCRIPTS:
        print(f"=== {label} ===")
        result = subprocess.run([str(PYTHON), str(PROJECT_ROOT / "scripts" / script)], cwd=PROJECT_ROOT)
        if result.returncode != 0:
            print(f"\nStopped — fix the error above, then run again.")
            sys.exit(result.returncode)
        print()

    print("Done!")
    print(f"  Dashboard: {PROJECT_ROOT / 'outputs' / 'scout_dashboard.html'}")
    print(f"  Draft CSV: {PROJECT_ROOT / 'outputs' / 'draft_targets.csv'}")


if __name__ == "__main__":
    main()
