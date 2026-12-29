#!/usr/bin/env python3
"""Clean-copy reproducibility and leak check for Sachin's owned files (P5-T1 prep).

Verifies:
1. No personal email addresses or local user paths leak into tracked files under
   data/fixtures/hand/, data/manifests/, scripts/, or SACHIN.md.
2. Python scripts under scripts/ never reference gitignored reference files.
3. scripts/build_hand_fixture.py reproduces data/fixtures/hand/study.json and
   display.geojson after newline normalization with zero ignored files.
4. scripts/fetch_mumbai_data.py pins non-null byte sizes, MD5, and SHA-256
   digests for both Mumbai archives.
5. Optionally verify a supplied Mumbai study against the freeze and run the
   engine without an OSM cache, standalone display file or raw archives.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_hand_fixture import build_hand_study
import fetch_mumbai_data

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LOCAL_PATH_PATTERNS = [
    ("windows_users_path", re.compile(r"[A-Za-z]:\\Users\\", re.IGNORECASE)),
    ("unix_users_path", re.compile(r"/Users/[A-Za-z0-9._-]+/")),
    ("onedrive_desktop", re.compile(r"OneDrive[/\\]Desktop", re.IGNORECASE)),
]
IGNORED_REF_TOKENS = (
    "Incursion2027",
    "Nirbadh.pptx",
    "Nirbadh_Submission_Answers",
    "SKYDIVE_HANDOFF",
    "AGENTS.md",
)


def owned_files() -> list[Path]:
    paths: list[Path] = []
    for rel in ("data/fixtures/hand", "data/manifests", "scripts"):
        root = REPO_ROOT / rel
        if root.exists():
            for p in sorted(root.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    paths.append(p)
    sachin_md = REPO_ROOT / "SACHIN.md"
    if sachin_md.exists():
        paths.append(sachin_md)
    return paths


def check_mumbai_study(path: Path) -> None:
    from scripts.check_v1_reconciliation import CASES_PATH, CROSSWALK_PATH, REGISTER_PATH, digest, verify_freeze
    from scripts.validate_study import validate_contract_a, verify_engine_runs

    # Match the service's UTF-8 loader, including rejection of UTF-16 or a BOM.
    data = json.loads(path.read_text(encoding="utf-8"))
    register = json.loads(REGISTER_PATH.read_bytes())
    fingerprint = digest(data)
    if fingerprint != register["study_canonical_sha256"]:
        raise ValueError("Mumbai study does not match the frozen canonical SHA-256")
    verify_freeze(data, json.loads(CASES_PATH.read_bytes()), json.loads(CROSSWALK_PATH.read_bytes()), register)
    study, cases, actions = validate_contract_a(data)
    verify_engine_runs(study, cases, actions, data["criticality_targets"])
    print(f"MUMBAI BUNDLE PASS: {fingerprint}, {len(data['features']['features'])} embedded features, "
          f"{len(cases)} cases at 0, 1 and 2 slots.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mumbai-study", type=Path, help="Check a supplied frozen v1 study, without source downloads")
    args = parser.parse_args()
    issues: list[str] = []
    files = owned_files()
    self_path = Path(__file__).resolve()

    for p in files:
        text = p.read_text(encoding="utf-8")
        rel = str(p.relative_to(REPO_ROOT)).replace("\\", "/")
        if p.resolve() == self_path:
            continue
        emails = EMAIL_RE.findall(text)
        if emails:
            issues.append(f"{rel}: found email-like string(s): {emails}")
        for label, rx in LOCAL_PATH_PATTERNS:
            if rx.search(text):
                issues.append(f"{rel}: found {label}")
        if p.suffix == ".py":
            for tok in IGNORED_REF_TOKENS:
                if tok in text:
                    issues.append(f"{rel}: references gitignored local file token {tok!r}")

    # read_text normalizes checkout-specific CRLF and LF line endings.
    study = build_hand_study()
    expected_study = json.dumps(study, indent=2, ensure_ascii=False) + "\n"
    expected_geo = json.dumps(study["features"], indent=2, ensure_ascii=False) + "\n"

    actual_study = (REPO_ROOT / "data" / "fixtures" / "hand" / "study.json").read_text(encoding="utf-8")
    actual_geo = (REPO_ROOT / "data" / "fixtures" / "hand" / "display.geojson").read_text(encoding="utf-8")
    if actual_study != expected_study:
        issues.append("data/fixtures/hand/study.json differs from build_hand_fixture.py")
    if actual_geo != expected_geo:
        issues.append("data/fixtures/hand/display.geojson differs from build_hand_fixture.py")

    # Verify fetch_mumbai_data.py pins all checksums and sizes
    if len(fetch_mumbai_data.SOURCES) != 2:
        issues.append(f"fetch_mumbai_data.py expected 2 sources, found {len(fetch_mumbai_data.SOURCES)}")
    for src in fetch_mumbai_data.SOURCES:
        for field in ("expected_bytes", "expected_md5", "expected_sha256"):
            if not src.get(field):
                issues.append(f"fetch_mumbai_data.py source {src['id']} missing pinned {field}")

    if args.mumbai_study:
        try:
            check_mumbai_study(args.mumbai_study)
        except (OSError, ValueError, KeyError) as exc:
            issues.append(f"Mumbai study: {exc}")

    if issues:
        for item in issues:
            print(f"ISSUE: {item}", file=sys.stderr)
        sys.exit(1)

    print(
        f"CLEAN REPLAY CHECK PASS: scanned {len(files) - 1} owned files (excludes this checker), "
        f"hand fixture matches after newline normalization, {len(fetch_mumbai_data.SOURCES)} sources pinned."
    )


if __name__ == "__main__":
    main()
