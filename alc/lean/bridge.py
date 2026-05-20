from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess


@dataclass(frozen=True)
class BridgeBuildResult:
    ok: bool
    source: Path
    olean_root: Path
    olean_file: Path
    command: tuple[str, ...]
    stdout: str
    stderr: str
    returncode: int


def package_root() -> Path:
    # alc/lean/bridge.py -> package root
    return Path(__file__).resolve().parents[2]


def bridge_source_path() -> Path:
    return package_root() / "lean" / "ALC" / "Bridge.lean"


def bridge_olean_root() -> Path:
    return package_root() / "generated" / "olean"


def bridge_olean_path() -> Path:
    return bridge_olean_root() / "ALC" / "Bridge.olean"


def ensure_bridge_built(lean_exe: str | None = None, *, force: bool = False, timeout: int = 60) -> BridgeBuildResult:
    """Compile `lean/ALC/Bridge.lean` to an `.olean` importable as `ALC.Bridge`.

    Lean imports compiled `.olean` modules, so full integration examples that use
    `import ALC.Bridge` need this tiny module built first. This function is safe
    to call repeatedly.
    """

    src = bridge_source_path()
    root = bridge_olean_root()
    out = bridge_olean_path()
    lean = lean_exe or shutil.which("lean") or "/mnt/data/lean-4.29.1-linux/bin/lean"
    root.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.exists() and not force and out.stat().st_mtime >= src.stat().st_mtime:
        return BridgeBuildResult(True, src, root, out, (lean, "-o", str(out), str(src)), "", "", 0)

    cmd = (lean, "-o", str(out), str(src))
    env = os.environ.copy()
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=timeout)
        return BridgeBuildResult(proc.returncode == 0, src, root, out, cmd, proc.stdout, proc.stderr, proc.returncode)
    except Exception as e:  # noqa: BLE001
        return BridgeBuildResult(False, src, root, out, cmd, "", str(e), 127)
