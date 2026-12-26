"""Refresh only the public export's outage copy, keeping the checked-in backup on failure."""
import gzip
from pathlib import Path
import sys
from urllib.request import Request, urlopen

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from ratings.page.ratings_tab import bundled_ratings, checked_snapshot

url = "https://api.github.com/repos/realmabg/ncaa-player-dashboard/contents/player-ratings.csv?ref=ratings-data"
saved = checked_snapshot(bundled_ratings())
try:
    with urlopen(Request(url, headers={"Accept": "application/vnd.github.raw+json"}), timeout=20) as response:
        raw = response.read()
    live = checked_snapshot(raw, saved)
except (OSError, ValueError, KeyError, TypeError) as exc:
    print("Using checked-in ratings snapshot:", type(exc).__name__)
else:
    (root / "ratings/page/player-ratings.csv.gz").write_bytes(gzip.compress(raw, mtime=0))
    print("Bundled ratings through", live.iloc[0]["through_date"])
