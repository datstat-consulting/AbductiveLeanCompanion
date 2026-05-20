from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path

CASES = [
    {
        "name": "and_comm",
        "state": "P : Prop\nQ : Prop\nh : P ∧ Q\n⊢ Q ∧ P",
        "alc_body": "import ALC.Bridge\nopen ALC\nexample {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  alc?\n  sorry\n",
        "manual": "example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  rcases h with ⟨hp,hq⟩\n  exact ⟨hq,hp⟩\n",
        "aesop": "import Aesop\nexample {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  aesop\n",
    },
    {
        "name": "eq_symm",
        "state": "α : Type\nx y : α\nh : y = x\n⊢ x = y",
        "alc_body": "import ALC.Bridge\nopen ALC\nexample {α : Type} {x y : α} (h : y = x) : x = y := by\n  alc?\n  sorry\n",
        "manual": "example {α : Type} {x y : α} (h : y = x) : x = y := by\n  exact h.symm\n",
        "aesop": "import Aesop\nexample {α : Type} {x y : α} (h : y = x) : x = y := by\n  aesop\n",
    },
    {
        "name": "eq_trans",
        "state": "α : Type\nx y z : α\nhxy : x = y\nhyz : y = z\n⊢ x = z",
        "alc_body": "import ALC.Bridge\nopen ALC\nexample {α : Type} {x y z : α} (hxy : x = y) (hyz : y = z) : x = z := by\n  alc?\n  sorry\n",
        "manual": "example {α : Type} {x y z : α} (hxy : x = y) (hyz : y = z) : x = z := by\n  exact Eq.trans hxy hyz\n",
        "aesop": "import Aesop\nexample {α : Type} {x y z : α} (hxy : x = y) (hyz : y = z) : x = z := by\n  aesop\n",
    },
    {
        "name": "implication",
        "state": "P : Prop\nQ : Prop\nhp : P\nh : P → Q\n⊢ Q",
        "alc_body": "import ALC.Bridge\nopen ALC\nexample {P Q : Prop} (hp : P) (h : P → Q) : Q := by\n  alc?\n  sorry\n",
        "manual": "example {P Q : Prop} (hp : P) (h : P → Q) : Q := by\n  exact h hp\n",
        "aesop": "import Aesop\nexample {P Q : Prop} (hp : P) (h : P → Q) : Q := by\n  aesop\n",
    },
    {
        "name": "nat_le_trans",
        "state": "a b c : Nat\nhab : a ≤ b\nhbc : b ≤ c\n⊢ a ≤ c",
        "alc_body": "import ALC.Bridge\nopen ALC\nexample (a b c : Nat) (hab : a ≤ b) (hbc : b ≤ c) : a ≤ c := by\n  alc?\n  sorry\n",
        "manual": "example (a b c : Nat) (hab : a ≤ b) (hbc : b ≤ c) : a ≤ c := by\n  exact Nat.le_trans hab hbc\n",
        "aesop": "import Aesop\nexample (a b c : Nat) (hab : a ≤ b) (hbc : b ≤ c) : a ≤ c := by\n  aesop\n",
    },
]

@dataclass
class TimingRow:
    case: str
    system: str
    ok: bool
    runs: int
    mean_ms: float | None
    median_ms: float | None
    min_ms: float | None
    max_ms: float | None
    note: str = ""


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str], timeout_s: int = 30) -> tuple[bool, float, str]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout_s)
        dt = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, dt, (p.stdout + p.stderr)[-2000:]
    except subprocess.TimeoutExpired as e:
        dt = (time.perf_counter() - t0) * 1000.0
        return False, dt, f"timeout after {timeout_s}s"


def summarize(case: str, system: str, samples: list[tuple[bool, float, str]]) -> TimingRow:
    oks = [ok for ok, _, _ in samples]
    times = [dt for ok, dt, _ in samples if ok]
    note = "" if all(oks) else "; ".join(msg for ok, _, msg in samples if not ok)[:300]
    if not times:
        return TimingRow(case, system, False, len(samples), None, None, None, None, note)
    return TimingRow(case, system, all(oks), len(samples), statistics.mean(times), statistics.median(times), min(times), max(times), note)


def markdown(rows: list[TimingRow], env_note: str) -> str:
    lines = ["# ALC v7 timing comparison", "", env_note, "", "All timings are wall-clock subprocess timings on this container. Lower is better, but these are small examples, so interpret differences cautiously.", "", "| Case | System | OK | Runs | Mean ms | Median ms | Min ms | Max ms | Note |", "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    def f(x): return "-" if x is None else f"{x:.1f}"
    for r in rows:
        lines.append(f"| `{r.case}` | `{r.system}` | {'yes' if r.ok else 'no'} | {r.runs} | {f(r.mean_ms)} | {f(r.median_ms)} | {f(r.min_ms)} | {f(r.max_ms)} | {r.note.replace('|','/')} |")
    lines += ["", "## Interpretation", "", "- `Lean/manual` is a certified hand-written proof baseline and measures Lean elaboration cost.", "- `Aesop` is Lean's proof-search baseline on the same goal shape where it is available from the uploaded cache.", "- `ALC/suggest` measures only the symbolic abductive ranking layer on a parsed state.", "- `ALC/solve+verify` measures the full loop: Lean state emission, ALC suggestion, patching, and Lean verification.", "- `Isabelle` is represented by generated theory files and a runner, but it was not executed here unless `isabelle` is installed on PATH."]
    return "\n".join(lines)


def write_isabelle_specs(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ALC_Comparison.thy").write_text('''theory ALC_Comparison
  imports Main
begin

theorem and_comm: "P \<and> Q \<Longrightarrow> Q \<and> P"
  by auto

theorem eq_symm: "y = x \<Longrightarrow> x = y"
  by auto

theorem implication: "P \<Longrightarrow> (P \<longrightarrow> Q) \<Longrightarrow> Q"
  by auto

end
''', encoding="utf-8")
    (out_dir / "run_isabelle.sh").write_text('''#!/usr/bin/env bash
set -euo pipefail
if ! command -v isabelle >/dev/null 2>&1; then
  echo "Isabelle unavailable on PATH; comparison skipped."
  exit 125
fi
/usr/bin/time -f 'elapsed %E maxrss %M' isabelle process -T ALC_Comparison < ALC_Comparison.thy
''', encoding="utf-8")
    os.chmod(out_dir / "run_isabelle.sh", 0o755)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=Path("generated/timing_v7"))
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--max-cases", type=int, default=None)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    root = Path.cwd()
    # Ensure bridge is compiled before timing solve loop.
    subprocess.run([sys.executable, "-m", "alc", "build-bridge", "--force"], cwd=root, env=env, check=True, capture_output=True, text=True)
    env["LEAN_PATH"] = f"{root/'generated/olean'}:{root/'lean'}:" + env.get("LEAN_PATH", "")

    rows: list[TimingRow] = []
    for case in CASES[:args.max_cases] if args.max_cases else CASES:
        cdir = args.out_dir / case["name"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "manual.lean").write_text(case["manual"], encoding="utf-8")
        (cdir / "aesop.lean").write_text(case["aesop"], encoding="utf-8")
        (cdir / "alc.lean").write_text(case["alc_body"], encoding="utf-8")
        (cdir / "state.txt").write_text(case["state"], encoding="utf-8")

        samples = [run_cmd(["lean", str(cdir / "manual.lean")], root, env, args.timeout) for _ in range(args.runs)]
        rows.append(summarize(case["name"], "Lean/manual", samples))
        samples = [run_cmd(["lean", str(cdir / "aesop.lean")], root, env, args.timeout) for _ in range(args.runs)]
        rows.append(summarize(case["name"], "Aesop", samples))
        samples = [run_cmd([sys.executable, "-m", "alc", "suggest", str(cdir / "state.txt"), "--limit", "5"], root, env, args.timeout) for _ in range(args.runs)]
        rows.append(summarize(case["name"], "ALC/suggest", samples))
        # Full solve writes to a throwaway candidate each run.
        solve_samples = []
        for i in range(args.runs):
            out = cdir / f"alc_solved_{i}.lean"
            solve_samples.append(run_cmd([sys.executable, "-m", "alc", "solve", str(cdir / "alc.lean"), "--out", str(out), "--max-candidates", "5"], root, env, args.timeout))
        rows.append(summarize(case["name"], "ALC/solve+verify", solve_samples))

    isabelle_dir = args.out_dir / "isabelle"
    write_isabelle_specs(isabelle_dir)
    if shutil.which("isabelle"):
        samples = [run_cmd([str(isabelle_dir / "run_isabelle.sh")], isabelle_dir, env, args.timeout) for _ in range(args.runs)]
        rows.append(summarize("isabelle_core", "Isabelle/auto", samples))
    else:
        rows.append(TimingRow("isabelle_core", "Isabelle/auto", False, 0, None, None, None, None, "isabelle executable not installed in container"))

    (args.out_dir / "timing_results_v7.json").write_text(json.dumps([asdict(r) for r in rows], indent=2), encoding="utf-8")
    env_note = "Lean/Aesop were executed locally via the uploaded Lean 4.29.1 and Aesop cache."
    (args.out_dir / "timing_report_v7.md").write_text(markdown(rows, env_note), encoding="utf-8")
    print(args.out_dir / "timing_report_v7.md")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
