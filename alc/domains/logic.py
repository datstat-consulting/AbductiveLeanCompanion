from __future__ import annotations

from alc.core.patterns import split_conjunction, normalize_spaces
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class AndFromHypothesisStrategy:
    name = "logic.and_from_hypothesis"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal_parts = [normalize_spaces(p) for p in split_conjunction(state.goal)]
        if len(goal_parts) < 2:
            return []
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            hyp_parts = [normalize_spaces(p) for p in split_conjunction(h.type)]
            if len(hyp_parts) < 2:
                continue
            if set(goal_parts).issubset(set(hyp_parts)):
                names = [f"h_{i}" for i in range(len(hyp_parts))]
                assignments = dict(zip(hyp_parts, names))
                destruct = "rcases " + h.name + " with " + "⟨" + ", ".join(names) + "⟩"
                exact = "exact ⟨" + ", ".join(assignments[p] for p in goal_parts) + "⟩"
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Abduce conjunction reordering from an existing conjunctive hypothesis",
                    lean_code=f"by\n  {destruct}\n  {exact}",
                    explanation=(
                        f"The goal is a conjunction with components {goal_parts}.",
                        f"Hypothesis `{h.name}` contains all needed components, possibly in a different order.",
                        "The missing bridge is to destruct the hypothesis and rebuild the goal.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.8,
                    confidence=0.92,
                    tags=("logic", "conjunction", "abduction"),
                    generated_by=self.name,
                ))
        return out


class ConstructorStrategy:
    name = "logic.constructor"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        if "∧" not in state.goal:
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Split a conjunction goal",
            lean_code="by\n  constructor\n  · admit\n  · admit",
            explanation=(
                "The goal is a conjunction.",
                "The natural first move is to split it into independent subgoals.",
            ),
            cost=2.0,
            confidence=0.7,
            tags=("logic", "skeleton"),
            generated_by=self.name,
        )]

class IffMpMprStrategy:
    name = "logic.iff_mp_mpr"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = normalize_spaces(state.goal)
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            parts = [normalize_spaces(p) for p in h.type.split("↔")]
            if len(parts) != 2:
                continue
            left, right = parts
            if goal == right and left in facts:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Use the forward direction of an iff",
                    lean_code=f"by\n  exact {h.name}.mp {facts[left]}",
                    explanation=(
                        f"Hypothesis `{h.name}` proves `{left} ↔ {right}`.",
                        f"The context contains `{facts[left]} : {left}`.",
                        "The missing bridge is the forward implication of the equivalence.",
                    ),
                    prerequisites=(str(h), f"{facts[left]} : {left}"),
                    cost=0.55,
                    confidence=0.91,
                    tags=("logic", "iff", "application"),
                    generated_by=self.name,
                ))
            if goal == left and right in facts:
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Use the reverse direction of an iff",
                    lean_code=f"by\n  exact {h.name}.mpr {facts[right]}",
                    explanation=(
                        f"Hypothesis `{h.name}` proves `{left} ↔ {right}`.",
                        f"The context contains `{facts[right]} : {right}`.",
                        "The missing bridge is the reverse implication of the equivalence.",
                    ),
                    prerequisites=(str(h), f"{facts[right]} : {right}"),
                    cost=0.55,
                    confidence=0.91,
                    tags=("logic", "iff", "application"),
                    generated_by=self.name,
                ))
        return out


class OrIntroStrategy:
    name = "logic.or_intro"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        parts = [normalize_spaces(p) for p in state.goal.split("∨")]
        if len(parts) != 2:
            return []
        left, right = parts
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        out: list[ProofSuggestion] = []
        if left in facts:
            out.append(ProofSuggestion(
                name=self.name,
                title="Introduce the left side of a disjunction",
                lean_code=f"by\n  exact Or.inl {facts[left]}",
                explanation=(
                    f"The goal is `{left} ∨ {right}`.",
                    f"The context already proves the left disjunct by `{facts[left]}`.",
                ),
                prerequisites=(f"{facts[left]} : {left}",),
                cost=0.45,
                confidence=0.94,
                tags=("logic", "or", "constructor"),
                generated_by=self.name,
            ))
        if right in facts:
            out.append(ProofSuggestion(
                name=self.name,
                title="Introduce the right side of a disjunction",
                lean_code=f"by\n  exact Or.inr {facts[right]}",
                explanation=(
                    f"The goal is `{left} ∨ {right}`.",
                    f"The context already proves the right disjunct by `{facts[right]}`.",
                ),
                prerequisites=(f"{facts[right]} : {right}",),
                cost=0.45,
                confidence=0.94,
                tags=("logic", "or", "constructor"),
                generated_by=self.name,
            ))
        return out


class ExistsIntroStrategy:
    name = "logic.exists_intro"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        # Conservative textual pattern:
        # a : α, ha : P a ⊢ ∃ x, P x  ==> exact ⟨a, ha⟩
        goal = normalize_spaces(state.goal)
        if not goal.startswith("∃ ") or "," not in goal:
            return []
        binder, body = goal[2:].split(",", 1)
        var = binder.strip().split()[0]
        body = body.strip()
        out: list[ProofSuggestion] = []
        for witness in state.hypotheses:
            w = witness.name
            instantiated = normalize_spaces(body.replace(var, w))
            for proof in state.hypotheses:
                if normalize_spaces(proof.type) == instantiated:
                    out.append(ProofSuggestion(
                        name=self.name,
                        title="Provide an existential witness from the local context",
                        lean_code=f"by\n  exact ⟨{w}, {proof.name}⟩",
                        explanation=(
                            f"The goal asks for an existential witness satisfying `{body}`.",
                            f"The local object `{w}` makes the body become `{instantiated}`.",
                            f"Hypothesis `{proof.name}` proves that instantiated body.",
                        ),
                        prerequisites=(str(witness), str(proof)),
                        cost=0.75,
                        confidence=0.82,
                        tags=("logic", "exists", "witness"),
                        generated_by=self.name,
                    ))
        return out


class AndFromSeparateHypothesesStrategy:
    name = "logic.and_from_separate_hypotheses"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal_parts = [normalize_spaces(p) for p in split_conjunction(state.goal)]
        if len(goal_parts) != 2:
            return []
        facts = {normalize_spaces(h.type): h.name for h in state.hypotheses}
        if all(p in facts for p in goal_parts):
            code = "by\n  exact ⟨" + ", ".join(facts[p] for p in goal_parts) + "⟩"
            return [ProofSuggestion(
                name=self.name,
                title="Build conjunction from separate local facts",
                lean_code=code,
                explanation=(
                    f"The goal is the conjunction `{goal_parts[0]} ∧ {goal_parts[1]}`.",
                    "Each conjunct already appears as a separate local hypothesis.",
                    "The abducted bridge is constructor introduction with both witnesses supplied directly.",
                ),
                prerequisites=tuple(f"{facts[p]} : {p}" for p in goal_parts),
                cost=0.45,
                confidence=0.94,
                tags=("logic", "conjunction", "constructor"),
                generated_by=self.name,
            )]
        return []
