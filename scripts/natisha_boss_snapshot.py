#!/usr/bin/env python3
"""Fetch only the public boss API; never send game cookies or player information."""
import datetime as dt
import json
import math
import sys
import urllib.request
from pathlib import Path

SOURCE = "https://linwebgame.cc/api/boss"
MAX_BYTES = 256 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected API redirect")

def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0

def snapshot(data, fetched_at):
    if not isinstance(data, dict) or type(data.get("on")) is not bool:
        raise ValueError("Invalid on flag")
    rows = data.get("bosses")
    if not isinstance(rows, list) or len(rows) > 1000 or not number(data.get("now")) or data["now"] <= 0:
        raise ValueError("Invalid boss list or server time")
    cleaned = []
    for b in rows:
        if not isinstance(b, dict) or any(not isinstance(b.get(k), str) or not b[k].strip() or len(b[k]) > 200 for k in ("name", "place")):
            raise ValueError("Invalid boss identity")
        if any(not number(b.get(k)) for k in ("min", "max")) or b["min"] > b["max"]:
            raise ValueError("Invalid respawn interval")
        if type(b.get("historical")) is not bool:
            raise ValueError("Invalid historical flag")
        for k in ("died", "estimateStart", "estimateEnd"):
            if k not in b or (b[k] is not None and not number(b[k])):
                raise ValueError("Invalid timestamp: " + k)
        cleaned.append({k: b[k] for k in ("name", "place", "died", "min", "max", "estimateStart", "estimateEnd", "historical")})
    return {"schema": 1, "source": SOURCE, "fetchedAt": fetched_at, "on": data["on"], "now": data["now"], "bosses": cleaned}

def main(output):
    opener = urllib.request.build_opener(NoRedirect())
    req = urllib.request.Request(SOURCE, headers={"Accept":"application/json","User-Agent":"NatishaDex-public-boss-snapshot/1.0","Cache-Control":"no-cache"})
    with opener.open(req, timeout=20) as r:
        if r.status != 200:
            raise ValueError("API status " + str(r.status))
        raw = r.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("API response too large")
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    data = snapshot(json.loads(raw), stamp)
    path = Path(output)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",",":")) + "\n", encoding="utf-8")
    print(f"Collected {len(data['bosses'])} public boss rows at {stamp}")

if __name__ == "__main__":
    main(sys.argv[1])
