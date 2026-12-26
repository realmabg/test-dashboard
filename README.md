# Player Dashboard staging

This is the public test site for Adrian Kong’s college basketball dashboard. It adapts the shared [NCAA dashboard](https://github.com/Siddhu-S/ncaa-player-dashboard) from revision 084b053. Deployments here do not publish to the personal or shared dashboard.

Ratings loads the CSV and forecasts from realmabg/ncaa-player-dashboard on page load, with bundled snapshots available during outages. D-I detail cards use the same live Ratings boxes for matched players. Profiles use the unfiltered daily feed for scoring, efficiency, EPM and league comparisons. Shot locations and assisted shares use tracked Torvik attempts. Unlinked D-I profiles use the dated Torvik snapshot. The 6:30 a.m. and 3:30 p.m. Pacific job refreshes Division I and matchup data together, then requests a Pages rebuild on changes. Matchup inputs stay outside the public export until the team tool is enabled. The December 24 full-coverage ratings snapshot and updated profile logic came from Siddhu-S/ncaa-player-dashboard (defbcc2). Division II and III are 2025–26 archives. The Watchlist, Tracker and Player Mold settings are scoped to the current browser tab.

## Building the site

The Pages workflow stages only the runtime files listed in scripts/prepare_public.py. The archived lineup tool and its data must stay outside that export. Use a fresh output directory for each build.

```sh
python scripts/prepare_public.py build/public
python scripts/test_public_dashboard.py build/public
shinylive export build/public build/site
python scripts/inject_shinylive_cache_bust.py build/site/index.html "$(git rev-parse HEAD)"
```

For a conference comparison, open a Division I player, select Historical comps, then select the following season’s conference. The match uses normalized player names and consecutive seasons. Ambiguous next-season names are excluded. A player can stay at the same school or transfer.
