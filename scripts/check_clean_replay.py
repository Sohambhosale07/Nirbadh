#!/usr/bin/env python3
"""Clean-copy reproducibility and leak check for Sachin's owned files (P5-T1 prep).

Verifies:
1. No personal email addresses or local user paths leak into tracked files under
   data/fixtures/hand/, data/manifests/, scripts/, or SACHIN.md.
2. Python scripts under scripts/ never reference gitignored reference files.
3. scripts/build_hand_fixture.py reproduces data/fixtures/hand/study.json and
   display.geojson byte-for-byte in memory with zero ignored files.
4. scripts/fetch_mumbai_data.py pins non-null byte sizes, MD5, and SHA-256
   digests for both Mumbai archives.
"""

from __future__ import annotations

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


def main() -> None:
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

    # Byte-for-byte reproducibility of hand-case fixture
    study = build_hand_study()
    expected_study = json.dumps(study, indent=2, ensure_ascii=False) + "\n"
    expected_geo = json.dumps(study["features"], indent=2, ensure_ascii=False) + "\n"

    actual_study = (REPO_ROOT / "data" / "fixtures" / "hand" / "study.json").read_text(encoding="utf-8")
    actual_geo = (REPO_ROOT / "data" / "fixtures" / "hand" / "display.geojson").read_text(encoding="utf-8")
    if actual_study != expected_study:
        issues.append("data/fixtures/hand/study.json does not match build_hand_fixture.py byte-for-byte")
    if actual_geo != expected_geo:
        issues.append("data/fixtures/hand/display.geojson does not match build_hand_fixture.py byte-for-byte")

    # Verify fetch_mumbai_data.py pins all checksums and sizes
    if len(fetch_mumbai_data.SOURCES) != 2:
        issues.append(f"fetch_mumbai_data.py expected 2 sources, found {len(fetch_mumbai_data.SOURCES)}")
    for src in fetch_mumbai_data.SOURCES:
        for field in ("expected_bytes", "expected_md5", "expected_sha256"):
            if not src.get(field):
                issues.append(f"fetch_mumbai_data.py source {src['id']} missing pinned {field}")

    if issues:
        for item in issues:
            print(f"ISSUE: {item}", file=sys.stderr)
        sys.exit(1)

    print(
        f"CLEAN REPLAY CHECK PASS: scanned {len(files)} owned files, "
        f"hand fixture byte-identical, {len(fetch_mumbai_data.SOURCES)} Mumbai sources fully pinned."
    )


if __name__ == "__main__":
    main()
