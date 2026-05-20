from __future__ import annotations

from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class SimpAlgebraStrategy:
    name = "algebra.simp"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        triggers = ["⁻¹ *", "* 1", "1 *", "+ 0", "0 +", "-", "=", "⊤", "⊥"]
        if not any(t in goal for t in triggers):
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Try canonical simplification",
            lean_code="by\n  simp",
            explanation=(
                "The goal has algebraic or definitional simplification triggers.",
                "The abducted move is to delegate canonical rewrites to Lean's simplifier.",
            ),
            cost=1.1,
            confidence=0.68,
            tags=("algebra", "simp", "canonical"),
            generated_by=self.name,
        )]
