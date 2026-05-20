from __future__ import annotations

import re
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class TendstoCauchySeqStrategy:
    name = "analysis.tendsto_cauchySeq"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        if not goal.startswith("CauchySeq "):
            return []
        seq = goal[len("CauchySeq "):].strip()
        out: list[ProofSuggestion] = []
        for h in state.hypotheses:
            # Typical mathlib shape: h : Tendsto a atTop (𝓝 L)
            if re.search(rf"\bTendsto\s+{re.escape(seq)}\s+atTop\s+\(𝓝\s+.+\)", h.type):
                out.append(ProofSuggestion(
                    name=self.name,
                    title="Use convergence to abduce Cauchy-ness",
                    lean_code=f"by\n  exact {h.name}.cauchySeq",
                    explanation=(
                        f"The goal is `CauchySeq {seq}`.",
                        f"Hypothesis `{h.name}` states that `{seq}` tends to a limit along `atTop`.",
                        "The mathematical bridge is: every convergent sequence in a uniform space is Cauchy.",
                    ),
                    prerequisites=(str(h), "import Mathlib.Topology.UniformSpace.Cauchy"),
                    cost=0.5,
                    confidence=0.96,
                    tags=("analysis", "topology", "sequence", "mathlib"),
                    generated_by=self.name,
                ))
        return out


class EpsilonTriangleBridgeStrategy:
    name = "analysis.epsilon_triangle_bridge"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        if not goal.startswith("CauchySeq "):
            return []
        seq = goal[len("CauchySeq "):].strip()
        limit_hyps = [h for h in state.hypotheses if h.type.startswith(f"Tendsto {seq} atTop")]
        if not limit_hyps:
            return []
        h = limit_hyps[0]
        return [ProofSuggestion(
            name=self.name,
            title="Expand the human ε/2 triangle proof plan",
            lean_code=(
                "by\n"
                "  -- Abduced proof plan, useful when avoiding the one-line lemma.\n"
                "  -- 1. unfold CauchySeq / Cauchy filter definition\n"
                "  -- 2. take ε > 0\n"
                "  -- 3. use convergence with ε/2\n"
                "  -- 4. insert the limit point and apply the triangle inequality\n"
                "  -- 5. close arithmetic by positivity and linarith/norm_num\n"
                f"  exact {h.name}.cauchySeq"
            ),
            explanation=(
                "The planner can either use the compiled mathlib lemma or expose the textbook proof.",
                "The missing witness is ε/2.",
                "The missing term bridge is inserting the limit point between two sequence values.",
            ),
            prerequisites=(str(h), "triangle inequality", "half_pos", "eventual bounds from Tendsto"),
            cost=1.4,
            confidence=0.85,
            tags=("analysis", "epsilon", "proof-plan"),
            generated_by=self.name,
        )]


class ContinuousAtTendstoStrategy:
    name = "analysis.continuousAt_tendsto"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        m = re.match(r"Tendsto\s+(.+)\s+\(𝓝\s+(.+)\)\s+\(𝓝\s+\((.+)\s+(.+)\)\)", goal)
        if not m:
            return []
        f, x, gf, gx = m.group(1).strip(), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()
        if f != gf or x != gx:
            return []
        for h in state.hypotheses:
            if h.type.strip() == f"ContinuousAt {f} {x}":
                return [ProofSuggestion(
                    name=self.name,
                    title="Use continuity as a Tendsto statement",
                    lean_code=f"by\n  exact {h.name}",
                    explanation=(
                        f"The goal is the `Tendsto` form of continuity of `{f}` at `{x}`.",
                        f"Hypothesis `{h.name}` already states `ContinuousAt {f} {x}`.",
                        "In Lean, `ContinuousAt` unfolds/coerces to this Tendsto statement.",
                    ),
                    prerequisites=(str(h),),
                    cost=0.35,
                    confidence=0.93,
                    tags=("analysis", "continuity", "tendsto"),
                    generated_by=self.name,
                )]
        return []


class ContinuousAtCompositionStrategy:
    name = "analysis.continuousAt_comp"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        m = re.match(r"ContinuousAt\s+\(fun\s+\w+\s+=>\s+(.+)\s+\((.+)\s+\w+\)\)\s+(.+)$", goal)
        if not m:
            return []
        g, f, x = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        hf = hg = None
        for h in state.hypotheses:
            ty = h.type.strip()
            if ty == f"ContinuousAt {f} {x}":
                hf = h.name
            if ty == f"ContinuousAt {g} ({f} {x})":
                hg = h.name
        if hf and hg:
            return [ProofSuggestion(
                name=self.name,
                title="Use composition of continuity at a point",
                lean_code=f"by\n  exact {hg}.comp {x} {hf}",
                explanation=(
                    "The goal asks for continuity of a composition.",
                    f"`{hf}` gives continuity of the inner map; `{hg}` gives continuity of the outer map at the image point.",
                    "The abducted bridge is the chain rule for continuity.",
                ),
                prerequisites=(f"{hf} : ContinuousAt {f} {x}", f"{hg} : ContinuousAt {g} ({f} {x})"),
                cost=0.8,
                confidence=0.86,
                tags=("analysis", "continuity", "composition"),
                generated_by=self.name,
            )]
        return []


class TendstoAddStrategy:
    name = "analysis.tendsto_add"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        # Goal: Tendsto (fun n => a n + b n) atTop (𝓝 (L + M))
        m = re.match(r"Tendsto\s+\(fun\s+n\s+=>\s+(.+)\s+n\s+\+\s+(.+)\s+n\)\s+atTop\s+\(𝓝\s+\((.+)\s+\+\s+(.+)\)\)", goal)
        if not m:
            return []
        a, b, L, M = [x.strip() for x in m.groups()]
        ha = hb = None
        for h in state.hypotheses:
            ty = h.type.strip()
            if ty == f"Tendsto {a} atTop (𝓝 {L})":
                ha = h.name
            if ty == f"Tendsto {b} atTop (𝓝 {M})":
                hb = h.name
        if ha and hb:
            return [ProofSuggestion(
                name=self.name,
                title="Use algebra of limits: sum of limits",
                lean_code=f"by\n  exact {ha}.add {hb}",
                explanation=(
                    f"The goal is convergence of the pointwise sum `{a} + {b}`.",
                    f"`{ha}` and `{hb}` give convergence of the summands.",
                    "The abducted bridge is compatibility of `Tendsto` with addition.",
                ),
                prerequisites=(f"{ha} : Tendsto {a} atTop (𝓝 {L})", f"{hb} : Tendsto {b} atTop (𝓝 {M})"),
                cost=0.65,
                confidence=0.89,
                tags=("analysis", "limits", "algebra"),
                generated_by=self.name,
            )]
        return []


class LimitUniqueStrategy:
    name = "analysis.limit_unique"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        eq = re.match(r"(.+)\s+=\s+(.+)$", goal)
        if not eq:
            return []
        L, M = eq.group(1).strip(), eq.group(2).strip()
        for h1 in state.hypotheses:
            m1 = re.match(r"Tendsto\s+(.+)\s+atTop\s+\(𝓝\s+" + re.escape(L) + r"\)", h1.type.strip())
            if not m1:
                continue
            seq = m1.group(1).strip()
            for h2 in state.hypotheses:
                if h2.name == h1.name:
                    continue
                if h2.type.strip() == f"Tendsto {seq} atTop (𝓝 {M})":
                    return [ProofSuggestion(
                        name=self.name,
                        title="Use uniqueness of limits",
                        lean_code=f"by\n  exact {h1.name}.unique {h2.name}",
                        explanation=(
                            f"Both hypotheses describe the same object `{seq}` tending to two candidate limits.",
                            f"The goal identifies those limits: `{L} = {M}`.",
                            "The abducted bridge is uniqueness of limits in a separated space.",
                        ),
                        prerequisites=(str(h1), str(h2), "separation assumptions as required by Mathlib"),
                        cost=0.9,
                        confidence=0.82,
                        tags=("analysis", "limits", "uniqueness"),
                        generated_by=self.name,
                    )]
        return []


class MonotoneBoundedConvergesPlanStrategy:
    name = "analysis.monotone_bounded_converges_plan"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = state.goal.strip()
        if not (goal.startswith("∃ L, Tendsto ") or goal.startswith("Exists fun L => Tendsto ")):
            return []
        has_mono = [h for h in state.hypotheses if "Monotone" in h.type]
        has_bdd = [h for h in state.hypotheses if "BddAbove" in h.type or "Bounded" in h.type or "IsBounded" in h.type]
        if has_mono and has_bdd:
            return [ProofSuggestion(
                name=self.name,
                title="Use the monotone convergence theorem",
                lean_code=(
                    "by\n"
                    "  -- Abduced proof plan: apply the monotone convergence theorem.\n"
                    "  -- Typical route: let L be the supremum of the range, prove a_n ≤ L,\n"
                    "  -- and use least-upper-bound/Archimedean reasoning to prove Tendsto a atTop (𝓝 L).\n"
                    "  aesop"
                ),
                explanation=(
                    "The goal asks for existence of a limit.",
                    "The context contains monotonicity and boundedness data.",
                    "The abducted high-level bridge is the monotone convergence theorem.",
                ),
                prerequisites=tuple(str(h) for h in (has_mono + has_bdd)),
                cost=2.0,
                confidence=0.62,
                tags=("analysis", "limits", "supremum", "plan"),
                generated_by=self.name,
            )]
        return []
