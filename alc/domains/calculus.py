
from __future__ import annotations

import re
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def _strip(s: str) -> str:
    return " ".join(s.strip().split())


class DerivConstStrategy:
    name = "calculus.deriv_const"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        # Typical shape: deriv (fun x => c) a = 0
        if re.match(r"deriv\s+\(fun\s+\w+\s+=>\s+.+\)\s+.+\s+=\s+0$", goal):
            return [ProofSuggestion(
                name=self.name,
                title="Use derivative of a constant function",
                lean_code="by\n  simpa using deriv_const' _",
                explanation=(
                    "The goal is a constant-function derivative.",
                    "The abducted bridge is the standard derivative-of-constant lemma.",
                ),
                prerequisites=("field/normed-field differentiability assumptions as required by Mathlib",),
                cost=0.9,
                confidence=0.75,
                tags=("calculus", "derivative"),
                generated_by=self.name,
            )]
        return []


class HasDerivAtUniqueStrategy:
    name = "calculus.hasDerivAt_unique"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"(.+)\s+=\s+(.+)$", goal)
        if not m:
            return []
        lhs, rhs = m.group(1).strip(), m.group(2).strip()
        left = right = None
        for h in state.hypotheses:
            ty = _strip(h.type)
            if ty.startswith("HasDerivAt ") and ty.endswith(f" {lhs}"):
                left = h.name
            if ty.startswith("HasDerivAt ") and ty.endswith(f" {rhs}"):
                right = h.name
        if left and right:
            return [ProofSuggestion(
                name=self.name,
                title="Use uniqueness of the derivative",
                lean_code=f"by\n  exact {left}.unique {right}",
                explanation=(
                    "Two derivative witnesses at the same point explain an equality of derivative values.",
                    "The abducted bridge is uniqueness of `HasDerivAt`.",
                ),
                prerequisites=(f"{left} : HasDerivAt ... {lhs}", f"{right} : HasDerivAt ... {rhs}"),
                cost=1.0,
                confidence=0.72,
                tags=("calculus", "uniqueness"),
                generated_by=self.name,
            )]
        return []


class DifferentiableAtContinuousAtStrategy:
    name = "calculus.differentiableAt_continuousAt"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"ContinuousAt\s+(.+)\s+(.+)$", goal)
        if not m:
            return []
        f, x = m.group(1).strip(), m.group(2).strip()
        for h in state.hypotheses:
            if _strip(h.type) == f"DifferentiableAt 𝕜 {f} {x}":
                return [ProofSuggestion(
                    name=self.name,
                    title="Use differentiability implies continuity",
                    lean_code=f"by\n  exact {h.name}.continuousAt",
                    explanation=(
                        f"The goal is continuity of `{f}` at `{x}`.",
                        f"Hypothesis `{h.name}` states differentiability at that point.",
                        "The abducted bridge is differentiability implies continuity.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.7,
                    confidence=0.90,
                    tags=("calculus", "continuity"),
                    generated_by=self.name,
                )]
        return []
