"""Write the live plaque's numbers (players now, visits) to a JSON file the site reads from its own host.

The Roblox games API has no CORS, so the browser cannot ask it; the Pages workflow runs this every 30 minutes
before it deploys docs/. On any failure no file is written (the checkout is clean) and the plaque simply hides.
Run:  python tools/fetch_stats.py docs/stats.json      Standard library only.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://games.roblox.com/v1/games?universeIds={}"


def parse(payload: dict, now: datetime | None = None) -> dict:
    game = payload["data"][0]
    at = (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {"playing": int(game["playing"]), "visits": int(game["visits"]), "at": at}


def fetch(universe_id: int) -> dict:
    req = urllib.request.Request(API.format(universe_id), headers={"User-Agent": "garden-site-stats"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main(out: str) -> int:
    site = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
    try:
        stats = parse(fetch(site["universeId"]))
    except Exception as exc:  # network, API shape: keep whatever is there
        print(f"stats: skipped ({exc})")
        return 0
    Path(out).write_text(json.dumps(stats), encoding="utf-8")
    print(f"stats: {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "docs" / "stats.json")))
