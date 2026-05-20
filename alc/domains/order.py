from __future__ import annotations

from alc.core.patterns import split_top_level, split_leq, normalize_spaces, strip_outer_parens
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def _all_nat(state: LeanState, *names: str) -> bool:
    for name in names:
        hyp = state.hypothesis_named(name)
        if hyp is None or hyp.type != "Nat":
            return False
    return True


def split_lt(src: str) -> tuple[str, str] | None:
    # Avoid treating ≤ as < plus something; use exact top-level separator.
    if "≤" in src:
        return None
    parts = split_top_level(strip_outer_parens(src), "<")
    if len(parts) == 2:
        return normalize_spaces(parts[0]), normalize_spaces(parts[1])
    return None


class LeTransStrategy:
    name = "order.le_trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = split_leq(state.goal)
        if goal is None:
            return []
        x, z = map(normalize_spaces, goal)
        edges: list[tuple[str, str, str]] = []
        for h in state.hypotheses:
            parsed = split_leq(h.type)
            if parsed is None:
                continue
            a, b = map(normalize_spaces, parsed)
            edges.append((a, b, h.name))
        out: list[ProofSuggestion] = []
        for a, y, hxy in edges:
            if a != x:
                continue
            for y2, b, hyz in edges:
                if y2 == y and b == z:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Abduce an intermediate order bridge",
                        lean_code=f"by\n  exact {'Nat.le_trans' if _all_nat(state, x, y, z) else 'le_trans'} {hxy} {hyz}",
                        explanation=(
                            f"The goal asks for `{x} ≤ {z}`.",
                            f"The hypotheses provide `{x} ≤ {y}` and `{y} ≤ {z}`.",
                            "The missing bridge is transitivity of `≤`.",
                        ),
                        prerequisites=(f"{hxy} : {x} ≤ {y}", f"{hyz} : {y} ≤ {z}"),
                        cost=0.7,
                        confidence=0.95,
                        tags=("order", "transitivity"),
                        generated_by=self.name,
                    ))
        return out


class LtTransStrategy:
    name = "order.lt_trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = split_lt(state.goal)
        if goal is None:
            return []
        x, z = goal
        edges: list[tuple[str, str, str]] = []
        for h in state.hypotheses:
            parsed = split_lt(h.type)
            if parsed is not None:
                edges.append((parsed[0], parsed[1], h.name))
        out: list[ProofSuggestion] = []
        for a, y, hxy in edges:
            if a != x:
                continue
            for y2, b, hyz in edges:
                if y2 == y and b == z:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Abduce a strict-order transitivity bridge",
                        lean_code=f"by\n  exact {'Nat.lt_trans' if _all_nat(state, x, y, z) else 'lt_trans'} {hxy} {hyz}",
                        explanation=(
                            f"The goal asks for `{x} < {z}`.",
                            f"The hypotheses provide `{x} < {y}` and `{y} < {z}`.",
                            "The missing bridge is transitivity of `<`.",
                        ),
                        prerequisites=(f"{hxy} : {x} < {y}", f"{hyz} : {y} < {z}"),
                        cost=0.7,
                        confidence=0.95,
                        tags=("order", "strict", "transitivity"),
                        generated_by=self.name,
                    ))
        return out


class MixedLtLeTransStrategy:
    name = "order.mixed_lt_le_trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = split_lt(state.goal)
        if goal is None:
            return []
        x, z = goal
        le_edges: list[tuple[str, str, str]] = []
        lt_edges: list[tuple[str, str, str]] = []
        for h in state.hypotheses:
            le = split_leq(h.type)
            if le is not None:
                le_edges.append((normalize_spaces(le[0]), normalize_spaces(le[1]), h.name))
            lt = split_lt(h.type)
            if lt is not None:
                lt_edges.append((lt[0], lt[1], h.name))
        out: list[ProofSuggestion] = []
        for a, y, hxy in le_edges:
            if a != x:
                continue
            for y2, b, hyz in lt_edges:
                if y == y2 and b == z:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Bridge `≤` then `<` into a strict inequality",
                        lean_code=f"by\n  exact {'Nat.lt_of_le_of_lt' if _all_nat(state, x, y, z) else 'lt_of_le_of_lt'} {hxy} {hyz}",
                        explanation=(
                            f"The goal asks for `{x} < {z}`.",
                            f"The context has `{x} ≤ {y}` and `{y} < {z}`.",
                            "The missing bridge is `lt_of_le_of_lt`.",
                        ),
                        prerequisites=(f"{hxy} : {x} ≤ {y}", f"{hyz} : {y} < {z}"),
                        cost=0.75,
                        confidence=0.93,
                        tags=("order", "mixed", "transitivity"),
                        generated_by=self.name,
                    ))
        for a, y, hxy in lt_edges:
            if a != x:
                continue
            for y2, b, hyz in le_edges:
                if y == y2 and b == z:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Bridge `<` then `≤` into a strict inequality",
                        lean_code=f"by\n  exact {'Nat.lt_of_lt_of_le' if _all_nat(state, x, y, z) else 'lt_of_lt_of_le'} {hxy} {hyz}",
                        explanation=(
                            f"The goal asks for `{x} < {z}`.",
                            f"The context has `{x} < {y}` and `{y} ≤ {z}`.",
                            "The missing bridge is `lt_of_lt_of_le`.",
                        ),
                        prerequisites=(f"{hxy} : {x} < {y}", f"{hyz} : {y} ≤ {z}"),
                        cost=0.75,
                        confidence=0.93,
                        tags=("order", "mixed", "transitivity"),
                        generated_by=self.name,
                    ))
        return out
