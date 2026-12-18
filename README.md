# power-schedules

Collects planned power outage schedules of Ukrainian regions into one JSON file, `schedules.json`.
A GitHub Action runs `update.py` every 15 minutes (GitHub may delay it).

## Format

```json
{
  "updated_at": "2026-12-18T12:30+02:00",
  "regions": {
    "<region id>": {
      "title": "...",
      "updated_at": "...",
      "queues": { "1.1": { "2026-12-18": ["08:30-10:00", "16:00-20:00"] } }
    }
  }
}
```

Times are Europe/Kyiv, each interval is a period without power, 30 minute precision.

## Structure

- `providers/` one module per source. A provider returns `{"queues": {...}}`.
- `providers/voe.py` reads a schedule that is published only as a picture.
- `providers/outage_data_ua.py` reuses the open data of
  [Baskerville42/outage-data-ua](https://github.com/Baskerville42/outage-data-ua) (MIT) for the regions that it covers.
- `update.py` runs all providers and merges the result. A failing region keeps its old data.

## Adding a region

Add a module to `providers/`, register it in `providers/__init__.py`.

The schedules come from the system operators. Check their pages for the actual state, this project is not official.
