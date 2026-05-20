from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Hypothesis:
    name: str
    type: str

    def __str__(self) -> str:
        return f"{self.name} : {self.type}"


@dataclass(frozen=True)
class LeanState:
    """Small, robust-enough representation of a Lean tactic state.

    This is intentionally textual. A production version should obtain this from
    Lean's InfoTree/RPC APIs. The companion layer is not trusted; Lean remains
    the verifier.
    """

    hypotheses: tuple[Hypothesis, ...]
    goal: str
    context: tuple[str, ...] = ()

    def hypothesis_named(self, name: str) -> Hypothesis | None:
        return next((h for h in self.hypotheses if h.name == name), None)

    def find_hypotheses_containing(self, *needles: str) -> list[Hypothesis]:
        out: list[Hypothesis] = []
        for h in self.hypotheses:
            if all(n in h.type for n in needles):
                out.append(h)
        return out

    def pretty(self) -> str:
        hs = "\n".join(str(h) for h in self.hypotheses)
        return f"{hs}\n⊢ {self.goal}" if hs else f"⊢ {self.goal}"


_HYP_RE = re.compile(r"^\s*((?:[A-Za-z_][\w']*\s+)*[A-Za-z_][\w']*)\s*:\s*(.+?)\s*$")
_GOAL_RE = re.compile(r"^\s*(?:⊢|\|-|\|-\s*)\s*(.+?)\s*$")


def parse_tactic_state(src: str) -> LeanState:
    """Parse a simple Lean tactic-state text block.

    Supported examples:
        a : ℕ → ℝ
        L : ℝ
        h : Tendsto a atTop (𝓝 L)
        ⊢ CauchySeq a

    It ignores `case ...` headers and preserves unfamiliar lines as context.
    """

    hypotheses: list[Hypothesis] = []
    context: list[str] = []
    goal: str | None = None
    for raw in src.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("case "):
            context.append(line)
            continue
        gm = _GOAL_RE.match(line)
        if gm:
            goal = gm.group(1).strip()
            continue
        hm = _HYP_RE.match(line)
        if hm:
            # Lean often pretty-prints grouped locals as `x y z : α`.
            # Expand them so downstream strategies can refer to each name.
            for name in hm.group(1).split():
                hypotheses.append(Hypothesis(name.strip(), hm.group(2).strip()))
            continue
        context.append(line)
    if goal is None:
        raise ValueError("No Lean goal line found. Expected a line beginning with `⊢` or `|-`.")
    return LeanState(tuple(hypotheses), goal, tuple(context))
