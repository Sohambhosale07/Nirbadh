"""Nirbadh local analyst HTTP service (Contract C — Proposed).

Status: Proposed (P0-T3 scaffold) — awaiting explicit confirmation from Om and
Srushti before freezing Contract C.
"""

CONTRACT_C_STATUS = "proposed"

from .app import create_app

__all__ = ["CONTRACT_C_STATUS", "create_app"]
