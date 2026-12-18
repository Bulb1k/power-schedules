"""Volynoblenergo: the schedule is published only as a PNG table, so the pixels are read.

The picture comes from the official API (api-voe-poweron.inneti.net). The table has 2 blocks of
12 rows (queues 1.1 ... 6.2) and 24 columns of 30 minutes each: 00:00-12:00 on top, 12:00-24:00 below.
The pixel reading follows the open project Romaq22/Lutsk_svitlo.
"""
import io
import json
import urllib.error
from datetime import datetime, timedelta

from PIL import Image

from .common import QUEUES, UA_TZ, fetch_bytes, slots_to_intervals

REGION = "volyn"
TITLE = "Volyn"
API_BASE = "https://api-voe-poweron.inneti.net"
OPTION_KEYS = {0: "pw_gpv_image_today", 1: "pw_gpv_image_tomorrow"}
REFERER = {"Referer": "https://voe-poweron.inneti.net/"}


def is_white(rgb):
    return rgb[0] > 235 and rgb[1] > 235 and rgb[2] > 235


def is_off_color(rgb):
    # dark blue cell = no power (~68,110,155), light grey cell = power on (~185,200,215)
    return rgb[0] < 130 and rgb[2] > 120


def find_segments(pixels, min_len=25):
    segs, start = [], None
    for i, px in enumerate(pixels):
        if not is_white(px):
            if start is None:
                start = i
        elif start is not None:
            if i - start >= min_len:
                segs.append((start, i - 1))
            start = None
    if start is not None and len(pixels) - start >= min_len:
        segs.append((start, len(pixels) - 1))
    return segs


def parse_all(png_bytes):
    """Returns {"1.1": [...], ..., "6.2": [...]} for one picture."""
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    w, h = im.size
    time_cols = None
    for y in range(int(h * 0.18), int(h * 0.45), 5):
        cols = find_segments([im.getpixel((x, y)) for x in range(w)], min_len=30)
        if len(cols) == 26:
            time_cols = cols[-24:]
            break
    if time_cols is None:
        raise RuntimeError("24 time columns not found in the picture")
    mid_x = (time_cols[0][0] + time_cols[0][1]) // 2
    rows = find_segments([im.getpixel((mid_x, y)) for y in range(h)], min_len=30)
    if len(rows) < 26:
        raise RuntimeError(f"expected 26 table rows, found {len(rows)}")
    result = {}
    for q_idx, queue in enumerate(QUEUES):
        slots = []
        for table_rows in (rows[1:13], rows[14:26]):
            y0, y1 = table_rows[q_idx]
            cy = (y0 + y1) // 2
            for x0, x1 in time_cols:
                slots.append(is_off_color(im.getpixel(((x0 + x1) // 2, cy))))
        if len(slots) != 48:
            raise RuntimeError(f"expected 48 slots, got {len(slots)}")
        result[queue] = slots_to_intervals(slots)
    return result


def fetch_day(offset):
    url = f"{API_BASE}/api/options?option_key={OPTION_KEYS[offset]}"
    try:
        api = json.loads(fetch_bytes(url, REFERER).decode("utf-8"))
    except urllib.error.HTTPError as e:
        if offset == 0:
            raise
        print(f"volyn tomorrow: API answered {e.code}, skipped")
        return None
    members = api.get("hydra:member") or []
    if not members or not members[0].get("value"):
        print(f"volyn offset {offset}: no picture published")
        return None
    path = members[0]["value"]
    img_url = path if path.startswith("http") else f"{API_BASE}{path}"
    try:
        return parse_all(fetch_bytes(img_url, REFERER))
    except Exception as e:  # tomorrow may fail without breaking today
        if offset == 0:
            raise
        print(f"volyn tomorrow: {e}, skipped")
        return None


def fetch():
    """Returns {"queues": {"6.2": {"YYYY-MM-DD": [...]}}}."""
    now = datetime.now(UA_TZ)
    queues = {q: {} for q in QUEUES}
    got = False
    for offset in (0, 1):
        res = fetch_day(offset)
        if res is None:
            continue
        got = True
        day = (now + timedelta(days=offset)).date().isoformat()
        for q, intervals in res.items():
            queues[q][day] = intervals
    if not got:
        raise RuntimeError("no schedule picture available")
    return {"queues": queues}
