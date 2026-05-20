from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from alc.companion import AbductiveLeanCompanion


@dataclass(frozen=True)
class BenchmarkRow:
    name: str
    domain: str
    ok: bool
    rank: int | None
    expected: str
    top_strategy: str | None
    top_code: str | None


def run_benchmark(path: str | Path) -> list[BenchmarkRow]:
    cases = json.loads(Path(path).read_text(encoding="utf-8"))
    companion = AbductiveLeanCompanion.default()
    rows: list[BenchmarkRow] = []
    for case in cases:
        suggestions = companion.suggest(case["state"], limit=10)
        expected = case["expected_contains"]
        rank = None
        for i, s in enumerate(suggestions, 1):
            if expected in s.lean_code:
                rank = i
                break
        rows.append(BenchmarkRow(
            name=case["name"],
            domain=case.get("domain", ""),
            ok=rank is not None,
            rank=rank,
            expected=expected,
            top_strategy=suggestions[0].name if suggestions else None,
            top_code=suggestions[0].lean_code if suggestions else None,
        ))
    return rows


def benchmark_markdown(rows: list[BenchmarkRow]) -> str:
    total = len(rows)
    ok = sum(r.ok for r in rows)
    lines = [
        "# Abductive Lean Companion benchmark",
        "",
        f"Solved expected next-step pattern: **{ok}/{total}**",
        "",
        "| Case | Domain | Expected found? | Rank | Top strategy |",
        "|---|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(f"| `{r.name}` | `{r.domain}` | {'yes' if r.ok else 'no'} | {r.rank or '-'} | `{r.top_strategy or '-'}` |")
    lines.extend(["", "## Failed cases", ""])
    failed = [r for r in rows if not r.ok]
    if not failed:
        lines.append("None.")
    else:
        for r in failed:
            lines.append(f"- `{r.name}` expected `{r.expected}` but top code was:")
            lines.append("```lean")
            lines.append(r.top_code or "<no suggestion>")
            lines.append("```")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("cases", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    rows = run_benchmark(args.cases)
    md = benchmark_markdown(rows)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
    print(md)
