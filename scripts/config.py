"""Shared paths and constants for the WM 2026 Scout Finder pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
OUTPUTS = PROJECT_ROOT / "outputs"

# Transfermarkt (dcaribou) raw files
TM_PLAYERS_GZ = DATA_RAW / "players.csv.gz"
TM_APPEARANCES_GZ = DATA_RAW / "appearances.csv.gz"
TM_CLUBS_GZ = DATA_RAW / "clubs.csv.gz"
TM_NATIONAL_TEAMS_GZ = DATA_RAW / "national_teams.csv.gz"

# Processed / derived files
APPEARANCE_STATS_CSV = DATA_PROCESSED / "appearance_stats.csv"
SOFASCORE_FANTASY_CSV = DATA_RAW / "sofascore_fantasy.csv"
SOFASCORE_URL_FILE = DATA_RAW / "sofascore_url.txt"
SOFASCORE_MATCHED_CSV = DATA_PROCESSED / "sofascore_matched.csv"
SCOUT_MASTER_CSV = DATA_PROCESSED / "scout_master.csv"
DRAFT_TARGETS_CSV = OUTPUTS / "draft_targets.csv"
SCOUT_DASHBOARD_HTML = OUTPUTS / "scout_dashboard.html"

# Season / quality filters
MIN_LAST_SEASON = 2024
APPEARANCES_SINCE = "2024-07-01"
MIN_MINUTES = 450
MAX_AGE_YOUNG_GEM = 25  # set to None to disable age cap
FILTER_WM_NATIONS_ONLY = True

# Performance score weights (goals weighted higher for fantasy relevance)
GOALS_WEIGHT = 0.6
ASSISTS_WEIGHT = 0.4

# Fantasy price estimation range (when SofaScore API unavailable)
FANTASY_PRICE_MIN = 3.5
FANTASY_PRICE_MAX = 10.5
BUDGET_ENABLER_PERCENTILE = 40  # bottom 40% fantasy price = "cheap"

# SofaScore Fantasy (experimental — update if you discover the real competition ID)
SOFASCORE_API_BASE = "https://api.sofascore.com/api/v1"
SOFASCORE_FANTASY_COMPETITION_ID = 0  # placeholder; tried via config list in fetcher
SOFASCORE_USER_AGENT = "wm2026-scout-finder/1.0"

# Nations at FIFA World Cup 2026 (+ hosts); TM citizenship names may differ slightly
WORLD_CUP_2026_NATIONS = {
    "Argentina", "Australia", "Belgium", "Brazil", "Canada", "Colombia",
    "Croatia", "Ecuador", "England", "France", "Germany", "Ghana", "Iran",
    "Japan", "Jordan", "Mexico", "Morocco", "Netherlands", "New Zealand",
    "Norway", "Paraguay", "Portugal", "Qatar", "Saudi Arabia", "Scotland",
    "Senegal", "South Africa", "South Korea", "Spain", "Switzerland",
    "Tunisia", "USA", "Uruguay",
}

# Map Transfermarkt citizenship strings to our WM nation set
CITIZENSHIP_ALIASES = {
    "United States": "USA",
    "Korea, South": "South Korea",
    "Korea Republic": "South Korea",
    "Korea, North": "North Korea",
    "Cote d'Ivoire": "Ivory Coast",
    "Côte d'Ivoire": "Ivory Coast",
    "Türkiye": "Turkey",
    "Czechia": "Czech Republic",
}

# Normalize TM position groups for charts
POSITION_MAP = {
    "Attack": "FW",
    "Midfield": "MF",
    "Defender": "DF",
    "Goalkeeper": "GK",
    "Missing": "UNK",
}

TOP_GEMS_COUNT = 25
MAX_PICKS_PER_NATION = 3

# SofaScore Fantasy squad rules (World Cup / general SofaScore format)
FANTASY_BUDGET_M = 100.0
FANTASY_BUDGET_KNOCKOUT_M = 105.0
MAX_PLAYERS_PER_NATION = 3  # group stage / round of 32
SQUAD_SLOTS = {"GK": 2, "DF": 5, "MF": 5, "FW": 3}

# Price in SofaScore = millions (e.g. 8.5 = EUR 8.5M)
PRICE_TIERS = [
    ("Budget", 0.0, 6.5),    # squad enablers — fill 15 slots under 100M
    ("Mid", 6.5, 9.0),
    ("Premium", 9.0, 11.0),
    ("Elite", 11.0, 999.0),
]

SOFASCORE_POSITION_MAP = {"F": "FW", "M": "MF", "D": "DF", "G": "GK", "FW": "FW", "MF": "MF", "DF": "DF", "GK": "GK"}

# Proxy weights when SofaScore averageScore is missing (goals/assists/form)
POSITION_FANTASY_WEIGHTS = {
    "FW": {"attack": 0.70, "form": 0.30},
    "MF": {"attack": 0.50, "form": 0.50},
    "DF": {"attack": 0.20, "form": 0.80},
    "GK": {"attack": 0.05, "form": 0.95},
}
