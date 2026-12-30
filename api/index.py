"""Vercel Python serverless ASGI entrypoint for the Nirbadh Contract C API.

Local single-process launch (`python -m backend`) remains completely unchanged.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi import FastAPI

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app import create_app  # noqa: E402

DEFAULT_STUDY = REPO_ROOT / "data" / "studies" / "mumbai" / "study.json"
FALLBACK_STUDY = REPO_ROOT / "data" / "derived" / "mumbai" / "study.json"
V1_SHA256 = "51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972"


def build_app(study_path: Path | None = None) -> FastAPI:
    if study_path is not None:
        resolved = Path(study_path)
    else:
        env_path = os.environ.get("STUDY_PATH", "").strip()
        if env_path:
            resolved = Path(env_path)
        elif DEFAULT_STUDY.is_file():
            resolved = DEFAULT_STUDY
        else:
            resolved = FALLBACK_STUDY

    api = create_app(study_path=resolved, frontend_dist=None)
    loaded = api.state.service.require_loaded()
    if loaded.study_sha256 != V1_SHA256:
        raise RuntimeError(
            f"Expected frozen Mumbai v1 study ({V1_SHA256}), got {loaded.study_sha256}"
        )

    @api.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {
            "status": "ok",
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "study_sha256": loaded.study_sha256,
        }

    return api


app = build_app()
