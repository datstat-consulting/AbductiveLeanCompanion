from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessResult:
    returncode: int
    stdout: str
    stderr: str
    seconds: float


def run_hard_timeout(cmd: tuple[str, ...] | list[str], *, env: dict[str, str] | None = None, cwd: str | Path | None = None, timeout: int = 60) -> ProcessResult:
    t0 = time.perf_counter()
    try:
        proc = subprocess.Popen(
            list(cmd),
            cwd=str(cwd) if cwd is not None else None,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except Exception as e:  # noqa: BLE001
        return ProcessResult(127, "", repr(e), time.perf_counter() - t0)
    deadline = t0 + timeout
    while True:
        rc = proc.poll()
        if rc is not None:
            try:
                out, err = proc.communicate(timeout=5)
            except Exception:
                out, err = "", ""
            return ProcessResult(rc, out or "", err or "", time.perf_counter() - t0)
        if time.perf_counter() > deadline:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            try:
                out, err = proc.communicate(timeout=5)
            except Exception:
                out, err = "", ""
            return ProcessResult(124, out or "", (err or "") + "\nTIMEOUT", time.perf_counter() - t0)
        time.sleep(0.05)
