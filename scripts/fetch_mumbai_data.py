#!/usr/bin/env python3
"""Download pinned public Mumbai GTFS and OSM archives into gitignored data/raw/.

Verifies expected byte sizes and checksums (MD5/SHA-256) so clean clones can
reproduce the Mumbai corridor build without committing raw archives to Git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"

SOURCES = [
    {
        "id": "mumbai-gtfs-mdb-3138",
        "snapshot_id": "mdb-3138-202612250028",
        "url": "https://files.mobilitydatabase.org/mdb-3138/mdb-3138-202612250028/mdb-3138-202612250028.zip",
        "dest": RAW_DIR / "mdb-3138-202612250028" / "mdb-3138-202612250028.zip",
        "expected_bytes": 18548845,
        "expected_md5": "c533cdabad14445f01ef161a122c6b3c",
        "expected_sha256": "4eb61ca5aa3448ccfaaafc6026844ae26dd1180fca2a8165995089c4b6c558b5",
    },
    {
        "id": "osm-western-zone-261228",
        "snapshot_id": "western-zone-261228",
        "url": "https://download.geofabrik.de/asia/india/western-zone/western-zone-261228.osm.pbf",
        "dest": RAW_DIR / "geofabrik" / "western-zone-261228.osm.pbf",
        "expected_bytes": 226027011,
        "expected_md5": "f5f8311b6d5d9dac47154944e20a6179",
        "expected_sha256": "f3106d6a0d4857bd3b7b8b740a0b4287630713a770abd7eb11f1a8487d9d289d",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_archive(path: Path, src: dict) -> tuple[int, str, str]:
    size = path.stat().st_size
    if size != src["expected_bytes"]:
        raise RuntimeError(f"Size mismatch for {src['id']}: got {size}, expected {src['expected_bytes']}")
    digest = sha256_file(path)
    if digest != src["expected_sha256"]:
        raise RuntimeError(f"SHA-256 mismatch for {src['id']}: got {digest}, expected {src['expected_sha256']}")
    md5 = md5_file(path)
    if md5 != src["expected_md5"]:
        raise RuntimeError(f"MD5 mismatch for {src['id']}: got {md5}, expected {src['expected_md5']}")
    return size, digest, md5


def fetch_archive(src: dict, force: bool = False) -> tuple[bool, str, int, str, str]:
    """Publish only verified downloads. Keep any previous file on failure."""
    dest = src["dest"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        timestamp = datetime.fromtimestamp(dest.stat().st_mtime, tz=timezone.utc)
        return False, timestamp.isoformat(), *verify_archive(dest, src)

    req = urllib.request.Request(src["url"], headers={"User-Agent": "Nirbadh-Round2-Intake/1.0"})
    candidate = dest.with_name(f"{dest.name}.{uuid.uuid4().hex}.part")
    stream = candidate.open("xb")
    try:
        with stream as out, urllib.request.urlopen(req, timeout=180) as resp:
            received = 0
            while chunk := resp.read(1024 * 1024):
                received += len(chunk)
                if received > src["expected_bytes"]:
                    raise RuntimeError(f"Size exceeds pinned length for {src['id']}")
                out.write(chunk)
        verified = verify_archive(candidate, src)
        candidate.replace(dest)
    finally:
        candidate.unlink(missing_ok=True)
    return True, datetime.now(tz=timezone.utc).isoformat(), *verified


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch pinned Mumbai GTFS + OSM raw archives into data/raw/.")
    parser.add_argument("--force", action="store_true", help="Re-download files even if already present")
    parser.add_argument("--only", choices=[s["id"] for s in SOURCES], default=None, help="Fetch a single archive")
    args = parser.parse_args()

    results = []
    for src in SOURCES:
        if args.only and src["id"] != args.only:
            continue
        dest: Path = src["dest"]
        print(f"Fetching {src['id']} -> {dest.relative_to(REPO_ROOT)} ...", flush=True)
        downloaded, ts_utc, size, digest, md5 = fetch_archive(src, force=args.force)
        rec = {
            "id": src["id"],
            "snapshot_id": src["snapshot_id"],
            "url": src["url"],
            "local_path": str(dest.relative_to(REPO_ROOT)).replace("\\", "/"),
            "downloaded_now": downloaded,
            "retrieved_at_utc": ts_utc,
            "size_bytes": size,
            "sha256": digest,
            "md5": md5,
        }
        results.append(rec)
        print(f"OK {src['id']}: {size} bytes, sha256={digest}, md5={md5}", flush=True)

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
