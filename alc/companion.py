from __future__ import annotations

from dataclasses import dataclass

from alc.lean.state import LeanState, parse_tactic_state
from alc.lean.ingest import LeanStateIngestor, LeanIngestionResult
from alc.strategies.base import ProofSuggestion, StrategyRegistry
from alc.lean.index import TheoremIndex
from alc.strategies.mathlib_index import MathlibIndexBridgeStrategy
from alc.domains.core import ExactHypothesisStrategy, RflStrategy, FalseElimStrategy, ContradictionFromNotStrategy
from alc.domains.logic import AndFromHypothesisStrategy, AndFromSeparateHypothesesStrategy, ConstructorStrategy, IffMpMprStrategy, OrIntroStrategy, ExistsIntroStrategy
from alc.domains.functions import ApplyImplicationStrategy, ApplyForallStrategy, ImplicationTransStrategy, ApplyBinaryImplicationStrategy
from alc.domains.equality import EqSymmStrategy, EqTransStrategy, RewriteByEqualityStrategy
from alc.domains.order import LeTransStrategy, LtTransStrategy, MixedLtLeTransStrategy
from alc.domains.sets import SubsetTransStrategy, MemInterStrategy, MemInterElimStrategy, MemUnionStrategy
from alc.domains.topology import ContinuousImageCompactStrategy
from alc.domains.analysis import TendstoCauchySeqStrategy, EpsilonTriangleBridgeStrategy, ContinuousAtTendstoStrategy, ContinuousAtCompositionStrategy, TendstoAddStrategy, LimitUniqueStrategy, MonotoneBoundedConvergesPlanStrategy
from alc.domains.metric import ClosedFromCompactStrategy, CompactUnionStrategy, ContinuousOnUniformContinuousOnCompactStrategy
from alc.domains.calculus import DerivConstStrategy, HasDerivAtUniqueStrategy, DifferentiableAtContinuousAtStrategy
from alc.domains.measure import MeasurableConstStrategy, MeasurableAddStrategy, AEStronglyMeasurableFromMeasurableStrategy, IntegralAddSkeletonStrategy
from alc.domains.algebra import SimpAlgebraStrategy


@dataclass
class AbductiveLeanCompanion:
    registry: StrategyRegistry

    @classmethod
    def default(cls) -> "AbductiveLeanCompanion":
        r = StrategyRegistry()
        # Semantic and exact local-context strategies.
        r.register(ExactHypothesisStrategy())
        r.register(RflStrategy())
        r.register(FalseElimStrategy())
        r.register(ContradictionFromNotStrategy())
        r.register(TendstoCauchySeqStrategy())
        r.register(EpsilonTriangleBridgeStrategy())
        r.register(ContinuousAtTendstoStrategy())
        r.register(ContinuousAtCompositionStrategy())
        r.register(TendstoAddStrategy())
        r.register(LimitUniqueStrategy())
        r.register(MonotoneBoundedConvergesPlanStrategy())
        r.register(ContinuousImageCompactStrategy())
        r.register(ClosedFromCompactStrategy())
        r.register(CompactUnionStrategy())
        r.register(ContinuousOnUniformContinuousOnCompactStrategy())
        r.register(DerivConstStrategy())
        r.register(HasDerivAtUniqueStrategy())
        r.register(DifferentiableAtContinuousAtStrategy())
        r.register(MeasurableConstStrategy())
        r.register(MeasurableAddStrategy())
        r.register(AEStronglyMeasurableFromMeasurableStrategy())
        r.register(IntegralAddSkeletonStrategy())
        r.register(EqSymmStrategy())
        r.register(EqTransStrategy())
        r.register(LeTransStrategy())
        r.register(LtTransStrategy())
        r.register(MixedLtLeTransStrategy())
        r.register(SubsetTransStrategy())
        r.register(MemInterStrategy())
        r.register(MemInterElimStrategy())
        r.register(MemUnionStrategy())
        r.register(ApplyImplicationStrategy())
        r.register(ApplyBinaryImplicationStrategy())
        r.register(ImplicationTransStrategy())
        r.register(ApplyForallStrategy())
        r.register(IffMpMprStrategy())
        r.register(OrIntroStrategy())
        r.register(ExistsIntroStrategy())
        r.register(AndFromHypothesisStrategy())
        r.register(AndFromSeparateHypothesesStrategy())
        # Skeleton or broad tactic strategies last; scoring can still lift them.
        r.register(ConstructorStrategy())
        r.register(RewriteByEqualityStrategy())
        r.register(SimpAlgebraStrategy())
        return cls(r)


    @classmethod
    def with_mathlib_index(cls, index: TheoremIndex) -> "AbductiveLeanCompanion":
        obj = cls.default()
        obj.registry.register(MathlibIndexBridgeStrategy(index))
        return obj

    def suggest(self, state: LeanState | str, *, limit: int = 5) -> list[ProofSuggestion]:
        if isinstance(state, str):
            state = parse_tactic_state(state)
        return self.registry.suggest(state, limit=limit)

    def report(self, state: LeanState | str, *, limit: int = 5) -> str:
        if isinstance(state, str):
            state = parse_tactic_state(state)
        suggestions = self.suggest(state, limit=limit)
        lines = ["# Abductive Lean Companion report", "", "## Parsed proof state", "", "```lean", state.pretty(), "```", ""]
        if not suggestions:
            lines.append("No suggestions found.")
            return "\n".join(lines)
        lines.extend(["## Ranked suggestions", ""])
        for i, s in enumerate(suggestions, 1):
            lines.append(f"### {i}. {s.title}")
            lines.append("")
            lines.append(f"- Strategy: `{s.name}`")
            lines.append(f"- Confidence: `{s.confidence:.2f}`")
            lines.append(f"- Cost: `{s.cost:.2f}`")
            lines.append("")
            lines.append("Why this was abducted:")
            for e in s.explanation:
                lines.append(f"- {e}")
            if s.prerequisites:
                lines.append("")
                lines.append("Prerequisites:")
                for p in s.prerequisites:
                    lines.append(f"- `{p}`")
            lines.append("")
            lines.append("Lean candidate:")
            lines.append("```lean")
            lines.append(s.lean_code)
            lines.append("```")
            lines.append("")
        return "\n".join(lines)

    def ingest_file(self, path, *, limit: int = 5, inject_marker: bool = True, inject_after_first_by: bool = False) -> str:
        """Run Lean on a .lean file, ingest emitted tactic states, and report suggestions.

        The file should either contain `trace_state`, contain `-- ALC_TRACE` where
        the trace should be injected, or pass inject_after_first_by=True.
        """
        result = LeanStateIngestor().capture_file(path, inject_marker=inject_marker, inject_after_first_by=inject_after_first_by)
        lines = ["# Abductive Lean Companion ingestion report", "", f"Command: `{' '.join(result.command)}`", ""]
        if not result.states:
            lines.append("No Lean proof states were captured. Add `trace_state` inside a tactic block or `-- ALC_TRACE` at the desired point.")
            if result.stderr:
                lines.extend(["", "Lean stderr:", "```", result.stderr.strip(), "```"])
            if result.stdout:
                lines.extend(["", "Lean JSON stdout:", "```", result.stdout.strip(), "```"])
            return "\n".join(lines)
        for i, ingested in enumerate(result.states, 1):
            msg = ingested.message
            loc = f"{msg.file_name}:{msg.line}:{msg.column}" if msg.file_name else "unknown location"
            lines.extend([f"## Captured state {i}", "", f"Lean trace location: `{loc}`", "", "```lean", ingested.raw, "```", ""])
            suggestions = self.suggest(ingested.state, limit=limit)
            if not suggestions:
                lines.append("No suggestions found for this state.")
                continue
            lines.append("### Ranked suggestions")
            lines.append("")
            for j, s in enumerate(suggestions, 1):
                lines.append(f"{j}. **{s.title}** — `{s.name}`; confidence `{s.confidence:.2f}`, cost `{s.cost:.2f}`")
                lines.append("   ```lean")
                for code_line in s.lean_code.splitlines():
                    lines.append(f"   {code_line}")
                lines.append("   ```")
            lines.append("")
        return "\n".join(lines)

