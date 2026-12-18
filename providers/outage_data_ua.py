"""Regions that the open project Baskerville42/outage-data-ua (MIT) already collects as JSON.

Format of data/<region>.json: fact.data = {"<epoch of the day>": {"GPV1.1": {"1": "no", ..., "24": "yes"}}}.
Hour h covers (h-1):00 to h:00. Values: no = off, first = off in the first half hour,
second = off in the second half hour, yes / maybe / mfirst / msecond = power is on.
"""
import json
from datetime import datetime

from .common import QUEUES, UA_TZ, fetch_bytes, slots_to_intervals

BASE = "https://raw.githubusercontent.com/Baskerville42/outage-data-ua/main/data"

# region id in this project -> (file in the open dataset, title)
REGIONS = {
    "kyiv": ("kyiv", "Kyiv"),
    "kyiv-region": ("kyiv-region", "Kyiv region"),
    "odesa": ("odesa", "Odesa"),
    "dnipro": ("dnipro", "Dnipro"),
    "poltava": ("poltava", "Poltava"),
}


def hours_to_slots(hours):
    slots = []
    for h in range(1, 25):
        v = hours.get(str(h), "yes")
        slots.append(v in ("no", "first"))
        slots.append(v in ("no", "second"))
    return slots


def fetch(region):
    filename = REGIONS[region][0]
    raw = json.loads(fetch_bytes(f"{BASE}/{filename}.json").decode("utf-8"))
    days = (raw.get("fact") or {}).get("data") or {}
    queues = {q: {} for q in QUEUES}
    for epoch, groups in days.items():
        day = datetime.fromtimestamp(int(epoch), UA_TZ).date().isoformat()
        for q in QUEUES:
            hours = groups.get(f"GPV{q}")
            if hours is not None:
                queues[q][day] = slots_to_intervals(hours_to_slots(hours))
    if not any(queues.values()):
        raise RuntimeError(f"{region}: no days in the source")
    return {"queues": queues}
