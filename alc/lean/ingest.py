from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
from typing import Iterable

from alc.lean.state import LeanState, parse_tactic_state
from alc.lean.verification import LeanVerifier
from alc.lean.bridge import ensure_bridge_built


@dataclass(frozen=True)
class LeanJsonMessage:
    severity: str
    kind: str
    data: str
    file_name: str | None = None
    line: int | None = None
    column: int | None = None
    caption: str = ""

    @classmethod
    def from_json_obj(cls, obj: dict) -> "LeanJsonMessage":
        pos = obj.get("pos") or {}
        return cls(
            severity=str(obj.get("severity", "")),
            kind=str(obj.get("kind", "")),
            data=str(obj.get("data", "")),
            file_name=obj.get("fileName"),
            line=pos.get("line"),
            column=pos.get("column"),
            caption=str(obj.get("caption", "")),
        )


@dataclass(frozen=True)
class IngestedProofState:
    """A tactic state emitted by Lean itself, then parsed into ALC's IR."""

    raw: str
    state: LeanState
    message: LeanJsonMessage

    def pretty(self) -> str:
        return self.state.pretty()


@dataclass(frozen=True)
class LeanIngestionResult:
    ok: bool
    command: tuple[str, ...]
    stdout: str
    stderr: str
    returncode: int
    messages: tuple[LeanJsonMessage, ...]
    states: tuple[IngestedProofState, ...]
    traced_file: str

    def first_state(self) -> LeanState:
        if not self.states:
            raise ValueError("Lean ingestion produced no tactic states. Add `trace_state` or use injection.")
        return self.states[0].state


class LeanStateIngestor:
    """Ingest proof states by asking Lean to elaborate a file and emit JSON diagnostics.

    This is intentionally more modest and more robust than claiming a full editor
    RPC integration. Lean's own elaborator prints the state via `trace_state`; ALC
    parses that compiler-emitted state. The untrusted companion still only suggests
    code; Lean remains the checker for any final proof.

    Usage patterns:
      * keep explicit `trace_state` commands in a Lean file and call capture_file;
      * put `-- ALC_TRACE` where a trace should be injected;
      * call capture_source(..., inject_after_first_by=True) for small examples.
    """

    TRACE_MARKER = "-- ALC_TRACE"

    def __init__(self, lean_exe: str | None = None, lean_path: str | None = None):
        self.lean_exe = lean_exe or shutil.which("lean") or "/mnt/data/lean-4.29.1-linux/bin/lean"
        # Build the tiny ALC.Bridge module when available so files importing it
        # can be ingested directly. Failure is harmless for files not using it.
        ensure_bridge_built(self.lean_exe)
        self.lean_path = lean_path if lean_path is not None else LeanVerifier._discover_lean_path()

    def capture_file(
        self,
        path: str | Path,
        *,
        inject_marker: bool = True,
        inject_after_first_by: bool = False,
        timeout: int = 60,
    ) -> LeanIngestionResult:
        src_path = Path(path)
        source = src_path.read_text(encoding="utf-8")
        if inject_marker or inject_after_first_by:
            traced = self.inject_trace(source, inject_marker=inject_marker, inject_after_first_by=inject_after_first_by)
        else:
            traced = source
        return self.capture_source(traced, base_path=src_path, timeout=timeout)

    def capture_source(
        self,
        source: str,
        *,
        base_path: str | Path | None = None,
        timeout: int = 60,
    ) -> LeanIngestionResult:
        suffix = ".lean"
        prefix = "alc_trace_"
        directory = None
        if base_path is not None:
            directory = str(Path(base_path).resolve().parent)
        with tempfile.NamedTemporaryFile("w", suffix=suffix, prefix=prefix, dir=directory, encoding="utf-8", delete=False) as f:
            f.write(source)
            traced_path = f.name
        try:
            return self._run_json(Path(traced_path), timeout=timeout)
        finally:
            try:
                os.unlink(traced_path)
            except OSError:
                pass

    def _run_json(self, path: Path, *, timeout: int) -> LeanIngestionResult:
        env = os.environ.copy()
        if self.lean_path:
            env["LEAN_PATH"] = self.lean_path
        cmd = (self.lean_exe, "--json", str(path))
        try:
            proc = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=timeout)
        except Exception as e:  # noqa: BLE001
            return LeanIngestionResult(False, cmd, "", str(e), 127, (), (), str(path))
        messages = tuple(self._parse_json_lines(proc.stdout))
        states = tuple(self._extract_states(messages))
        # A file containing `sorry` returns success in Lean but emits a warning.
        # For ingestion, success means Lean ran and at least one state was captured.
        ok = proc.returncode == 0 and bool(states)
        return LeanIngestionResult(ok, cmd, proc.stdout, proc.stderr, proc.returncode, messages, states, str(path))

    @staticmethod
    def _parse_json_lines(stdout: str) -> Iterable[LeanJsonMessage]:
        for line in stdout.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield LeanJsonMessage.from_json_obj(obj)

    @staticmethod
    def _extract_states(messages: Iterable[LeanJsonMessage]) -> Iterable[IngestedProofState]:
        for msg in messages:
            data = msg.data.strip()
            if data.startswith("ALC_STATE"):
                data = data[len("ALC_STATE"):].strip()
            if "⊢" not in data and "|-" not in data:
                continue
            # A custom bridge may separate multiple unsolved goals by a delimiter.
            blocks = [b.strip() for b in data.split("\n---\n") if b.strip()]
            for block in blocks:
                try:
                    state = parse_tactic_state(block)
                except ValueError:
                    continue
                yield IngestedProofState(block, state, msg)

    @classmethod
    def inject_trace(
        cls,
        source: str,
        *,
        inject_marker: bool = True,
        inject_after_first_by: bool = False,
    ) -> str:
        if inject_marker and cls.TRACE_MARKER in source:
            return source.replace(cls.TRACE_MARKER, "trace_state")
        if "trace_state" in source:
            return source
        if inject_after_first_by:
            return cls._inject_after_first_by(source)
        return source

    @staticmethod
    def _inject_after_first_by(source: str) -> str:
        lines = source.splitlines()
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped == "by" or stripped.endswith(" := by") or stripped.endswith(" by"):
                indent = line[: len(line) - len(line.lstrip())]
                # Most theorem bodies have tactics indented two spaces under `by`.
                lines.insert(i + 1, f"{indent}  trace_state")
                return "\n".join(lines) + ("\n" if source.endswith("\n") else "")
        raise ValueError("Could not find a `by` line for trace injection.")
