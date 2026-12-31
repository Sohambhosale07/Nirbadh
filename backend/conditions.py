"""Optional provider data. Never changes the recovery study or its evidence."""
from functools import lru_cache
import hashlib
from http.client import HTTPException
import json
import math
import os
from pathlib import Path
from threading import Lock
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .navigation import roads

MAX_BYTES = 2_000_000
TITLES = {1: "Accident", 2: "Fog", 3: "Hazard", 4: "Rain", 5: "Ice", 6: "Congestion",
          7: "Lane closed", 8: "Road closed", 9: "Road works", 10: "Wind",
          11: "Flooding", 14: "Vehicle breakdown"}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Refuse all redirects so upstream responses cannot trigger SSRF or downgrade HTTPS.
        raise HTTPError(newurl, code, "Redirect refused", headers, fp)


_OPENER = build_opener(_NoRedirect())
urlopen = _OPENER.open


def _reject_constant(token):
    raise ValueError(f"Non-finite JSON constant: {token}")


def _number(v):
    return type(v) in (float, int) and abs(v) < 1e12 and math.isfinite(v)


def _read(stream):
    body = stream.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Oversize update")
    return json.loads(body, parse_constant=_reject_constant)


@lru_cache(maxsize=1)
def _road_assets():
    return frozenset(e.asset for e in roads()[1])


def _valid_observation_doc(data):
    return isinstance(data, dict) and isinstance(data.get("source"), str) and bool(data["source"].strip())


def _token_hash(secret):
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:16] if secret else ""


class Feed:
    """An authorized HTTPS feed, for hosts such as Vercel where no local file can be replaced."""
    def __init__(self):
        self.lock = Lock()
        self.url = self.token_sig = self.cached = None
        self.expires = 0

    def get(self, url):
        token = os.environ.get("NIRBADH_OBSERVATIONS_TOKEN", "").strip()
        token_sig = _token_hash(token)
        with self.lock:
            if url != self.url or token_sig != self.token_sig:
                self.url, self.token_sig, self.cached, self.expires = url, token_sig, None, 0
            if time.monotonic() < self.expires:
                return self.cached
            try:
                request = Request(url, headers={"Accept": "application/json", "User-Agent": "nirbadh"})
                if token:
                    # Unredirected, so another host never receives the token.
                    request.add_unredirected_header("Authorization", "Bearer " + token)
                with urlopen(request, timeout=3) as response:
                    if not response.geturl().lower().startswith("https://"):
                        raise ValueError("Insecure redirect")
                    candidate = _read(response)
                    if _valid_observation_doc(candidate):
                        self.cached = candidate
            except (OSError, ValueError, RecursionError, HTTPException):
                # Keep the last good body. Each record still expires by its own timestamp.
                pass
            self.expires = time.monotonic() + 60
            return self.cached


FEED = Feed()


def observations(places, now=None):
    """Current records from an operator's local JSON file or an authorized HTTPS feed."""
    now = time.time() if now is None else now
    location = os.environ.get("NIRBADH_OBSERVATIONS", "").strip()
    empty = {"beds": {}, "speeds": {}, "source": None, "feed": "unconfigured"}
    if not location:
        return empty
    empty["feed"] = "unavailable"
    if location.lower().startswith("https://"):
        data = FEED.get(location)
    elif "://" in location:
        return empty  # Plain HTTP and other schemes are refused.
    else:
        try:
            with Path(location).open("rb") as f:
                data = _read(f)
        except (ValueError, OSError, RecursionError):
            return empty
    if not _valid_observation_doc(data):
        return empty
    name = data["source"].strip()
    if len(name) > 100:
        return empty

    result = {**empty, "source": name, "feed": "connected"}
    for field, age in (("beds", 900), ("speeds", 300)):
        rows = data.get(field)
        if not isinstance(rows, dict) or not rows:
            continue
        allowed = ({k for k, p in places.items() if p.get("category") == "hospital"}
                   if field == "beds" else _road_assets())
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
    for row in data["incidents"]:
        if len(result) >= 300:
            break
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


def traffic_url(key):
    return "https://api.tomtom.com/traffic/services/5/incidentDetails?" + urlencode({
        "key": key, "bbox": "72.825,18.990,72.865,19.035",
        "fields": "{incidents{geometry{type,coordinates},properties{iconCategory,delay}}}",
        "timeValidityFilter": "present", "language": "en-GB"
    })


class Traffic:
    """Single corridor request, independent of trip and GPS, cached per worker."""
    def __init__(self):
        self.lock = Lock()
        self.key_sig = None
        self.expires = 0
        self.cached = None

    def get(self):
        key = os.environ.get("TOMTOM_API_KEY", "").strip()
        if not key:
            return {"status": "unconfigured", "incidents": []}
        key_sig = _token_hash(key)
        with self.lock:
            if key_sig != self.key_sig:
                self.key_sig, self.cached, self.expires = key_sig, None, 0
            if time.monotonic() < self.expires:
                return self.cached
            try:
                with urlopen(traffic_url(key), timeout=4) as response:
                    if not response.geturl().lower().startswith("https://"):
                        raise ValueError("Insecure redirect")
                    incidents = parse_incidents(_read(response))
                self.cached = {"status": "current", "incidents": incidents, "checked": time.time()}
            except (OSError, ValueError, RecursionError, HTTPException):
                # Never expose a provider error containing the authentication query.
                if (
                    self.cached is None
                    or self.cached.get("status") != "current"
                    or time.time() - self.cached.get("checked", 0) >= 900
                ):
                    self.cached = {"status": "unavailable", "incidents": []}
            self.expires = time.monotonic() + 60
            return self.cached
