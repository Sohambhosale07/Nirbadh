"""Offline Playwright transport. Exercise real ASGI endpoints and the built site over stdio."""

import base64
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend import create_app


def main():
    os.environ.pop("NIRBADH_OBSERVATIONS", None)
    os.environ.pop("TOMTOM_API_KEY", None)
    path = Path("data/studies/mumbai/study.json" if "--hand" not in sys.argv else "data/fixtures/hand/study.json")
    with TestClient(create_app(path)) as client:
        for line in sys.stdin:
            req = json.loads(line)
            response = client.request(req["method"], req["path"], content=req["body"],
                                      headers={"Content-Type": "application/json"})
            # TestClient already decoded GZipMiddleware's response.
            print(json.dumps({
                "status": response.status_code, "type": response.headers.get("content-type"),
                "body": base64.b64encode(response.content).decode("ascii")
            }), flush=True)


if __name__ == "__main__":
    main()
