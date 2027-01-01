"""Keep one Catalog in memory for the web app."""
from epsilon import config
from epsilon.catalog.catalog import Catalog

_loaded = (None, None)  # (file times, Catalog)


def get_catalog():
    """Reload when catalog.db or descriptions.csv changes, so no restart is needed."""
    global _loaded
    paths = (config.CATALOG, config.DESCRIPTIONS)
    stamp = tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in paths)
    if _loaded[0] != stamp:
        _loaded = (stamp, Catalog(*paths))
    return _loaded[1]
