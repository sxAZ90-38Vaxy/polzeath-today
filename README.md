# Polzeath today

A living village guide to Polzeath, Cornwall. `index.html` is the site; `data.json` (forecast, tides, events, news) is refreshed automatically each morning.

The `main` branch is protected by a GitHub ruleset: it cannot be deleted or force-pushed. Ordinary pushes, including the daily refresh, still work.

## How it stays up to date

1. **Daily refresh** (Claude, 05:37): updates `data.json` with the Met Office forecast, beach warning, tides, events and news.
2. **Backup data** (GitHub Actions, four times a day): updates `backup.json` with the Met Office forecast and beach warning, tides, a second forecast (Open-Meteo), wave heights, official weather warnings and coast path closures. `build.py` uses these to fill any gap the daily refresh leaves.
3. **Morning check** (Claude, 08:47): re-runs the refresh if it left anything out of date.
4. **Freshness alarm** (GitHub Actions, 09:41 UTC): opens an issue, which emails the owner, if the live site or the backup is still out of date.
5. **Landscape check** (GitHub Actions, Mondays 03:17 UTC): `tools/landscape.py` checks every outside link, the pages the site quotes facts from, other Polzeath pages, local headlines, the map and the dates in `build.py`, and saves the facts on the `landscape` branch. It never changes the site. It opens an issue only for a link that has been wrong two weeks running or a date about to pass.
6. **Landscape report** (Claude, Mondays): reads those facts and writes the owner a report with suggestions.

## Pol the dolphin

`assets/pol.js` holds Pol (scripted answers plus search of `search.json`), the three lines at the top of the home page and "Who's in?". There is no AI and nothing is stored. Emergencies and today's sea warning always come before jokes: keep it that way when adding answers. Preview with `?pol` or `?whosin`.

## The night sky in the home page picture

`assets/app.js` draws the real stars (to magnitude 4.5) and bright planets for the time and for Polzeath, looking from Stepper Point (south-west) round to beyond Pentire (north). The Moon is always kept in the picture, by day too: in its true place when it is over this view, otherwise at the nearest edge. Preview with `?demo=night` (10pm). Tapping the sky shows the constellation lines and names for 20 seconds; it is meant to be a secret, so don't mention it on the site.

## Copyright

© 2026 Polzeath Today. Site design and artwork, including the icon. Please ask before reusing. Forecasts, tide times, event listings and news come from the sources linked on the site and are not covered by this notice.
