from __future__ import annotations

import os
import shutil
from pathlib import Path


def find_lean_exe(explicit: str | None = None) -> str:
    """Locate Lean robustly across the artifact, developer, and user setups."""
    if explicit:
        return explicit
    env = os.environ.get("LEAN_EXE")
    if env and Path(env).exists():
        return env
    found = shutil.which("lean")
    if found:
        return found
    candidates = [
        Path("/mnt/data/lean429/lean-4.29.1-linux/bin/lean"),
        Path("/mnt/data/lean-4.29.1-linux/bin/lean"),
        Path("/mnt/data/lean-4.29.1-linux/bin/lean"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "lean"


def find_lean_home() -> Path | None:
    exe = Path(find_lean_exe())
    if exe.name == "lean" and exe.parent.name == "bin":
        return exe.parent.parent
    return None


def find_cache_root() -> Path | None:
    env = os.environ.get("ALC_CACHE_ROOT")
    if env and Path(env).exists():
        return Path(env)
    candidates = [
        Path("/mnt/data/myproj_cache/MyProject"),
        Path("/mnt/data/myproj_cache_full/MyProject"),
        Path("/mnt/data/MyProject"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None
