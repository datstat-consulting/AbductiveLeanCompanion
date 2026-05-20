from __future__ import annotations

from alc.core.patterns import split_top_level, normalize_spaces, strip_outer_parens
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def split_subset(src: str) -> tuple[str, str] | None:
    parts = split_top_level(strip_outer_parens(src), "⊆")
    if len(parts) == 2:
        return normalize_spaces(parts[0]), normalize_spaces(parts[1])
    return None


def split_mem(src: str) -> tuple[str, str] | None:
    parts = split_top_level(strip_outer_parens(src), "∈")
    if len(parts) == 2:
        return normalize_spaces(parts[0]), normalize_spaces(parts[1])
    return None


class SubsetTransStrategy:
    name = "set.subset_trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        parsed = split_subset(state.goal)
        if parsed is None:
            return []
        A, C = parsed
        edges: list[tuple[str, str, str]] = []
        for h in state.hypotheses:
            hp = split_subset(h.type)
            if hp is not None:
                edges.append((hp[0], hp[1], h.name))
        out: list[ProofSuggestion] = []
        for a, B, hAB in edges:
            if a != A:
                continue
            for B2, c, hBC in edges:
                if B == B2 and c == C:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Abduce an intermediate subset bridge",
                        lean_code=f"by\n  intro x hx\n  exact {hBC} ({hAB} hx)",
                        explanation=(
                            f"The goal asks for `{A} ⊆ {C}`.",
                            f"The context has `{A} ⊆ {B}` and `{B} ⊆ {C}`.",
                            "The missing bridge is transitivity of subset inclusion.",
                        ),
                        prerequisites=(f"{hAB} : {A} ⊆ {B}", f"{hBC} : {B} ⊆ {C}"),
                        cost=0.65,
                        confidence=0.94,
                        tags=("sets", "subset", "transitivity"),
                        generated_by=self.name,
                    ))
        return out


class MemInterStrategy:
    name = "set.mem_inter"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        mem_goal = split_mem(state.goal)
        if mem_goal is None:
            return []
        x, set_expr = mem_goal
        parts = split_top_level(strip_outer_parens(set_expr), "∩")
        if len(parts) != 2:
            return []
        A, B = map(normalize_spaces, parts)
        fact = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        hA = fact.get(f"{x} ∈ {A}")
        hB = fact.get(f"{x} ∈ {B}")
        if not hA or not hB:
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Build membership in an intersection",
            lean_code=f"by\n  exact ⟨{hA}, {hB}⟩",
            explanation=(
                f"The goal is membership in `{A} ∩ {B}`.",
                f"The context separately proves membership in `{A}` and `{B}`.",
            ),
            prerequisites=(f"{hA} : {x} ∈ {A}", f"{hB} : {x} ∈ {B}"),
            cost=0.55,
            confidence=0.93,
            tags=("sets", "membership", "intersection"),
            generated_by=self.name,
        )]


class MemInterElimStrategy:
    name = "set.mem_inter_elim"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal_mem = split_mem(state.goal)
        if goal_mem is None:
            return []
        x, target = goal_mem
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            hp = split_mem(h.type)
            if hp is None:
                continue
            hx, set_expr = hp
            if hx != x:
                continue
            parts = [normalize_spaces(p) for p in split_top_level(strip_outer_parens(set_expr), "∩")]
            if len(parts) == 2 and target in parts:
                idx = parts.index(target) + 1
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Project membership out of an intersection",
                    lean_code=f"by\n  exact {h.name}.{idx}",
                    explanation=(
                        f"Hypothesis `{h.name}` proves `{x} ∈ {set_expr}`.",
                        f"The goal asks for the `{target}` component of that intersection membership.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.4,
                    confidence=0.95,
                    tags=("sets", "membership", "intersection", "projection"),
                    generated_by=self.name,
                ))
        return out

class MemUnionStrategy:
    name = "set.mem_union"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        mem_goal = split_mem(state.goal)
        if mem_goal is None:
            return []
        x, set_expr = mem_goal
        parts = split_top_level(strip_outer_parens(set_expr), "∪")
        if len(parts) != 2:
            return []
        A, B = map(normalize_spaces, parts)
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out = []
        hA = facts.get(f"{x} ∈ {A}")
        hB = facts.get(f"{x} ∈ {B}")
        if hA:
            out.append(ProofSuggestion(
                name=self.name,
                title="Introduce membership in the left side of a union",
                lean_code=f"by\n  exact Or.inl {hA}",
                explanation=(f"The goal is membership in `{A} ∪ {B}`.", f"`{hA}` proves membership in the left side."),
                prerequisites=(f"{hA} : {x} ∈ {A}",),
                cost=0.55,
                confidence=0.93,
                tags=("sets", "membership", "union"),
                generated_by=self.name,
            ))
        if hB:
            out.append(ProofSuggestion(
                name=self.name,
                title="Introduce membership in the right side of a union",
                lean_code=f"by\n  exact Or.inr {hB}",
                explanation=(f"The goal is membership in `{A} ∪ {B}`.", f"`{hB}` proves membership in the right side."),
                prerequisites=(f"{hB} : {x} ∈ {B}",),
                cost=0.55,
                confidence=0.93,
                tags=("sets", "membership", "union"),
                generated_by=self.name,
            ))
        return out
