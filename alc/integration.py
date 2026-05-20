from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from typing import Iterable

from alc.companion import AbductiveLeanCompanion
from alc.lean.bridge import ensure_bridge_built, bridge_olean_root, BridgeBuildResult
from alc.lean.ingest import LeanStateIngestor, LeanIngestionResult
from alc.lean.verification import LeanVerifier, LeanVerificationResult
from alc.strategies.base import ProofSuggestion


@dataclass(frozen=True)
class CandidateAttempt:
    rank: int
    suggestion: ProofSuggestion
    patched_source: str
    verification: LeanVerificationResult | None

    @property
    def verified(self) -> bool:
        return bool(self.verification and self.verification.ok)


@dataclass(frozen=True)
class IntegratedProofResult:
    input_file: Path
    output_file: Path | None
    bridge: BridgeBuildResult
    ingestion: LeanIngestionResult
    attempts: tuple[CandidateAttempt, ...]
    chosen: CandidateAttempt | None

    @property
    def ok(self) -> bool:
        return self.chosen is not None and self.chosen.verified

    def report(self) -> str:
        lines = [
            "# ALC full integration report",
            "",
            f"Input: `{self.input_file}`",
            f"Bridge build: `{'OK' if self.bridge.ok else 'FAILED'}`",
            f"Bridge olean root: `{self.bridge.olean_root}`",
            f"Ingestion command: `{' '.join(self.ingestion.command)}`",
            f"Captured states: `{len(self.ingestion.states)}`",
            "",
        ]
        if not self.bridge.ok:
            lines.extend(["## Bridge build stderr", "", "```", self.bridge.stderr.strip(), "```", ""])
        if not self.ingestion.states:
            lines.append("No tactic state was captured. Use `alc?`, `alc_state`, `-- ALC_TRACE`, or `-- ALC_SOLVE` inside a tactic block.")
            if self.ingestion.stderr:
                lines.extend(["", "Lean stderr:", "```", self.ingestion.stderr.strip(), "```"])
            if self.ingestion.stdout:
                lines.extend(["", "Lean JSON stdout:", "```", self.ingestion.stdout.strip(), "```"])
            return "\n".join(lines)

        first = self.ingestion.states[0]
        lines.extend(["## First ingested state", "", "```lean", first.raw, "```", ""])
        if not self.attempts:
            lines.append("No candidate suggestions were produced for the first ingested state.")
            return "\n".join(lines)
        lines.append("## Candidate attempts")
        lines.append("")
        for att in self.attempts:
            status = "verified" if att.verified else "failed" if att.verification else "not checked"
            lines.append(f"### {att.rank}. {att.suggestion.title} — {status}")
            lines.append("")
            lines.append(f"Strategy: `{att.suggestion.name}`; confidence `{att.suggestion.confidence:.2f}`; cost `{att.suggestion.cost:.2f}`")
            lines.append("")
            lines.append("```lean")
            lines.append(att.suggestion.lean_code)
            lines.append("```")
            if att.verification and not att.verification.ok:
                err = (att.verification.stderr or att.verification.stdout).strip()
                if err:
                    lines.extend(["", "Verifier output:", "```", err[:4000], "```"])
            lines.append("")
        if self.chosen:
            lines.extend(["## Chosen proof", "", f"Wrote: `{self.output_file}`", "", "```lean", self.chosen.suggestion.lean_code, "```"])
        else:
            lines.append("No candidate verified. The suggestions remain advisory only.")
        return "\n".join(lines)


class LeanProofIntegrator:
    """End-to-end Lean/ALC integration driver.

    Pipeline:
      1. Build the small Lean bridge module (`ALC.Bridge`).
      2. Ask Lean to elaborate a source file and emit an `ALC_STATE` diagnostic.
      3. Parse that Lean-emitted state and run the abductive strategy registry.
      4. Patch the source by replacing `alc?`/`alc_state`/`-- ALC_SOLVE`/`-- ALC_TRACE`
         and a following `sorry`/`admit` with candidate tactic code.
      5. Verify candidates by running Lean. Only a Lean-accepted candidate is chosen.
    """

    def __init__(self, *, companion: AbductiveLeanCompanion | None = None, lean_exe: str | None = None):
        self.lean_exe = lean_exe or shutil.which("lean") or "/mnt/data/lean-4.29.1-linux/bin/lean"
        self.bridge = ensure_bridge_built(self.lean_exe)
        # Include the freshly built ALC.Bridge module in both ingestion and verification.
        lean_path = str(bridge_olean_root())
        verifier = LeanVerifier(self.lean_exe)
        if verifier.lean_path:
            lean_path = lean_path + ":" + verifier.lean_path
        self.lean_path = lean_path
        self.ingestor = LeanStateIngestor(self.lean_exe, lean_path=self.lean_path)
        self.verifier = LeanVerifier(self.lean_exe, lean_path=self.lean_path)
        self.companion = companion or AbductiveLeanCompanion.default()

    def solve_file(
        self,
        path: str | Path,
        *,
        out: str | Path | None = None,
        limit: int = 8,
        max_candidates: int = 8,
        verify: bool = True,
        inject_marker: bool = True,
        inject_after_first_by: bool = False,
    ) -> IntegratedProofResult:
        input_file = Path(path)
        source = input_file.read_text(encoding="utf-8")
        ingestion = self.ingestor.capture_file(input_file, inject_marker=inject_marker, inject_after_first_by=inject_after_first_by)
        attempts: list[CandidateAttempt] = []
        chosen: CandidateAttempt | None = None

        if not self.bridge.ok or not ingestion.states:
            return IntegratedProofResult(input_file, Path(out) if out else None, self.bridge, ingestion, tuple(attempts), None)

        state = ingestion.states[0].state
        suggestions = self.companion.suggest(state, limit=limit)[:max_candidates]
        for rank, suggestion in enumerate(suggestions, 1):
            try:
                patched = patch_source_with_suggestion(source, suggestion)
            except ValueError:
                continue
            verification = None
            if verify:
                # Verify from the same directory as the input/output file so
                # relative imports and the compiled ALC.Bridge module behave
                # like the user's real file. Avoid anonymous /tmp sources here;
                # Lean import resolution can be noticeably less predictable when
                # repeated many times in this container.
                base = input_file.with_suffix(".alc_solved.lean")
                candidate_file = base.with_name(base.stem + f".candidate{rank}.lean")
                candidate_file.write_text(patched, encoding="utf-8")
                verification = self.verifier.verify_file(candidate_file, timeout=15)
                try:
                    candidate_file.unlink()
                except OSError:
                    pass
            attempt = CandidateAttempt(rank, suggestion, patched, verification)
            attempts.append(attempt)
            if attempt.verified:
                chosen = attempt
                break

        output_path = Path(out) if out else None
        if chosen:
            if output_path is None:
                output_path = input_file.with_suffix(".alc_solved.lean")
            output_path.write_text(chosen.patched_source, encoding="utf-8")
        return IntegratedProofResult(input_file, output_path, self.bridge, ingestion, tuple(attempts), chosen)


def patch_source_with_suggestion(source: str, suggestion: ProofSuggestion) -> str:
    body = tactic_body_from_lean_code(suggestion.lean_code)
    lines = source.splitlines()
    marker_idx = find_patch_marker(lines)
    if marker_idx is None:
        raise ValueError("No patch marker found. Expected `alc?`, `alc_state`, `-- ALC_SOLVE`, or `-- ALC_TRACE`.")
    indent = leading_ws(lines[marker_idx])
    replacement = [indent + line if line else line for line in body]

    # Replace the marker line itself. If the next meaningful line is a placeholder,
    # consume it as well, since examples normally use `alc?; sorry` or marker + sorry.
    end = marker_idx + 1
    while end < len(lines) and lines[end].strip() == "":
        end += 1
    if end < len(lines) and lines[end].strip() in {"sorry", "admit"}:
        end += 1
    return "\n".join(lines[:marker_idx] + replacement + lines[end:]) + ("\n" if source.endswith("\n") else "")


def find_patch_marker(lines: list[str]) -> int | None:
    markers = ("alc?", "alc_state", "-- ALC_SOLVE", "-- ALC_TRACE")
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped in markers:
            return i
        # Also support `ALC.alc?` if the user has not opened the namespace.
        if stripped in {"ALC.alc?", "ALC.alc_state"}:
            return i
    return None


def leading_ws(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def tactic_body_from_lean_code(code: str) -> list[str]:
    """Convert a suggestion like `by\n  exact h` to tactic-block lines."""
    raw = [ln.rstrip() for ln in code.strip().splitlines()]
    if not raw:
        raise ValueError("Empty Lean suggestion")
    if raw[0].strip() == "by":
        raw = raw[1:]
    # Remove the common two-space indentation used by suggestions.
    nonempty = [ln for ln in raw if ln.strip()]
    if nonempty:
        min_indent = min(len(ln) - len(ln.lstrip()) for ln in nonempty)
        raw = [ln[min_indent:] if len(ln) >= min_indent else ln for ln in raw]
    return raw
