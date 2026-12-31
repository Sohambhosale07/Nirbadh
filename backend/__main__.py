"""CLI entry point for single-process local launch.

Usage (from repository root):
  python -m backend --study data/fixtures/hand/study.json
  python -m backend --study data/studies/mumbai/study.json --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import uvicorn

from .app import DEFAULT_FRONTEND_DIST, DEFAULT_HAND_STUDY, REPO_ROOT, create_app


def load_env(path: Path = REPO_ROOT / ".env") -> None:
    """Read optional keys for local launches. Variables already set win. Vercel uses its own settings."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return
    except UnicodeDecodeError:
        raise SystemExit(f"Save {path.name} as UTF-8 and start again.") from None
    for line in text.splitlines():
        name, separator, value = line.partition("=")
        name = name.strip()
        if separator and name and not name.startswith("#"):
            os.environ.setdefault(name, value.strip().strip("\"'"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Nirbadh local analyst server (Contract C — Proposed)."
    )
    parser.add_argument(
        "--study",
        type=Path,
        default=DEFAULT_HAND_STUDY,
        help="Path to a validated Contract A study.json bundle (default: synthetic hand fixture).",
    )
    parser.add_argument(
        "--frontend-dist",
        type=Path,
        default=DEFAULT_FRONTEND_DIST,
        help="Optional built frontend directory to serve at / when present.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")
    args = parser.parse_args()
    load_env()

    app = create_app(study_path=args.study, frontend_dist=args.frontend_dist)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
