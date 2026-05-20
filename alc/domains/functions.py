from __future__ import annotations

from alc.core.patterns import split_top_level, normalize_spaces, strip_outer_parens
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def split_imp(src: str) -> tuple[str, str] | None:
    parts = split_top_level(strip_outer_parens(src), "→")
    if len(parts) == 2:
        return normalize_spaces(parts[0]), normalize_spaces(parts[1])
    return None


class ApplyImplicationStrategy:
    name = "logic.apply_implication"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = normalize_spaces(state.goal)
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            imp = split_imp(h.type)
            if imp is None:
                continue
            antecedent, consequent = imp
            if consequent == goal and antecedent in facts:
                hp = facts[antecedent]
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Apply a local implication to a matching fact",
                    lean_code=f"by\n  exact {h.name} {hp}",
                    explanation=(
                        f"Hypothesis `{h.name}` has type `{antecedent} → {consequent}`.",
                        f"Hypothesis `{hp}` proves the antecedent `{antecedent}`.",
                        "The missing bridge is modus ponens.",
                    ),
                    prerequisites=(str(h), f"{hp} : {antecedent}"),
                    cost=0.5,
                    confidence=0.96,
                    tags=("logic", "implication", "application"),
                    generated_by=self.name,
                ))
        return out


class ApplyForallStrategy:
    name = "logic.apply_forall"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        # A deliberately conservative textual pattern:
        # h : ∀ x, P x   and goal P a   => exact h a
        goal = normalize_spaces(state.goal)
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            ty = normalize_spaces(h.type)
            if not ty.startswith("∀ ") or "," not in ty:
                continue
            binder, body = ty[2:].split(",", 1)
            var = binder.strip().split()[0]
            body = body.strip()
            if var not in body:
                continue
            # Try to infer the argument by one textual replacement hole.
            prefix, suffix = body.split(var, 1)
            if goal.startswith(prefix) and goal.endswith(suffix):
                arg = goal[len(prefix): len(goal) - len(suffix) if suffix else None].strip()
                if arg:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Specialize a universal hypothesis",
                        lean_code=f"by\n  exact {h.name} {arg}",
                        explanation=(
                            f"Hypothesis `{h.name}` is universal.",
                            f"The goal matches its body after specializing `{var}` to `{arg}`.",
                        ),
                        prerequisites=(str(h),),
                        cost=0.7,
                        confidence=0.82,
                        tags=("logic", "forall", "specialization"),
                        generated_by=self.name,
                    ))
        return out

class ImplicationTransStrategy:
    name = "logic.implication_trans"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal_imp = split_imp(state.goal)
        if goal_imp is None:
            return []
        P, R = goal_imp
        imps = []
        for h in state.hypotheses:
            imp = split_imp(h.type)
            if imp is not None:
                imps.append((imp[0], imp[1], h.name))
        out = []
        for a, Q, hPQ in imps:
            if a != P:
                continue
            for Q2, b, hQR in imps:
                if Q == Q2 and b == R:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Compose two local implications",
                        lean_code=f"by\n  intro hALC\n  exact {hQR} ({hPQ} hALC)",
                        explanation=(
                            f"The goal asks for `{P} → {R}`.",
                            f"The context has `{hPQ} : {P} → {Q}` and `{hQR} : {Q} → {R}`.",
                            "The missing bridge is composition of implications.",
                        ),
                        prerequisites=(f"{hPQ} : {P} → {Q}", f"{hQR} : {Q} → {R}"),
                        cost=0.6,
                        confidence=0.93,
                        tags=("logic", "implication", "transitivity", "composition"),
                        generated_by=self.name,
                    ))
        return out

class ApplyBinaryImplicationStrategy:
    name = "logic.apply_binary_implication"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = normalize_spaces(state.goal)
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out = []
        for h in state.hypotheses:
            parts = split_top_level(strip_outer_parens(h.type), "→")
            if len(parts) != 3:
                continue
            A, B, C = map(normalize_spaces, parts)
            if C == goal and A in facts and B in facts:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Apply a two-premise local implication",
                    lean_code=f"by\n  exact {h.name} {facts[A]} {facts[B]}",
                    explanation=(
                        f"Hypothesis `{h.name}` has premises `{A}` and `{B}` and conclusion `{C}`.",
                        "Both premises appear in the local context.",
                    ),
                    prerequisites=(str(h), f"{facts[A]} : {A}", f"{facts[B]} : {B}"),
                    cost=0.52,
                    confidence=0.94,
                    tags=("logic", "implication", "application"),
                    generated_by=self.name,
                ))
        return out
