"""Paths and small helpers shared by the app and the saver."""
from __future__ import annotations

import os
import sys
import tempfile

__all__ = ["app_root", "backup_root", "is_writable_dir", "asset_path"]


def app_root() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    # gui/xcom_editor/util.py -> repository root
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def is_writable_dir(path: str) -> bool:
    try:
        os.makedirs(path, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".write-test-", dir=path)
        os.close(fd)
        os.unlink(name)
        return True
    except OSError:
        return False


def asset_path(name: str) -> str:
    if getattr(sys, "frozen", False):
        candidates = [
            os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "assets", name),
            os.path.join(getattr(sys, "_MEIPASS", ""), "assets", name),
        ]
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        candidates = [os.path.join(os.path.dirname(here), "assets", name)]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return candidates[0]


def backup_root() -> str:
    candidate = os.path.join(app_root(), "backups")
    if is_writable_dir(candidate):
        return candidate
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    fallback = os.path.join(base, "XCOM Save Editor", "backups")
    os.makedirs(fallback, exist_ok=True)
    return fallback
