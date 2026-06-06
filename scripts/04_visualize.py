"""
Interactive SofaScore Fantasy scout dashboard.

Run:
    python scripts/04_visualize.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DRAFT_TARGETS_CSV, OUTPUTS, PRICE_TIERS, SCOUT_DASHBOARD_HTML, TOP_GEMS_COUNT
from dashboard_data import load_dashboard_players

DRAFT_BY_TIER_CSV = OUTPUTS / "draft_by_price_tier.csv"
POS_ORDER = ["GK", "DF", "MF", "FW"]
TIER_ORDER = [t[0] for t in PRICE_TIERS]

EXPORT_COLS = [
    "player_name",
    "nationality",
    "position",
    "price_tier",
    "fantasy_price",
    "goals_per_90",
    "assists_per_90",
    "performance_score",
    "stat_strength",
    "value_per_million",
    "value_gap_score",
    "club",
    "team_name",
    "age",
    "has_tm_stats",
]


def players_to_json(df: pd.DataFrame) -> list[dict]:
    rows = []
    for _, row in df.iterrows():
        item = {}
        for col in EXPORT_COLS:
            val = row.get(col)
            if pd.isna(val):
                item[col] = None
            elif isinstance(val, (bool,)):
                item[col] = val
            elif isinstance(val, (int, float)):
                item[col] = round(float(val), 4) if col not in ("fantasy_price", "age") else float(val)
            else:
                item[col] = str(val)
        rows.append(item)
    return rows


def pick_draft_lists(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    priced = df[df["fantasy_price"].notna()].copy()
    tier_picks = []
    for tier in TIER_ORDER:
        for pos in POS_ORDER:
            subset = priced[(priced["price_tier"] == tier) & (priced["position"] == pos)]
            tier_picks.append(subset.sort_values("value_per_million", ascending=False).head(3))
    by_tier = pd.concat(tier_picks, ignore_index=True) if tier_picks else priced.head(0)

    gems = priced[priced["has_tm_stats"]].sort_values(
        ["value_gap_score", "value_per_million"], ascending=[False, False]
    )
    top = gems.head(TOP_GEMS_COUNT)
    return by_tier, top


def build_interactive_html(players_json: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>WM 2026 SofaScore Fantasy Scout</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; background: #f4f6f8; color: #1a1a2e; }}
    header {{ background: #0f3460; color: #fff; padding: 20px 28px; }}
    header h1 {{ margin: 0 0 8px; font-size: 1.6rem; }}
    header p {{ margin: 0; opacity: 0.9; max-width: 900px; line-height: 1.5; }}
    .layout {{ display: grid; grid-template-columns: 320px 1fr; gap: 16px; padding: 16px; }}
    .panel {{ background: #fff; border-radius: 10px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
    .panel h2 {{ margin: 0 0 12px; font-size: 1rem; color: #0f3460; }}
    label {{ display: block; font-size: 0.85rem; margin: 10px 0 4px; }}
    select, input[type="text"], input[type="number"] {{
      width: 100%; padding: 8px; border: 1px solid #ccd; border-radius: 6px; box-sizing: border-box;
    }}
    input[type="range"] {{ width: 100%; }}
    .row {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }}
    button {{
      flex: 1; min-width: 120px; padding: 8px 10px; border: none; border-radius: 6px;
      cursor: pointer; font-size: 0.85rem;
    }}
    button.preset {{
      background: #e8eef5; color: #0f3460;
    }}
    button.preset.active {{
      background: #0f3460; color: #fff;
    }}
    button.reset-btn {{
      background: #e8eef5; color: #0f3460;
    }}
    button:hover {{ opacity: 0.92; }}
    .stat {{ font-size: 0.9rem; margin-top: 12px; padding: 10px; background: #f0f7ff; border-radius: 6px; }}
    #chart {{ height: 520px; }}
    #table-wrap {{ max-height: 520px; overflow: auto; margin-top: 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    th, td {{ border-bottom: 1px solid #e5e7eb; padding: 8px 6px; text-align: left; }}
    th {{ position: sticky; top: 0; background: #0f3460; color: #fff; cursor: pointer; }}
    tr:hover {{ background: #f8fbff; }}
    .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; background: #e8eef5; }}
    @media (max-width: 1100px) {{ .layout {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <header>
    <h1>WM 2026 SofaScore Fantasy Scout</h1>
    <p>
      All SofaScore players in one view. Filter by position, price tier, and stats.
      Look for high <b>stat strength</b> + low <b>fantasy price</b> = hidden value.
      Squad rules: EUR 100M, 2 GK / 5 DF / 5 MF / 3 FW, max 3 per nation.
    </p>
  </header>

  <div class="layout">
    <aside class="panel">
      <h2>Filters</h2>
      <label>Search name / club / nation</label>
      <input id="search" type="text" placeholder="e.g. Saka, Brazil, Arsenal"/>

      <label>Position</label>
      <select id="position">
        <option value="">All</option>
        <option value="GK">GK</option>
        <option value="DF">DF</option>
        <option value="MF">MF</option>
        <option value="FW">FW</option>
      </select>

      <label>Price tier</label>
      <select id="tier">
        <option value="">All</option>
        <option value="Budget">Budget (&lt; 6.5M)</option>
        <option value="Mid">Mid (6.5–9M)</option>
        <option value="Premium">Premium (9–11M)</option>
        <option value="Elite">Elite (&gt; 11M)</option>
      </select>

      <label>Max SofaScore price (EUR M): <span id="maxPriceLabel">15</span></label>
      <input id="maxPrice" type="range" min="3" max="15" step="0.5" value="15"/>

      <label>Min stat strength: <span id="minStatLabel">0</span></label>
      <input id="minStat" type="range" min="0" max="1.5" step="0.05" value="0"/>

      <label>Min value / EUR M: <span id="minValueLabel">0</span></label>
      <input id="minValue" type="range" min="0" max="0.15" step="0.005" value="0"/>

      <label><input id="tmOnly" type="checkbox"/> Only players with Transfermarkt stats</label>

      <div class="row">
        <button type="button" class="preset" data-preset="value" onclick="applyPreset('value')">Best value</button>
        <button type="button" class="preset" data-preset="budget" onclick="applyPreset('budget')">Budget gems</button>
      </div>
      <div class="row">
        <button type="button" class="preset" data-preset="premium" onclick="applyPreset('premium')">Premium steals</button>
        <button type="button" class="reset-btn" onclick="resetFilters()">Reset</button>
      </div>

      <div class="stat" id="summary"></div>
    </aside>

    <main class="panel">
      <h2>Price vs real stats (click legend to filter position)</h2>
      <div id="chart"></div>
      <h2>Player table (click column header to sort)</h2>
      <div id="table-wrap">
        <table>
          <thead>
            <tr>
              <th data-sort="player_name">Player</th>
              <th data-sort="position">Pos</th>
              <th data-sort="nationality">Nation</th>
              <th data-sort="fantasy_price">Price</th>
              <th data-sort="price_tier">Tier</th>
              <th data-sort="goals_per_90">G/90</th>
              <th data-sort="assists_per_90">A/90</th>
              <th data-sort="stat_strength">Stats</th>
              <th data-sort="value_per_million">Value/M</th>
              <th data-sort="value_gap_score">Gap</th>
              <th data-sort="club">Club</th>
            </tr>
          </thead>
          <tbody id="rows"></tbody>
        </table>
      </div>
    </main>
  </div>

  <script>
    const ALL_PLAYERS = {players_json};
    let filtered = [...ALL_PLAYERS];
    let sortKey = "value_per_million";
    let sortAsc = false;

    const POS_COLORS = {{ GK: "#636efa", DF: "#00cc96", MF: "#ab63fa", FW: "#ef553b", UNK: "#aaa" }};

    function num(v) {{ return v === null || v === undefined || v === "" ? null : Number(v); }}

    function applyFilters() {{
      const q = document.getElementById("search").value.trim().toLowerCase();
      const pos = document.getElementById("position").value;
      const tier = document.getElementById("tier").value;
      const maxPrice = Number(document.getElementById("maxPrice").value);
      const minStat = Number(document.getElementById("minStat").value);
      const minValue = Number(document.getElementById("minValue").value);
      const tmOnly = document.getElementById("tmOnly").checked;

      filtered = ALL_PLAYERS.filter(p => {{
        if (pos && p.position !== pos) return false;
        if (tier && p.price_tier !== tier) return false;
        if (num(p.fantasy_price) !== null && num(p.fantasy_price) > maxPrice) return false;
        if (num(p.stat_strength) !== null && num(p.stat_strength) < minStat) return false;
        if (num(p.value_per_million) !== null && num(p.value_per_million) < minValue) return false;
        if (tmOnly && !p.has_tm_stats) return false;
        if (q) {{
          const blob = `${{p.player_name}} ${{p.nationality}} ${{p.club}} ${{p.team_name}}`.toLowerCase();
          if (!blob.includes(q)) return false;
        }}
        return true;
      }});
      render();
    }}

    function setActivePreset(kind) {{
      document.querySelectorAll("button[data-preset]").forEach(btn => {{
        btn.classList.toggle("active", kind !== null && btn.dataset.preset === kind);
      }});
    }}

    function applyPreset(kind) {{
      resetFilters(false);
      if (kind === "value") {{
        document.getElementById("minValue").value = 0.06;
        document.getElementById("tmOnly").checked = true;
      }} else if (kind === "budget") {{
        document.getElementById("tier").value = "Budget";
        document.getElementById("maxPrice").value = 6.5;
        document.getElementById("minStat").value = 0.05;
        document.getElementById("tmOnly").checked = true;
      }} else if (kind === "premium") {{
        document.getElementById("tier").value = "Premium";
        document.getElementById("minStat").value = 0.15;
        document.getElementById("maxPrice").value = 11;
      }}
      setActivePreset(kind);
      syncLabels();
      applyFilters();
    }}

    function resetFilters(rerender=true) {{
      document.getElementById("search").value = "";
      document.getElementById("position").value = "";
      document.getElementById("tier").value = "";
      document.getElementById("maxPrice").value = 15;
      document.getElementById("minStat").value = 0;
      document.getElementById("minValue").value = 0;
      document.getElementById("tmOnly").checked = false;
      setActivePreset(null);
      syncLabels();
      if (rerender) applyFilters();
    }}

    function syncLabels() {{
      document.getElementById("maxPriceLabel").textContent = document.getElementById("maxPrice").value;
      document.getElementById("minStatLabel").textContent = document.getElementById("minStat").value;
      document.getElementById("minValueLabel").textContent = document.getElementById("minValue").value;
    }}

    function sortedRows() {{
      return [...filtered].sort((a,b) => {{
        const av = a[sortKey], bv = b[sortKey];
        if (av === null && bv === null) return 0;
        if (av === null) return 1;
        if (bv === null) return -1;
        if (typeof av === "string") return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
        return sortAsc ? av - bv : bv - av;
      }});
    }}

    function renderTable() {{
      const tbody = document.getElementById("rows");
      const rows = sortedRows().slice(0, 300);
      tbody.innerHTML = rows.map(p => `
        <tr>
          <td>${{p.player_name}}</td>
          <td><span class="pill">${{p.position || "?"}}</span></td>
          <td>${{p.nationality || "-"}}</td>
          <td>${{p.fantasy_price != null ? p.fantasy_price.toFixed(1) : "-"}}</td>
          <td>${{p.price_tier || "-"}}</td>
          <td>${{fmt(p.goals_per_90)}}</td>
          <td>${{fmt(p.assists_per_90)}}</td>
          <td>${{fmt(p.stat_strength)}}</td>
          <td>${{fmt(p.value_per_million)}}</td>
          <td>${{fmt(p.value_gap_score)}}</td>
          <td>${{p.club || p.team_name || "-"}}</td>
        </tr>`).join("");
    }}

    function fmt(v) {{ return v == null ? "-" : Number(v).toFixed(3); }}

    function renderChart() {{
      const groups = {{}};
      filtered.forEach(p => {{
        const pos = p.position || "UNK";
        if (!groups[pos]) groups[pos] = [];
        groups[pos].push(p);
      }});
      const traces = Object.keys(groups).map(pos => {{
        const g = groups[pos];
        return {{
          type: "scatter",
          mode: "markers",
          name: pos,
          x: g.map(p => p.fantasy_price),
          y: g.map(p => p.stat_strength),
          text: g.map(p => p.player_name),
          marker: {{
            size: g.map(p => Math.max(7, Math.min(22, (p.value_per_million || 0) * 120))),
            color: POS_COLORS[pos] || "#888",
            opacity: 0.85,
            line: {{ width: 1, color: "#fff" }}
          }},
          hovertemplate:
            "<b>%{{text}}</b><br>Price: %{{x:.1f}}M<br>Stats: %{{y:.3f}}<extra></extra>"
        }};
      }});
      Plotly.react("chart", traces, {{
        margin: {{ t: 20, r: 20, b: 50, l: 60 }},
        paper_bgcolor: "#fff",
        plot_bgcolor: "#fafbfc",
        xaxis: {{ title: "SofaScore price (EUR M)", gridcolor: "#e5e7eb" }},
        yaxis: {{ title: "Stat strength (TM goals/assists/perf)", gridcolor: "#e5e7eb" }},
        legend: {{ orientation: "h", y: 1.08 }},
        hovermode: "closest"
      }}, {{ responsive: true }});
    }}

    function renderSummary() {{
      const withStats = filtered.filter(p => p.has_tm_stats).length;
      document.getElementById("summary").innerHTML =
        `<b>${{filtered.length}}</b> players shown / ${{ALL_PLAYERS.length}} total<br>` +
        `<b>${{withStats}}</b> with Transfermarkt season stats<br>` +
        `Sorted by <b>${{sortKey}}</b> (${{sortAsc ? "asc" : "desc"}})`;
    }}

    function render() {{
      renderChart();
      renderTable();
      renderSummary();
    }}

    document.querySelectorAll("th[data-sort]").forEach(th => {{
      th.addEventListener("click", () => {{
        const key = th.dataset.sort;
        if (sortKey === key) sortAsc = !sortAsc; else {{ sortKey = key; sortAsc = false; }}
        render();
      }});
    }});

    ["search","position","tier","maxPrice","minStat","minValue","tmOnly"].forEach(id => {{
      document.getElementById(id).addEventListener("input", () => {{ syncLabels(); applyFilters(); }});
      document.getElementById(id).addEventListener("change", () => {{ syncLabels(); applyFilters(); }});
    }});

    syncLabels();
    applyFilters();
  </script>
</body>
</html>
"""


def main() -> None:
    df = load_dashboard_players()
    by_tier, top = pick_draft_lists(df)

    OUTPUTS.mkdir(parents=True, exist_ok=True)
    players_json = json.dumps(players_to_json(df), ensure_ascii=False)
    SCOUT_DASHBOARD_HTML.write_text(build_interactive_html(players_json), encoding="utf-8")

    cols = [c for c in EXPORT_COLS if c in df.columns]
    by_tier[cols].to_csv(DRAFT_BY_TIER_CSV, index=False)
    top[cols].to_csv(DRAFT_TARGETS_CSV, index=False)

    n_tm = df["has_tm_stats"].sum()
    print(f"Dashboard: {SCOUT_DASHBOARD_HTML}")
    print(f"Players: {len(df)} total, {n_tm} with TM stats")
    print(f"Draft lists: {DRAFT_TARGETS_CSV}")


if __name__ == "__main__":
    main()
