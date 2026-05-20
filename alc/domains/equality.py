from __future__ import annotations

from alc.core.patterns import split_eq, normalize_spaces
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class EqSymmStrategy:
    name = "equality.symm"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        parsed = split_eq(state.goal)
        if parsed is None:
            return []
        lhs, rhs = map(normalize_spaces, parsed)
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            hp = split_eq(h.type)
            if hp is None:
                continue
            a, b = map(normalize_spaces, hp)
            if a == rhs and b == lhs:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Flip an equality hypothesis",
                    lean_code=f"by\n  exact {h.name}.symm",
                    explanation=(
                        f"The goal is `{lhs} = {rhs}`.",
                        f"Hypothesis `{h.name}` proves the reverse equality `{rhs} = {lhs}`.",
                        "The missing bridge is symmetry of equality.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.45,
                    confidence=0.97,
                    tags=("equality", "symmetry"),
                    generated_by=self.name,
                ))
        return out


class EqTransStrategy:
    name = "equality.trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        parsed = split_eq(state.goal)
        if parsed is None:
            return []
        lhs, rhs = map(normalize_spaces, parsed)
        edges: list[tuple[str, str, str]] = []
        for h in state.hypotheses:
            hp = split_eq(h.type)
            if hp is None:
                continue
            a, b = map(normalize_spaces, hp)
            edges.append((a, b, h.name))
        out: list[ProofSuggestion] = []
        for a, mid, h1 in edges:
            if a != lhs:
                continue
            for mid2, b, h2 in edges:
                if mid == mid2 and b == rhs:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Abduce an equality-transitivity bridge",
                        lean_code=f"by\n  exact Eq.trans {h1} {h2}",
                        explanation=(
                            f"The goal asks for `{lhs} = {rhs}`.",
                            f"The local context has `{lhs} = {mid}` and `{mid} = {rhs}`.",
                            "The missing bridge is transitivity of equality.",
                        ),
                        prerequisites=(f"{h1} : {lhs} = {mid}", f"{h2} : {mid} = {rhs}"),
                        cost=0.55,
                        confidence=0.96,
                        tags=("equality", "transitivity"),
                        generated_by=self.name,
                    ))
        return out


class RewriteByEqualityStrategy:
    name = "equality.rw"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = normalize_spaces(state.goal)
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            hp = split_eq(h.type)
            if hp is None:
                continue
            lhs, rhs = map(normalize_spaces, hp)
            if lhs in goal or rhs in goal:
                direction = h.name if lhs in goal else f"← {h.name}"
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Rewrite the goal using a local equality",
                    lean_code=f"by\n  rw [{direction}]",
                    explanation=(
                        f"The goal contains a side of equality hypothesis `{h.name}`.",
                        "The abducted move is to rewrite the goal and let Lean create the simpler residual goal.",
                    ),
                    prerequisites=(str(h),),
                    cost=1.0,
                    confidence=0.74,
                    tags=("equality", "rewrite", "skeleton"),
                    generated_by=self.name,
                ))
        return out
