"""CLI entry point for single-process local launch.

Usage (from repository root):
  python -m backend --study data/fixtures/hand/study.json
  python -m backend --study data/studies/mumbai/study.json --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .app import DEFAULT_FRONTEND_DIST, DEFAULT_HAND_STUDY, create_app
from .env import load_env


def main() -> None:
    import uvicorn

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
