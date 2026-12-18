"""Shared helpers: time zone, slot arithmetic, HTTP."""
import urllib.request
from zoneinfo import ZoneInfo

UA_TZ = ZoneInfo("Europe/Kyiv")
QUEUES = [
    "1.1", "1.2", "2.1", "2.2", "3.1", "3.2",
    "4.1", "4.2", "5.1", "5.2", "6.1", "6.2",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/ld+json, application/json, image/png, */*",
}


def fetch_bytes(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers={**HEADERS, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fmt_slot(i):
    mins = i * 30
    return f"{mins // 60:02d}:{mins % 60:02d}"


def slots_to_intervals(slots):
    """48 booleans (True = power off, 30 minutes each) -> ["08:30-10:00", ...]."""
    out, start = [], None
    for i, off in enumerate(slots):
        if off and start is None:
            start = i
        elif not off and start is not None:
            out.append(f"{fmt_slot(start)}-{fmt_slot(i)}")
            start = None
    if start is not None:
        out.append(f"{fmt_slot(start)}-{fmt_slot(len(slots))}")
    return out
