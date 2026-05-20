from __future__ import annotations

import re
from alc.lean.index import TheoremIndex, Declaration
from alc.lean.state import LeanState
from alc.strategies.base import ProofSuggestion


class MathlibIndexBridgeStrategy:
    """Suggest candidate bridge lemmas from a source-level Mathlib index.

    This is intentionally advisory. It does not synthesize all arguments; it
    proposes names worth trying or feeding into a later typed matcher.
    """

    name = "mathlib.index_bridge_search"

    def __init__(self, index: TheoremIndex, *, max_results: int = 5):
        self.index = index
        self.max_results = max_results

    def suggest(self, state: LeanState) -> list[ProofSuggestion]:
        query = _state_query(state)
        hits = self.index.search(query, limit=self.max_results, require_kind=("theorem", "lemma"))
        out: list[ProofSuggestion] = []
        for raw_score, decl in hits:
            confidence = min(0.85, 0.35 + raw_score / 25)
            out.append(ProofSuggestion(
                name=self.name,
                title=f"Consider Mathlib bridge lemma `{decl.full_name}`",
                lean_code=_candidate_code(decl),
                explanation=(
                    "The theorem index found a declaration whose name/signature overlaps the local proof state.",
                    f"Candidate: `{decl.full_name}` from `{decl.file}:{decl.line}`.",
                    f"Indexed statement fragment: `{decl.signature}`.",
                ),
                prerequisites=(f"source index hit score {raw_score:.2f}",),
                cost=2.5,
                confidence=confidence,
                tags=("mathlib", "index", "bridge-search"),
                generated_by=self.name,
            ))
        return out


def _state_query(state: LeanState) -> str:
    # Keep mathematical identifiers/symbolic names, drop local variable names as much as possible.
    src = " ".join([h.type for h in state.hypotheses] + [state.goal])
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_'.]*|[∀∃≤≥≠∈⊆∩∪→↔]|CauchySeq|Tendsto|IsCompact|ContinuousOn", src)
    boring = {"Type", "Prop", "Sort", "Set", "Nat", "Int", "Real", "x", "y", "z", "a", "b", "c", "s", "t", "f", "g", "h"}
    return " ".join(t for t in tokens if t not in boring)


def _candidate_code(decl: Declaration) -> str:
    return (
        "by\n"
        f"  -- Candidate bridge lemma from Mathlib index:\n"
        f"  --   {decl.full_name}\n"
        f"  --   {decl.signature}\n"
        "  -- Next production step: typed matching should synthesize the arguments.\n"
        "  exact?"
    )
