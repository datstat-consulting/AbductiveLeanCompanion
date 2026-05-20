
from __future__ import annotations

import re
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


def _strip(s: str) -> str:
    return " ".join(s.strip().split())


class ClosedFromCompactStrategy:
    name = "metric.compact_closed"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"IsClosed\s+(.+)$", goal)
        if not m:
            return []
        s = m.group(1)
        for h in state.hypotheses:
            if _strip(h.type) == f"IsCompact {s}":
                return [ProofSuggestion(
                    name=self.name,
                    title="Infer closedness from compactness",
                    lean_code=f"by\n  exact {h.name}.isClosed",
                    explanation=(
                        f"The goal asks for `IsClosed {s}`.",
                        f"Hypothesis `{h.name}` gives `IsCompact {s}`.",
                        "The abducted bridge is the standard compact-implies-closed theorem in Hausdorff spaces.",
                    ),
                    prerequisites=(str(h), "topological separation assumptions as required by Mathlib"),
                    cost=0.85,
                    confidence=0.86,
                    tags=("topology", "metric", "compactness", "closed"),
                    generated_by=self.name,
                )]
        return []


class CompactUnionStrategy:
    name = "metric.compact_union"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"IsCompact\s+\((.+)\s+∪\s+(.+)\)$", goal)
        if not m:
            return []
        s, t = m.group(1).strip(), m.group(2).strip()
        hs = ht = None
        for h in state.hypotheses:
            ty = _strip(h.type)
            if ty == f"IsCompact {s}":
                hs = h.name
            if ty == f"IsCompact {t}":
                ht = h.name
        if hs and ht:
            return [ProofSuggestion(
                name=self.name,
                title="Use compactness of a finite union",
                lean_code=f"by\n  exact {hs}.union {ht}",
                explanation=(
                    f"The goal is compactness of `{s} ∪ {t}`.",
                    f"The local context supplies compactness of both pieces.",
                    "The abducted bridge is closure of compact sets under finite union.",
                ),
                prerequisites=(f"{hs} : IsCompact {s}", f"{ht} : IsCompact {t}"),
                cost=0.75,
                confidence=0.89,
                tags=("topology", "metric", "compactness", "union"),
                generated_by=self.name,
            )]
        return []


class ContinuousOnUniformContinuousOnCompactStrategy:
    name = "metric.uniform_continuity_on_compact"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        goal = _strip(state.goal)
        m = re.match(r"UniformContinuousOn\s+(.+)\s+(.+)$", goal)
        if not m:
            return []
        f, s = m.group(1).strip(), m.group(2).strip()
        hf = hs = None
        for h in state.hypotheses:
            ty = _strip(h.type)
            if ty == f"ContinuousOn {f} {s}":
                hf = h.name
            if ty == f"IsCompact {s}":
                hs = h.name
        if hf and hs:
            return [ProofSuggestion(
                name=self.name,
                title="Use Heine–Cantor on a compact domain",
                lean_code=f"by\n  exact {hs}.uniformContinuousOn_of_continuous {hf}",
                explanation=(
                    f"The goal asks for uniform continuity of `{f}` on `{s}`.",
                    f"`{hf}` gives continuity on `{s}`, and `{hs}` gives compactness.",
                    "The abducted bridge is the Heine--Cantor theorem.",
                ),
                prerequisites=(f"{hf} : ContinuousOn {f} {s}", f"{hs} : IsCompact {s}"),
                cost=1.1,
                confidence=0.80,
                tags=("analysis", "metric", "compactness", "uniform-continuity"),
                generated_by=self.name,
            )]
        return []
