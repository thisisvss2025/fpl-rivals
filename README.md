# FPL rivals

A small page for the Death Factory mini-league. Find your team, then see where you stand against your rivals.

- `site/` is the page and its data.
- `refresh.py` fetches the league from FPL's public API.
- The workflow checks every 20 minutes and updates the page when there is something new.

To use another league, change `LEAGUE` in `refresh.py` and the league name in `site/index.html`, then delete `site/data.json`.

Unofficial. Not connected to the Premier League or Fantasy Premier League.
