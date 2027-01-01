"""Local Windows launcher for the built Mumbai dashboard."""
import asyncio
from pathlib import Path
import socket
import sys
import webbrowser

import httpx
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend import create_app
from backend.env import load_env


class Dashboard(uvicorn.Server):
    async def main_loop(self):
        port = self.servers[0].sockets[0].getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=15) as client:
            health = (await client.get("healthz")).raise_for_status().json()
            if health["study_id"] != "mumbai-dadar-best212":
                raise RuntimeError("Unexpected study")
            (await client.get("")).raise_for_status()
            if "--check" in sys.argv:
                (await client.get("study")).raise_for_status()
                result = (await client.post("compare", json={
                    "study_id": health["study_id"], "revision": health["revision"],
                    "case_id": "BOTH", "slots": 1, "request_id": "launch"
                })).raise_for_status().json()
                print("One-slot recommendation:", result["roles"]["recommended"], flush=True)
        print(f"Nirbadh is ready at {url}  Press Ctrl+C to stop.", flush=True)
        if "--no-browser" not in sys.argv:
            await asyncio.to_thread(webbrowser.open_new_tab, url)
        await super().main_loop()


if __name__ == "__main__":
    load_env()
    app = create_app(ROOT / "data/studies/mumbai/study.json")
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", 8000))
        except OSError as error:
            if getattr(error, "winerror", None) != 10048:
                raise
            listener.bind(("127.0.0.1", 0))
        config = uvicorn.Config(app, host="127.0.0.1", port=listener.getsockname()[1])
        Dashboard(config).run(sockets=[listener])
