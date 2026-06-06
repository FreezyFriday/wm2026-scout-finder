# WM 2026 Scout Finder

Find **hidden gem** World Cup players and **SofaScore Fantasy** bargains.

## Setup (once)

```powershell
cd C:\Users\Adria\Documents\wm2026-scout-finder
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## SofaScore URL (once)

1. Open [sofascore.com/fantasy](https://www.sofascore.com/fantasy) in Chrome
2. **F12 → Network →** filter `players`
3. Right-click any `players?page=…` request → **Copy → Copy URL**
4. Open `data/raw/sofascore_url.txt` → **paste the URL** (delete the comment lines)

## Run everything (one command)

```powershell
python scripts/run_pipeline.py
```

This downloads Transfermarkt data, fetches all ~1200 fantasy prices, matches players, and builds:

- `outputs/scout_dashboard.html` — open in browser
- `outputs/draft_targets.csv` — your draft shortlist

## Refresh fantasy prices later

Delete `data/raw/sofascore_fantasy_api.json` and run `python scripts/run_pipeline.py` again.

## License

MIT
