from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

from alc.lean.bridge import bridge_olean_root


@dataclass(frozen=True)
class LeanVerificationResult:
    ok: bool
    command: tuple[str, ...]
    stdout: str
    stderr: str
    returncode: int
    file: str


class LeanVerifier:
    """Best-effort Lean checker for generated candidate files.

    The verifier is not part of the trust base either; it merely calls Lean. A
    successful Lean run means the trusted Lean kernel accepted the artifact.
    """

    def __init__(self, lean_exe: str | None = None, lean_path: str | None = None):
        self.lean_exe = lean_exe or shutil.which("lean") or "/mnt/data/lean-4.29.1-linux/bin/lean"
        self.lean_path = lean_path or self._discover_lean_path()

    def verify_source(self, source: str, *, suffix: str = ".lean", timeout: int = 60) -> LeanVerificationResult:
        with tempfile.NamedTemporaryFile("w", suffix=suffix, encoding="utf-8", delete=False) as f:
            f.write(source)
            path = f.name
        try:
            return self.verify_file(path, timeout=timeout)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    def verify_file(self, path: str | Path, *, timeout: int = 60) -> LeanVerificationResult:
        path = str(path)
        env = os.environ.copy()
        if self.lean_path:
            env["LEAN_PATH"] = self.lean_path
        cmd = (self.lean_exe, path)
        try:
            proc = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=timeout)
            return LeanVerificationResult(proc.returncode == 0, cmd, proc.stdout, proc.stderr, proc.returncode, path)
        except Exception as e:  # noqa: BLE001 - report tool failure cleanly
            return LeanVerificationResult(False, cmd, "", str(e), 127, path)

    @staticmethod
    def _discover_lean_path() -> str:
        candidates = [
            bridge_olean_root(),
            Path("/mnt/data/MyProject/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/mathlib/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/aesop/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/batteries/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/Qq/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/proofwidgets/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/Cli/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/importGraph/.lake/build/lib/lean"),
            Path("/mnt/data/MyProject/.lake/packages/LeanSearchClient/.lake/build/lib/lean"),
        ]
        existing = [str(p) for p in candidates if p.exists()]
        return os.pathsep.join(existing)
