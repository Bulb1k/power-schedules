"""Registry of regions. Each entry gives a title and a function that returns {"queues": {...}}."""
from . import outage_data_ua, voe

PROVIDERS = {voe.REGION: (voe.TITLE, voe.fetch)}
for _region, (_file, _title) in outage_data_ua.REGIONS.items():
    PROVIDERS[_region] = (_title, (lambda r=_region: outage_data_ua.fetch(r)))
