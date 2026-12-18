"""Collects the outage schedules of all regions into schedules.json.

A region that fails keeps its previous data. The run fails only if no region could be updated.
"""
import json
import os
from datetime import datetime

from providers import PROVIDERS
from providers.common import UA_TZ

OUT = "schedules.json"


def load_old():
    if not os.path.exists(OUT):
        return {"regions": {}}
    with open(OUT, encoding="utf-8") as f:
        return json.load(f)


def drop_old_days(queues, today):
    for days in queues.values():
        for day in [d for d in days if d < today]:
            del days[day]


def main():
    now = datetime.now(UA_TZ)
    today = now.date().isoformat()
    data = load_old()
    data.setdefault("regions", {})
    updated = 0
    for region, (title, fetch) in PROVIDERS.items():
        try:
            res = fetch()
        except Exception as e:
            print(f"{region}: skipped ({type(e).__name__}: {e})")
            continue
        drop_old_days(res["queues"], today)
        data["regions"][region] = {
            "title": title,
            "updated_at": now.isoformat(timespec="minutes"),
            "queues": res["queues"],
        }
        updated += 1
        print(f"{region}: ok")
    if not updated:
        raise SystemExit("no region updated, schedules.json kept as it is")
    data["updated_at"] = now.isoformat(timespec="minutes")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
