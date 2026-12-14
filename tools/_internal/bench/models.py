"""Fetch third-party inference files only when a benchmark run needs them."""

import tempfile
import urllib.request
from pathlib import Path

from .protocol import MODELS, ROOT, sha


def cached_model(name, cache=ROOT / "local"):
    spec = MODELS[name]
    path = cache / spec["cache"]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".download", delete=False) as temp:
            download = Path(temp.name)
        try:
            urllib.request.urlretrieve(spec["url"], download)
            if sha(download) != spec["sha256"]:
                raise ValueError(f"Wrong SHA-256 for downloaded {name}")
            download.replace(path)
        finally:
            download.unlink(missing_ok=True)
    elif sha(path) != spec["sha256"]:
        raise ValueError(f"Wrong SHA-256 for {path}. Check the file before replacing it.")
    return path
