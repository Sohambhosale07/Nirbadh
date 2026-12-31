"""Check the optional live connections. Never prints a key, token or feed address.

Local settings:   python -m scripts.check_live_data
Deployed site:    python -m scripts.check_live_data --site https://nirbadh.vercel.app
"""
import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

from backend.conditions import FEED, _read, observations, parse_incidents, traffic_url, urlopen

ROOT = Path(__file__).resolve().parents[1]
REASONS = {401: "the key was rejected", 403: "the key was rejected or has no Traffic API access",
           429: "the daily or per-second limit was reached"}


def check_traffic():
    key = os.environ.get("TOMTOM_API_KEY", "").strip()
    if not key:
        return None, "TOMTOM_API_KEY is not set"
    try:
        with urlopen(traffic_url(key), timeout=10) as response:
            count = len(parse_incidents(_read(response)))
        return True, f"working, {count} incidents in the corridor now"
    except HTTPError as error:
        return False, REASONS.get(error.code, "TomTom answered with an error") + f" (HTTP {error.code})"
    except Exception as error:  # The message could contain the request address and its key.
        return False, f"no usable answer ({type(error).__name__})"


def check_observations(places):
    location = os.environ.get("NIRBADH_OBSERVATIONS", "").strip()
    if not location:
        return None, "NIRBADH_OBSERVATIONS is not set"
    if location.lower().startswith("https://"):
        raw = None
    elif "://" in location:
        return False, "insecure or unsupported feed scheme; use an existing file path or https://"
    else:
        try:
            with Path(location).open("rb") as f:
                raw = _read(f)
        except (OSError, ValueError, RecursionError):
            return False, "could not be read. Use an existing file path or an https:// address returning the documented JSON"
    result = observations(places)
    if result["feed"] != "connected":
        return False, "could not be read. Use an existing file path or an https:// address returning the documented JSON"
    if raw is None:
        raw = FEED.cached or {}
    parts = []
    for field, minutes in (("beds", 15), ("speeds", 5)):
        rows = raw.get(field) if isinstance(raw, dict) and isinstance(raw.get(field), dict) else {}
        ignored = [key for key in rows if key not in result[field]]
        parts.append(f"{field}: {len(result[field])} of {len(rows)} records accepted")
        if ignored:
            parts.append(f"  ignored {', '.join(map(str, ignored[:5]))} (unknown ID, invalid value, future timestamp, or older than {minutes} min)")
    accepted = bool(result["beds"] or result["speeds"])
    return accepted, f"connected to {result['source']}\n    " + "\n    ".join(parts)


def check_site(site):
    try:
        request = Request(site.rstrip("/") + "/conditions?incidents=true", headers={"User-Agent": "nirbadh"})
        with urlopen(request, timeout=30) as response:
            data = _read(response)
    except Exception as error:
        return [("Site check", False, f"could not query /conditions ({type(error).__name__})")]
    if not isinstance(data, dict):
        return [("Site check", False, "unexpected /conditions payload (not a JSON object)")]
    traffic = data.get("traffic") if isinstance(data.get("traffic"), dict) else {}
    incidents = traffic.get("incidents") if isinstance(traffic.get("incidents"), list) else []
    feed = data.get("feed", "not reported by this version")
    beds = data.get("beds") if isinstance(data.get("beds"), dict) else {}
    speeds = data.get("speeds") if isinstance(data.get("speeds"), dict) else {}
    states = {"current": True, "connected": True, "unconfigured": None}
    return [("Traffic", states.get(traffic.get("status"), False), f"{traffic.get('status')}, {len(incidents)} incidents"),
            ("Beds and speeds", states.get(feed, False), f"{feed}, {len(beds)} beds, {len(speeds)} speeds")]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", help="check a deployed site instead of the local settings")
    args = parser.parse_args()
    if args.site:
        rows = check_site(args.site)
    else:
        from backend.env import load_env
        load_env()
        rows = [("Traffic", *check_traffic())]
        if os.environ.get("NIRBADH_OBSERVATIONS", "").strip():
            from backend.app import create_app
            places = create_app(ROOT / "data/studies/mumbai/study.json", frontend_dist=None).state.service.require_loaded().places_index
            rows.append(("Beds and speeds", *check_observations(places)))
        else:
            rows.append(("Beds and speeds", None, "NIRBADH_OBSERVATIONS is not set"))
    for name, ok, text in rows:
        print(f"[{'OK' if ok else 'not set' if ok is None else 'PROBLEM'}] {name}: {text}")
    raise SystemExit(any(ok is False for _, ok, _ in rows))


if __name__ == "__main__":
    main()
