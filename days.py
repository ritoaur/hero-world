"""One calendar for everything that counts by the day: coins, the market's shelves, the sweep and the news.
The day changes at midnight in the zone of config.json (night.timezone); without one, or with an unknown one, at midnight UTC."""

import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

zone = timezone.utc


def use(name):
    global zone
    try:
        zone = ZoneInfo(str(name)) if name else timezone.utc
    except Exception as e:
        print("days: unknown time zone, days change at midnight UTC:", repr(e), flush=True)
        zone = timezone.utc


def day(t=None):
    return datetime.fromtimestamp(time.time() if t is None else t, zone).strftime("%Y-%m-%d")
