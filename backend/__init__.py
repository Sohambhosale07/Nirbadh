"""Nirbadh local analyst HTTP service (Contract C — Frozen).

Status: Frozen after explicit Om (OmvBhoyar) and Srushti (bagadsrushti)
approval of all 12 Contract C rules in PR #8 (29 Dec 2026).
"""

CONTRACT_C_STATUS = "frozen"

from .app import create_app

__all__ = ["CONTRACT_C_STATUS", "create_app"]
