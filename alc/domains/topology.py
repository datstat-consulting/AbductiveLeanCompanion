from __future__ import annotations

import re
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class ContinuousImageCompactStrategy:
    name = "topology.continuous_image_compact"

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        # Conservative Mathlib-style pattern:
        # hs : IsCompact s, hf : ContinuousOn f s ⊢ IsCompact (f '' s)
        m = re.match(r"IsCompact\s+\((.+)\s+''\s+(.+)\)$", state.goal.strip())
        if not m:
            return []
        f, s = m.group(1).strip(), m.group(2).strip()
        compact = None
        cont = None
        for h in state.hypotheses:
            if h.type.strip() == f"IsCompact {s}":
                compact = h.name
            if h.type.strip() == f"ContinuousOn {f} {s}":
                cont = h.name
        if not compact or not cont:
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Use compactness under a continuous image",
            lean_code=f"by\n  exact {compact}.image {cont}",
            explanation=(
                f"The goal is compactness of the image `{f} '' {s}`.",
                f"Hypothesis `{compact}` gives compactness of `{s}`.",
                f"Hypothesis `{cont}` gives continuity of `{f}` on `{s}`.",
                "The abducted bridge is: continuous image of a compact set is compact.",
            ),
            prerequisites=(f"{compact} : IsCompact {s}", f"{cont} : ContinuousOn {f} {s}"),
            cost=0.8,
            confidence=0.9,
            tags=("topology", "compactness", "continuity"),
            generated_by=self.name,
        )]
