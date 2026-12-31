"""Optional provider data. Never changes the recovery study or its evidence."""
import json
import math
import os
from pathlib import Path
from threading import Lock
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from .navigation import roads

MAX_BYTES = 2_000_000
TITLES = {1: "Accident", 2: "Fog", 3: "Hazard", 4: "Rain", 5: "Ice", 6: "Congestion",
          7: "Lane closed", 8: "Road closed", 9: "Road works", 10: "Wind",
          11: "Flooding", 14: "Vehicle breakdown"}


def _number(v):
    return type(v) in (float, int) and abs(v) < 1e12 and math.isfinite(v)


def _read(stream):
    body = stream.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Oversize update")
    return json.loads(body)


def observations(places, now=None):
    """An operator-controlled local JSON file, replaced atomically by a data provider."""
    now = time.time() if now is None else now
    path = os.environ.get("NIRBADH_OBSERVATIONS")
    empty = {"beds": {}, "speeds": {}, "source": None}
    if not path:
        return empty
    try:
        with Path(path).open("rb") as f:
            data = _read(f)
    except (ValueError, OSError, RecursionError):
        return empty
    if not isinstance(data, dict) or not isinstance(data.get("source"), str):
        return empty
    name = data["source"].strip()
    if not name or len(name) > 100:
        return empty

    result = {**empty, "source": name}
    for field, age in (("beds", 900), ("speeds", 300)):
        rows = data.get(field)
        if not isinstance(rows, dict) or not rows:
            continue
        allowed = ({k for k, p in places.items() if p.get("category") == "hospital"}
                   if field == "beds" else {e.asset for e in roads()[1]})
        for key, row in rows.items():
            if key not in allowed or not isinstance(row, dict):
                continue
            stamp, value = row.get("observed_at"), row.get("value")
            if not _number(stamp) or not 0 <= now-stamp < age:
                continue
            valid = (type(value) is int and 0 <= value <= 10000 if field == "beds"
                     else _number(value) and (value == 0 or 1 <= value <= 120))
            if valid:
                result[field][key] = {"value": value, "observed_at": stamp}
    return result


def parse_incidents(data):
    if not isinstance(data, dict) or not isinstance(data.get("incidents"), list):
        raise ValueError("Invalid traffic response")
    result = []
    for row in data["incidents"][:300]:
        if not isinstance(row, dict):
            continue
        props, geom = row.get("properties"), row.get("geometry")
        if not isinstance(props, dict) or not isinstance(geom, dict):
            continue
        coords = geom.get("coordinates")
        if geom.get("type") == "Point":
            coords = [coords]
        elif geom.get("type") != "LineString":
            continue
        if not isinstance(coords, list) or not 1 <= len(coords) <= 2000:
            continue
        if not all(isinstance(p, list) and len(p) == 2 and all(map(_number, p)) and
                   72 < p[0] < 74 and 18 < p[1] < 20 for p in coords):
            continue
        category = props.get("iconCategory")
        if type(category) is not int:
            continue
        delay = props.get("delay")
        result.append({"title": TITLES.get(category, "Traffic incident"), "coords": coords,
                       "delay": delay if _number(delay) and delay > 0 else None})
    if data["incidents"] and not result:
        raise ValueError("Missing traffic geometry")
    return result


class Traffic:
    """Single corridor request, independent of trip and GPS, cached per worker."""
    def __init__(self):
        self.lock = Lock()
        self.expires = 0
        self.cached = None

    def get(self):
        key = os.environ.get("TOMTOM_API_KEY")
        if not key:
            return {"status": "unconfigured", "incidents": []}
        with self.lock:
            if time.monotonic() < self.expires:
                return self.cached
            query = urlencode({
                "key": key, "bbox": "72.825,18.990,72.865,19.035",
                "fields": "{incidents{geometry{type,coordinates},properties{iconCategory,delay}}}",
                "timeValidityFilter": "present", "language": "en-GB"
            })
            try:
                with urlopen("https://api.tomtom.com/traffic/services/5/incidentDetails?" + query,
                             timeout=4) as response:
                    incidents = parse_incidents(_read(response))
                self.cached = {"status": "current", "incidents": incidents, "checked": time.time()}
            except (OSError, ValueError, RecursionError):
                # Never expose a provider error containing the authentication query.
                self.cached = {"status": "unavailable", "incidents": []}
            self.expires = time.monotonic()+60
            return self.cached
