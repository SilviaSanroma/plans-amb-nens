"""HTTP helpers: retries, optional on-disk cache for local development, SODA queries."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)

USER_AGENT = "plans-amb-nens-pipeline/0.1 (open data aggregator)"
CACHE_DIR = Path(os.environ.get("PAN_CACHE_DIR", ".cache/http"))
# Set PAN_CACHE=1 locally to avoid re-downloading the 200 MB Barcelona files on every run.
USE_CACHE = os.environ.get("PAN_CACHE") == "1"


def fetch_bytes(url: str, *, timeout: int = 180, retries: int = 3) -> bytes:
    cache_file = CACHE_DIR / hashlib.sha1(url.encode()).hexdigest()
    if USE_CACHE and cache_file.exists():
        return cache_file.read_bytes()
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if USE_CACHE:
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                cache_file.write_bytes(data)
            return data
        except Exception as e:  # noqa: BLE001 - network errors are varied
            last_err = e
            log.warning("fetch failed (%s/%s) %s: %s", attempt, retries, url[:120], e)
            time.sleep(2 * attempt)
    raise RuntimeError(f"giving up on {url}") from last_err


def fetch_json(url: str, **kw):
    return json.loads(fetch_bytes(url, **kw).decode("utf-8-sig"))


def fetch_text(url: str, encodings=("utf-8-sig", "latin-1"), **kw) -> str:
    raw = fetch_bytes(url, **kw)
    for enc in encodings:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


SOCRATA = "https://analisi.transparenciacatalunya.cat/resource"


def soql(dataset: str, query: str, *, page: int = 5000) -> list[dict]:
    """Run a SoQL query against the Generalitat Socrata portal, paging with LIMIT/OFFSET.

    `query` must not contain LIMIT/OFFSET; it should contain ORDER BY for stable paging.
    """
    rows: list[dict] = []
    offset = 0
    while True:
        q = f"{query} LIMIT {page} OFFSET {offset}"
        url = f"{SOCRATA}/{dataset}.json?" + urllib.parse.urlencode({"$query": q})
        batch = fetch_json(url)
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += page
