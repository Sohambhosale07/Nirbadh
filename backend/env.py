"""Stdlib-only loader for optional local .env configuration files."""

from __future__ import annotations

import os
import re
from pathlib import Path

_VAR_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REPO_ROOT = Path(__file__).resolve().parents[1]


def _strip_inline_comment(value: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double and (idx == 0 or value[idx - 1].isspace()):
            return value[:idx].rstrip()
    return value.rstrip()


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def load_env(path: Path = _REPO_ROOT / ".env") -> None:
    """Read optional keys for local launches. Variables already set win. Vercel uses its own settings."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (FileNotFoundError, IsADirectoryError, PermissionError):
        return
    except UnicodeDecodeError:
        raise SystemExit(f"Save {path.name} as UTF-8 and start again.") from None
    except OSError:
        return
    if "\x00" in text:
        raise SystemExit(f"Remove invalid NUL bytes from {path.name} and start again.")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export ") and len(stripped) > 7:
            stripped = stripped[7:].lstrip()
        name, separator, raw_value = stripped.partition("=")
        name = name.strip()
        if not separator or not _VAR_NAME_RE.match(name):
            continue
        cleaned = _unquote(_strip_inline_comment(raw_value.strip()))
        os.environ.setdefault(name, cleaned)
