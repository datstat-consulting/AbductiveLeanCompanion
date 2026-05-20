from __future__ import annotations

from alc.core.patterns import normalize_spaces, split_eq
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class ExactHypothesisStrategy:
    """Solve goals that are already present in the local context."""

    name = "core.exact_hypothesis"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = normalize_spaces(state.goal)
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            if normalize_spaces(h.type) == goal:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Close the goal with an exact local hypothesis",
                    lean_code=f"by\n  exact {h.name}",
                    explanation=(
                        f"The goal is exactly `{goal}`.",
                        f"Hypothesis `{h.name}` already has this type.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.05,
                    confidence=0.99,
                    tags=("core", "exact", "local-context"),
                    generated_by=self.name,
                ))
        return out


class RflStrategy:
    """Close reflexive equality goals."""

    name = "core.rfl"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        eq = split_eq(state.goal)
        if eq is None:
            return []
        lhs, rhs = map(normalize_spaces, eq)
        if lhs != rhs:
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Close a reflexive equality by `rfl`",
            lean_code="by\n  rfl",
            explanation=(
                f"The goal is `{lhs} = {rhs}`.",
                "Both sides are textually identical, so reflexivity is the canonical proof.",
            ),
            cost=0.05,
            confidence=0.99,
            tags=("core", "equality", "reflexivity"),
            generated_by=self.name,
        )]


class FalseElimStrategy:
    """Use an impossible local context to prove any proposition."""

    name = "core.false_elim"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            if normalize_spaces(h.type) == "False":
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Close the goal by eliminating `False`",
                    lean_code=f"by\n  exact False.elim {h.name}",
                    explanation=(
                        f"Hypothesis `{h.name}` proves `False`.",
                        "By ex falso, any proposition follows.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.15,
                    confidence=0.98,
                    tags=("core", "contradiction", "exfalso"),
                    generated_by=self.name,
                ))
        return out


class ContradictionFromNotStrategy:
    """Use hnp : ¬ P and hp : P to prove any proposition."""

    name = "core.contradiction_from_not"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            ty = normalize_spaces(h.type)
            if not ty.startswith("¬ "):
                continue
            prop = normalize_spaces(ty[2:])
            hp = facts.get(prop)
            if hp:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Derive contradiction from `P` and `¬ P`",
                    lean_code=f"by\n  exact False.elim ({h.name} {hp})",
                    explanation=(
                        f"Hypothesis `{hp}` proves `{prop}`.",
                        f"Hypothesis `{h.name}` proves `¬ {prop}`.",
                        "The abducted bridge is contradiction followed by ex falso.",
                    ),
                    prerequisites=(f"{hp} : {prop}", str(h)),
                    cost=0.25,
                    confidence=0.96,
                    tags=("core", "logic", "contradiction"),
                    generated_by=self.name,
                ))
        return out
