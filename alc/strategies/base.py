from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from alc.lean.state import LeanState


@dataclass(frozen=True)
class ProofSuggestion:
    name: str
    title: str
    lean_code: str
    explanation: tuple[str, ...]
    prerequisites: tuple[str, ...] = ()
    cost: float = 1.0
    confidence: float = 0.5
    tags: tuple[str, ...] = ()
    generated_by: str = ""

    def score(self) -> float:
        # Higher confidence is better, lower cost is better.
        return self.cost - self.confidence

    def markdown(self) -> str:
        prereq = "\n".join(f"- {p}" for p in self.prerequisites) or "- none"
        expl = "\n".join(f"- {e}" for e in self.explanation)
        return (
            f"### {self.title}\n\n"
            f"**Strategy:** `{self.name}`  \n"
            f"**Confidence:** {self.confidence:.2f}  \n"
            f"**Cost:** {self.cost:.2f}\n\n"
            f"**Why:**\n{expl}\n\n"
            f"**Prerequisites:**\n{prereq}\n\n"
            f"```lean\n{self.lean_code}\n```\n"
        )


class Strategy(Protocol):
    name: str
    def suggest(self, state: LeanState) -> list[ProofSuggestion]: ...


@dataclass
class StrategyRegistry:
    strategies: list[Strategy] = field(default_factory=list)

    def register(self, strategy: Strategy) -> None:
        self.strategies.append(strategy)

    def suggest(self, state: LeanState, *, limit: int = 10) -> list[ProofSuggestion]:
        suggestions: list[ProofSuggestion] = []
        for strategy in self.strategies:
            suggestions.extend(strategy.suggest(state))
        # Deduplicate by emitted Lean code + strategy.
        seen: set[tuple[str, str]] = set()
        unique: list[ProofSuggestion] = []
        for s in suggestions:
            key = (s.name, s.lean_code.strip())
            if key not in seen:
                seen.add(key)
                unique.append(s)
        unique.sort(key=lambda s: (s.score(), s.cost, -s.confidence, s.name))
        return unique[:limit]
