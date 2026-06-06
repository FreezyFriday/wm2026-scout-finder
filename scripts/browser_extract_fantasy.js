/**
 * SofaScore Fantasy — DO NOT rely on this for full data.
 * DOM structure prevents reliable scraping. Use Network tab instead.
 *
 * See NETWORK steps printed when extraction fails.
 */
(() => {
  console.error(
    "Browser scraping does not work reliably on SofaScore Fantasy.\n" +
      "Please use the Network tab method below."
  );
  console.log(`
=== NETWORK TAB (2 minutes) ===
1. Stay on the Fantasy statistics page (Mbappé, Kane, PREIS column)
2. F12 → Network tab → filter: Fetch/XHR
3. Press F5 (reload page)
4. Click each request one by one
5. Open tab "Response" — look for JSON with player names + prices
   (fields like name, price, value, webName, fantasyPrice)
6. Right-click that request → Copy → Copy response
7. Save file:
   C:\\Users\\Adria\\Documents\\wm2026-scout-finder\\data\\raw\\sofascore_fantasy_api.json
8. In terminal:
   python scripts/import_fantasy_paste.py data/raw/sofascore_fantasy_api.json

Tip: In Network filter box type: player  OR  fantasy  OR  statistics
`);
  return [];
})();
