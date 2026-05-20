
from __future__ import annotations

import re
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def _strip(s: str) -> str:
    return " ".join(s.strip().split())


class MeasurableConstStrategy:
    name = "measure.measurable_const"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        mc = re.match(r"Measurable\s+\(fun\s+(\w+)\s+=>\s+(.+)\)$", goal)
        if mc and not re.search(rf"\b{re.escape(mc.group(1))}\b", mc.group(2)):
            return [ProofSuggestion(
                name=self.name,
                title="Use measurability of a constant function",
                lean_code="by\n  exact measurable_const",
                explanation=(
                    "The goal asks for measurability of a constant function.",
                    "The abducted bridge is the standard `measurable_const` lemma.",
                ),
                prerequisites=("measurable-space assumptions",),
                cost=0.55,
                confidence=0.88,
                tags=("measure", "measurable"),
                generated_by=self.name,
            )]
        return []


class MeasurableAddStrategy:
    name = "measure.measurable_add"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"Measurable\s+\(fun\s+x\s+=>\s+(.+)\s+x\s+\+\s+(.+)\s+x\)$", goal)
        if not m:
            return []
        f, g = m.group(1).strip(), m.group(2).strip()
        hf = hg = None
        for h in state.hypotheses:
            ty = _strip(h.type)
            if ty == f"Measurable {f}":
                hf = h.name
            if ty == f"Measurable {g}":
                hg = h.name
        if hf and hg:
            return [ProofSuggestion(
                name=self.name,
                title="Use measurability closed under addition",
                lean_code=f"by\n  exact {hf}.add {hg}",
                explanation=(
                    f"The goal asks for measurability of `{f} + {g}` pointwise.",
                    f"`{hf}` and `{hg}` supply measurability of the summands.",
                    "The abducted bridge is closure of measurable functions under addition.",
                ),
                prerequisites=(f"{hf} : Measurable {f}", f"{hg} : Measurable {g}"),
                cost=0.75,
                confidence=0.84,
                tags=("measure", "measurable", "algebra"),
                generated_by=self.name,
            )]
        return []


class AEStronglyMeasurableFromMeasurableStrategy:
    name = "measure.aestrongly_measurable"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"AEStronglyMeasurable\s+(.+)\s+(.+)$", goal)
        if not m:
            return []
        f, mu = m.group(1).strip(), m.group(2).strip()
        for h in state.hypotheses:
            if _strip(h.type) == f"Measurable {f}":
                return [ProofSuggestion(
                    name=self.name,
                    title="Use measurable implies a.e. strongly measurable",
                    lean_code=f"by\n  exact {h.name}.aestronglyMeasurable",
                    explanation=(
                        f"The goal asks for a.e. strong measurability of `{f}`.",
                        f"Hypothesis `{h.name}` gives measurability.",
                        "The abducted bridge is the standard measurable-to-a.e.-strongly-measurable coercion.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.85,
                    confidence=0.80,
                    tags=("measure", "bochner"),
                    generated_by=self.name,
                )]
        return []


class IntegralAddSkeletonStrategy:
    name = "measure.integral_add_skeleton"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        if "∫" not in goal or "+" not in goal or "=" not in goal:
            return []
        if any("Integrable" in h.type for h in state.hypotheses):
            return [ProofSuggestion(
                name=self.name,
                title="Use linearity of the integral under integrability hypotheses",
                lean_code="by\n  -- Abduced proof plan: use `integral_add` with the available integrability hypotheses.\n  simp [integral_add]",
                explanation=(
                    "The goal has the syntactic shape of integral additivity.",
                    "The context includes integrability hypotheses.",
                    "The abducted bridge is linearity of the integral, with side conditions discharged by the hypotheses.",
                ),
                prerequisites=tuple(str(h) for h in state.hypotheses if "Integrable" in h.type),
                cost=0.95,
                confidence=0.76,
                tags=("measure", "integration", "linearity", "skeleton"),
                generated_by=self.name,
            )]
        return []
