from __future__ import annotations

import json
from pathlib import Path
from alc.companion import AbductiveLeanCompanion
from alc.evaluation.baselines import baseline_applicability


def comparison_markdown(cases_path: str | Path) -> str:
    cases = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    companion = AbductiveLeanCompanion.default()
    lines = [
        "# Baseline Applicability Comparison",
        "",
        "This table is a lightweight planning artifact. It does **not** execute Lean tactics; it records plausible baselines to run in a complete Lean/mathlib environment.",
        "",
        "| Case | ALC top strategy | Expected bridge found? | Plausible baselines |",
        "|---|---|---:|---|",
    ]
    for case in cases:
        suggestions = companion.suggest(case["state"], limit=10)
        expected = case["expected_contains"]
        found = any(expected in s.lean_code for s in suggestions)
        top = suggestions[0].name if suggestions else "-"
        baselines = [b.name for b in baseline_applicability(case["state"]) if b.likely_applicable]
        lines.append(f"| `{case['name']}` | `{top}` | {'yes' if found else 'no'} | {', '.join(baselines) or '-'} |")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("cases", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    md = comparison_markdown(args.cases)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
    print(md)
