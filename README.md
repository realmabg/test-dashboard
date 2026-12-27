# Player Dashboard staging

This is the public test site for Adrian Kong’s college basketball dashboard. It adapts the shared [NCAA dashboard](https://github.com/Siddhu-S/ncaa-player-dashboard) from revision 084b053. Deployments here do not publish to the personal or shared dashboard.

Ratings loads the personal ratings CSV and forecasts on page load, with bundled snapshots for outages. Division I uses the same unfiltered, uniquely matched rows for daily box scores, rates and impact metrics. Players without a box match retain their snapshot counting stats and stay out of Player Mold. All seven Fit Score inputs and rotation-player spreads come from daily boxes. Thresholds and weights remain adjustable.

The 6:30 a.m. and 3:30 p.m. Pacific Torvik job only refreshes the roster snapshot used for shot tracking, archetype scoring and roster details. Matchup generation is disabled. The dated snapshot is retained if the download fails. The December 24 full-coverage ratings snapshot and updated profile logic came from Siddhu-S/ncaa-player-dashboard (defbcc2). Division II and III are 2025–26 archives. Watchlist cards and radar percentiles read the daily feed. Tracker comparisons show the bundled box-score cutoff and Torvik retrieval date separately. The Watchlist, Tracker and Player Mold settings are scoped to the current browser tab.

## Building the site

The Pages workflow stages only the runtime files listed in scripts/prepare_public.py. The archived lineup tool and its data must stay outside that export. Use a fresh output directory for each build.

```sh
python scripts/prepare_public.py build/public
python scripts/test_public_dashboard.py build/public
shinylive export build/public build/site
python scripts/inject_shinylive_cache_bust.py build/site/index.html "$(git rev-parse HEAD)"
```

For a conference comparison, open a Division I player, select Historical comps, then select the following season’s conference. The match uses normalized player names and consecutive seasons. Ambiguous next-season names are excluded. A player can stay at the same school or transfer.
