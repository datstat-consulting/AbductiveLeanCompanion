from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import textwrap
from typing import Iterable

from alc.companion import AbductiveLeanCompanion
from alc.lean.ingest import LeanStateIngestor, IngestedProofState
from alc.lean.verification import LeanVerifier, LeanVerificationResult
from alc.strategies.base import ProofSuggestion


@dataclass(frozen=True)
class PatchAttempt:
    marker_number: int
    suggestion: ProofSuggestion
    ok: bool
    verifier: LeanVerificationResult
    source: str


@dataclass(frozen=True)
class AppliedPatch:
    marker_number: int
    state: IngestedProofState
    suggestion: ProofSuggestion
    verifier: LeanVerificationResult


@dataclass(frozen=True)
class LeanSolveResult:
    input_file: str
    output_file: str
    report_file: str
    ok: bool
    fully_certified: bool
    ingestion_ok: bool
    states_seen: int
    patches: tuple[AppliedPatch, ...] = ()
    failed_attempts: tuple[PatchAttempt, ...] = ()
    final_verification: LeanVerificationResult | None = None
    notes: tuple[str, ...] = ()

    def markdown(self) -> str:
        lines: list[str] = [
            "# ALC full Lean integration report",
            "",
            f"Input file: `{self.input_file}`",
            f"Output file: `{self.output_file}`",
            f"States captured: `{self.states_seen}`",
            f"Patches applied: `{len(self.patches)}`",
            f"Final Lean run: `{'OK' if self.ok else 'FAILED'}`",
            f"No-sorry certification: `{'YES' if self.fully_certified else 'NO'}`",
            "",
        ]
        if self.notes:
            lines.append("## Notes")
            lines.append("")
            for n in self.notes:
                lines.append(f"- {n}")
            lines.append("")
        if self.patches:
            lines.append("## Applied patches")
            lines.append("")
            for patch in self.patches:
                msg = patch.state.message
                loc = f"{msg.file_name}:{msg.line}:{msg.column}" if msg.file_name else "unknown"
                lines.extend([
                    f"### Marker {patch.marker_number}",
                    "",
                    f"Lean trace location: `{loc}`",
                    "",
                    "Captured proof state:",
                    "```lean",
                    patch.state.raw,
                    "```",
                    "",
                    f"Chosen strategy: `{patch.suggestion.name}` — {patch.suggestion.title}",
                    f"Confidence: `{patch.suggestion.confidence:.2f}`; cost: `{patch.suggestion.cost:.2f}`",
                    "",
                    "Inserted Lean tactic block:",
                    "```lean",
                    _strip_outer_by(patch.suggestion.lean_code),
                    "```",
                    "",
                ])
        if self.failed_attempts:
            lines.append("## Failed attempts")
            lines.append("")
            for attempt in self.failed_attempts:
                lines.extend([
                    f"- Marker `{attempt.marker_number}`, strategy `{attempt.suggestion.name}`: Lean return code `{attempt.verifier.returncode}`",
                ])
            lines.append("")
        if self.final_verification is not None:
            lines.append("## Final verifier output")
            lines.append("")
            lines.append(f"Command: `{' '.join(self.final_verification.command)}`")
            if self.final_verification.stdout.strip():
                lines.extend(["", "stdout:", "```", self.final_verification.stdout.strip(), "```"])
            if self.final_verification.stderr.strip():
                lines.extend(["", "stderr:", "```", self.final_verification.stderr.strip(), "```"])
        return "\n".join(lines).rstrip() + "\n"


def _strip_outer_by(lean_code: str) -> str:
    """Convert a suggestion of the form `by\n  tac` into a tactic block body."""
    lines = lean_code.strip("\n").splitlines()
    if not lines:
        return ""
    if lines[0].strip() == "by":
        body = lines[1:]
        # Most suggestions indent tactics by two spaces after `by`.
        return textwrap.dedent("\n".join(body)).strip("\n")
    return textwrap.dedent("\n".join(lines)).strip("\n")


def _indent_block(block: str, indent: str) -> list[str]:
    if not block.strip():
        return []
    return [indent + line if line.strip() else line for line in block.splitlines()]


def _is_placeholder_line(line: str) -> bool:
    stripped = line.strip()
    return stripped in {"sorry", "admit", "by_contra?"} or stripped.startswith("sorry --") or stripped.startswith("admit --")


def _is_trace_marker_line(line: str) -> bool:
    stripped = line.strip()
    return stripped == LeanStateIngestor.TRACE_MARKER or stripped == "trace_state"


def count_patch_markers(source: str) -> int:
    return sum(1 for line in source.splitlines() if _is_trace_marker_line(line))


def patch_nth_marker(source: str, marker_index: int, lean_code: str) -> str:
    """Replace the nth marker line and following placeholder with a suggestion.

    This is intentionally conservative. The supported integrated workflow is:

        theorem ... := by
          -- ALC_TRACE
          sorry

    or the same with an explicit `trace_state`. The output keeps the theorem
    header and replaces only the inside of the tactic block.
    """
    lines = source.splitlines()
    marker_lines = [i for i, line in enumerate(lines) if _is_trace_marker_line(line)]
    if marker_index >= len(marker_lines):
        raise IndexError(f"marker_index {marker_index} out of range; found {len(marker_lines)} markers")
    i = marker_lines[marker_index]
    indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
    body = _strip_outer_by(lean_code)
    replacement = _indent_block(body, indent)

    end = i + 1
    # Remove one following placeholder if present. This is the common mode for
    # `-- ALC_TRACE; sorry` holes. If no placeholder exists, insert after removing
    # trace_state/comment only.
    if end < len(lines) and _is_placeholder_line(lines[end]):
        end += 1
    return "\n".join(lines[:i] + replacement + lines[end:]) + "\n"


def has_sorry_or_admit(source: str) -> bool:
    for line in source.splitlines():
        stripped = line.strip()
        if stripped == "sorry" or stripped.startswith("sorry ") or stripped == "admit" or stripped.startswith("admit "):
            return True
    return False


def verifier_mentions_sorry(result: LeanVerificationResult) -> bool:
    blob = f"{result.stdout}\n{result.stderr}"
    return "uses 'sorry'" in blob or "declaration uses 'sorry'" in blob


@dataclass
class LeanAutoSolver:
    companion: AbductiveLeanCompanion = field(default_factory=AbductiveLeanCompanion.default)
    ingestor: LeanStateIngestor = field(default_factory=LeanStateIngestor)
    verifier: LeanVerifier = field(default_factory=LeanVerifier)

    def solve_file(
        self,
        path: str | Path,
        *,
        output_path: str | Path | None = None,
        report_path: str | Path | None = None,
        limit: int = 5,
        timeout: int = 60,
        require_no_sorry: bool = True,
    ) -> LeanSolveResult:
        input_path = Path(path)
        source = input_path.read_text(encoding="utf-8")
        output = Path(output_path) if output_path else input_path.with_suffix(".alc.lean")
        report = Path(report_path) if report_path else input_path.with_suffix(".alc.report.md")

        notes: list[str] = []
        if LeanStateIngestor.TRACE_MARKER not in source and "trace_state" not in source:
            notes.append("No `-- ALC_TRACE` or `trace_state` marker found; nothing was patched.")

        ingestion = self.ingestor.capture_source(
            LeanStateIngestor.inject_trace(source, inject_marker=True),
            base_path=input_path,
            timeout=timeout,
        )
        if not ingestion.states:
            output.write_text(source, encoding="utf-8")
            final = self.verifier.verify_file(output, timeout=timeout)
            result = LeanSolveResult(
                input_file=str(input_path),
                output_file=str(output),
                report_file=str(report),
                ok=final.ok,
                fully_certified=final.ok and not has_sorry_or_admit(source) and not verifier_mentions_sorry(final),
                ingestion_ok=False,
                states_seen=0,
                final_verification=final,
                notes=tuple(notes + ["Lean produced no parseable proof state. Put `-- ALC_TRACE` immediately before a `sorry` hole inside a tactic block."]),
            )
            report.write_text(result.markdown(), encoding="utf-8")
            return result

        current = source
        patches: list[AppliedPatch] = []
        failed: list[PatchAttempt] = []

        # Pair captured states with remaining markers in source order. After each
        # accepted patch, the patched marker is removed, so the next marker to
        # process is again index 0 in the current source.
        for marker_no, state in enumerate(ingestion.states, 1):
            if count_patch_markers(current) == 0:
                notes.append("More Lean states were captured than patch markers; remaining states were reported but not patched.")
                break
            suggestions = self.companion.suggest(state.state, limit=limit)
            accepted: AppliedPatch | None = None
            for suggestion in suggestions:
                try:
                    candidate_source = patch_nth_marker(current, 0, suggestion.lean_code)
                except Exception as e:  # noqa: BLE001
                    notes.append(f"Could not patch marker {marker_no}: {e}")
                    break
                # Verify with a temp source file in the original directory so
                # relative imports behave like the user file.
                candidate_file = output.with_name(output.stem + f".candidate{marker_no}.lean")
                candidate_file.write_text(candidate_source, encoding="utf-8")
                verification = self.verifier.verify_file(candidate_file, timeout=timeout)
                try:
                    candidate_file.unlink()
                except OSError:
                    pass
                failed.append(PatchAttempt(marker_no, suggestion, verification.ok, verification, candidate_source))
                if verification.ok:
                    current = candidate_source
                    accepted = AppliedPatch(marker_no, state, suggestion, verification)
                    patches.append(accepted)
                    break
            if accepted is None:
                notes.append(f"No candidate for marker {marker_no} was accepted by Lean; marker left unchanged.")

        output.write_text(current, encoding="utf-8")
        final = self.verifier.verify_file(output, timeout=timeout)
        fully_certified = final.ok and (not require_no_sorry or (not has_sorry_or_admit(current) and not verifier_mentions_sorry(final)))
        result = LeanSolveResult(
            input_file=str(input_path),
            output_file=str(output),
            report_file=str(report),
            ok=final.ok,
            fully_certified=fully_certified,
            ingestion_ok=ingestion.ok,
            states_seen=len(ingestion.states),
            patches=tuple(patches),
            failed_attempts=tuple(a for a in failed if not a.ok),
            final_verification=final,
            notes=tuple(notes),
        )
        report.write_text(result.markdown(), encoding="utf-8")
        return result
