from __future__ import annotations

from dataclasses import dataclass
from alc.lean.state import LeanState, parse_tactic_state
from alc.core.patterns import normalize_spaces, split_eq


@dataclass(frozen=True)
class BaselineResult:
    name: str
    likely_applicable: bool
    note: str


def baseline_applicability(state: LeanState | str) -> list[BaselineResult]:
    """A lightweight, non-authoritative baseline classifier.

    This does not execute Lean. It records which standard Lean-style tactics would
    be plausible baselines for the given proof state. The JAR paper should replace
    or supplement this with actual Lean runs in a complete mathlib environment.
    """
    if isinstance(state, str):
        state = parse_tactic_state(state)
    goal = normalize_spaces(state.goal)
    hyp_types = {normalize_spaces(h.type): h.name for h in state.hypotheses}

    out: list[BaselineResult] = []

    out.append(BaselineResult(
        "assumption/exact",
        goal in hyp_types,
        "Goal is syntactically present in local context." if goal in hyp_types else "No exact local hypothesis detected.",
    ))

    eq = split_eq(goal)
    out.append(BaselineResult(
        "rfl",
        bool(eq and normalize_spaces(eq[0]) == normalize_spaces(eq[1])),
        "Reflexive equality detected." if eq and normalize_spaces(eq[0]) == normalize_spaces(eq[1]) else "Goal is not a textually reflexive equality.",
    ))

    simp_triggers = ["⁻¹ *", "* 1", "1 *", "+ 0", "0 +", "=", "⊤", "⊥"]
    out.append(BaselineResult(
        "simp",
        any(t in goal for t in simp_triggers),
        "Goal contains common simplification triggers." if any(t in goal for t in simp_triggers) else "No obvious simplification trigger detected.",
    ))

    out.append(BaselineResult(
        "constructor",
        "∧" in goal or goal.startswith("∃ ") or "∨" in goal,
        "Goal has a logical constructor shape." if ("∧" in goal or goal.startswith("∃ ") or "∨" in goal) else "No obvious constructor shape.",
    ))

    # Aesop is broad; mark plausible for small propositional/local-context states.
    logic_markers = ["Prop", "∧", "∨", "→", "↔", "False", "¬ "]
    local_logic = any(any(m in h.type for m in logic_markers) for h in state.hypotheses) or any(m in goal for m in logic_markers)
    out.append(BaselineResult(
        "aesop",
        local_logic,
        "Small logical/local-context shape where rule search is a plausible baseline." if local_logic else "No obvious propositional rule-search shape.",
    ))

    out.append(BaselineResult(
        "exact?/apply?",
        bool(state.hypotheses),
        "There is local context and library search could be attempted." if state.hypotheses else "No local hypotheses to guide term search.",
    ))

    return out
