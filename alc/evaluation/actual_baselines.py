from __future__ import annotations

import json
import os
import statistics
import sys
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from alc.companion import AbductiveLeanCompanion
from alc.integration import LeanProofIntegrator
from alc.lean.toolchain import find_cache_root, find_lean_exe


@dataclass(frozen=True)
class TimedRun:
    system: str
    case: str
    ok: bool
    seconds_mean: float
    seconds_median: float
    seconds_min: float
    seconds_max: float
    repeats: int
    returncodes: tuple[int, ...]
    note: str = ""


LEAN_CASES = [
    {
        "name": "exact_prop",
        "manual": "example {P : Prop} (h : P) : P := by\n  exact h\n",
        "aesop": "example {P : Prop} (h : P) : P := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample {P : Prop} (h : P) : P := by\n  alc?\n  sorry\n",
        "state": "P : Prop\nh : P\n⊢ P",
    },
    {
        "name": "implication",
        "manual": "example {P Q : Prop} (hp : P) (h : P -> Q) : Q := by\n  exact h hp\n",
        "aesop": "example {P Q : Prop} (hp : P) (h : P -> Q) : Q := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample {P Q : Prop} (hp : P) (h : P -> Q) : Q := by\n  alc?\n  sorry\n",
        "state": "P Q : Prop\nhp : P\nh : P → Q\n⊢ Q",
    },
    {
        "name": "and_comm",
        "manual": "example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  exact ⟨h.right, h.left⟩\n",
        "aesop": "example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by\n  alc?\n  sorry\n",
        "state": "P Q : Prop\nh : P ∧ Q\n⊢ Q ∧ P",
    },
    {
        "name": "eq_symm",
        "manual": "example {α : Type} {x y : α} (h : y = x) : x = y := by\n  exact h.symm\n",
        "aesop": "example {α : Type} {x y : α} (h : y = x) : x = y := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample {α : Type} {x y : α} (h : y = x) : x = y := by\n  alc?\n  sorry\n",
        "state": "α : Type\nx y : α\nh : y = x\n⊢ x = y",
    },
    {
        "name": "forall_chain",
        "manual": "example {α : Type} {A B C : α -> Prop} (hAB : ∀ x, A x -> B x) (hBC : ∀ x, B x -> C x) : ∀ x, A x -> C x := by\n  intro x hx\n  exact hBC x (hAB x hx)\n",
        "aesop": "example {α : Type} {A B C : α -> Prop} (hAB : ∀ x, A x -> B x) (hBC : ∀ x, B x -> C x) : ∀ x, A x -> C x := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample {α : Type} {A B C : α -> Prop} (hAB : ∀ x, A x -> B x) (hBC : ∀ x, B x -> C x) : ∀ x, A x -> C x := by\n  alc?\n  sorry\n",
        "state": "α : Type\nA B C : α → Prop\nhAB : ∀ x, A x → B x\nhBC : ∀ x, B x → C x\n⊢ ∀ x, A x → C x",
    },
    {
        "name": "nat_le_trans",
        "manual": "example (x y z : Nat) (hxy : x ≤ y) (hyz : y ≤ z) : x ≤ z := by\n  exact Nat.le_trans hxy hyz\n",
        "aesop": "example (x y z : Nat) (hxy : x ≤ y) (hyz : y ≤ z) : x ≤ z := by\n  aesop\n",
        "alc": "import ALC.Bridge\nopen ALC\nexample (x y z : Nat) (hxy : x ≤ y) (hyz : y ≤ z) : x ≤ z := by\n  alc?\n  sorry\n",
        "state": "x y z : Nat\nhxy : x ≤ y\nhyz : y ≤ z\n⊢ x ≤ z",
    },
]


def lean_env() -> dict[str, str]:
    env = os.environ.copy()
    cache = find_cache_root()
    lean_home = Path(find_lean_exe()).parent.parent
    paths: list[Path] = []
    if cache:
        paths += [
            cache / ".lake/packages/aesop/.lake/build/lib/lean",
            cache / ".lake/packages/aesop",
            cache / ".lake/packages/batteries/.lake/build/lib/lean",
            cache / ".lake/packages/batteries",
            cache / ".lake/packages/Qq/.lake/build/lib/lean",
        ]
    paths.append(lean_home / "lib/lean")
    existing = [str(p) for p in paths if p.exists()]
    if existing:
        env["LEAN_PATH"] = os.pathsep.join(existing + ([env["LEAN_PATH"]] if env.get("LEAN_PATH") else []))
    env["PATH"] = str(lean_home / "bin") + os.pathsep + env.get("PATH", "")
    env["LD_LIBRARY_PATH"] = str(lean_home / "lib/lean") + os.pathsep + str(lean_home / "lib") + os.pathsep + env.get("LD_LIBRARY_PATH", "")
    return env


def run_command(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None, timeout: int = 60) -> tuple[int, float, str, str]:
    """Run a command with a hard wall timeout.

    Some prover processes in CI can outlive ordinary communicate timeouts.  This
    implementation polls and kills the whole process group when possible.
    """
    import signal

    t0 = time.perf_counter()
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except Exception as e:  # noqa: BLE001
        return 127, time.perf_counter() - t0, "", repr(e)

    deadline = t0 + timeout
    while True:
        rc = proc.poll()
        if rc is not None:
            out, err = proc.communicate(timeout=5)
            return rc, time.perf_counter() - t0, out, err
        if time.perf_counter() > deadline:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            try:
                out, err = proc.communicate(timeout=5)
            except Exception:
                out, err = "", ""
            return 124, time.perf_counter() - t0, out or "", (err or "") + "\nTIMEOUT"
        time.sleep(0.05)


def time_lean_source(source: str, *, imports: str = "", repeats: int = 5, timeout: int = 60) -> tuple[bool, list[float], list[int], str]:
    lean = find_lean_exe()
    env = lean_env()
    times: list[float] = []
    codes: list[int] = []
    last_err = ""
    with tempfile.TemporaryDirectory(prefix="alc_lean_time_") as d:
        path = Path(d) / "Case.lean"
        path.write_text(imports + source, encoding="utf-8")
        # No warmup by default: repeated Aesop invocations on the same temporary
        # path can interact poorly with process-level timing in constrained CI.
        for _ in range(repeats):
            rc, sec, out, err = run_command([lean, str(path)], env=env, timeout=timeout)
            codes.append(rc)
            times.append(sec)
            last_err = (err or out).strip()[:500]
    return all(c == 0 for c in codes), times, codes, last_err


def timed_result(system: str, case: str, times: list[float], codes: list[int], note: str = "") -> TimedRun:
    return TimedRun(
        system=system,
        case=case,
        ok=all(c == 0 for c in codes),
        seconds_mean=statistics.mean(times) if times else 0.0,
        seconds_median=statistics.median(times) if times else 0.0,
        seconds_min=min(times) if times else 0.0,
        seconds_max=max(times) if times else 0.0,
        repeats=len(times),
        returncodes=tuple(codes),
        note=note,
    )


def time_alc_inprocess(state: str, *, repeats: int = 50) -> TimedRun:
    comp = AbductiveLeanCompanion.default()
    times: list[float] = []
    codes: list[int] = []
    note = ""
    for _ in range(repeats):
        t0 = time.perf_counter()
        suggestions = comp.suggest(state, limit=10)
        times.append(time.perf_counter() - t0)
        if not suggestions:
            note = "no suggestions"
        codes.append(0 if suggestions else 1)
    return timed_result("ALC in-process suggestion", state.splitlines()[-1], times, codes, note)


def time_alc_full(case: dict, *, repeats: int = 3, timeout: int = 120) -> TimedRun:
    """Time the full ALC loop in a fresh Python process per repeat.

    Running Lean many times inside one long-lived Python process can be brittle in
    constrained artifact environments.  A fresh subprocess per case mirrors the
    command-line use pattern and gives a hard timeout boundary.
    """
    times: list[float] = []
    codes: list[int] = []
    note = ""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path.cwd()) + os.pathsep + env.get("PYTHONPATH", "")
    for _ in range(repeats):
        rc, sec, out, err = run_command(
            [sys.executable, "-m", "alc.evaluation.solve_alc_case_once", case["name"]],
            cwd=Path.cwd(),
            env=env,
            timeout=timeout,
        )
        codes.append(rc)
        parsed_sec = sec
        try:
            payload = json.loads(out.strip().splitlines()[-1])
            parsed_sec = float(payload.get("seconds", sec))
            if not payload.get("ok"):
                note = str(payload.get("report", ""))[:500]
        except Exception:
            note = (err or out).strip()[:500]
        times.append(parsed_sec)
    return timed_result("ALC full solve+verify", case["name"], times, codes, note)


def run_isabelle_baseline(out_dir: Path, *, repeats: int = 3) -> TimedRun:
    isa = Path(os.environ.get("ISABELLE_EXE", "/mnt/data/isabelle2011/Isabelle2011-1/bin/isabelle"))
    if not isa.exists():
        return TimedRun("Isabelle2011-1/HOL auto", "core_logic_batch", False, 0, 0, 0, 0, 0, (), "Isabelle executable not found")
    theory = r'''theory ALCBaselines
imports Main
begin

lemma exact_prop: assumes h: "P" shows "P"
  using h by auto

lemma implication: assumes hp: "P" and h: "P \<Longrightarrow> Q" shows "Q"
  using hp h by auto

lemma and_comm: assumes h: "P \<and> Q" shows "Q \<and> P"
  using h by auto

lemma eq_symm: assumes h: "y = x" shows "x = y"
  using h by auto

lemma forall_chain: assumes hAB: "\<And>x. A x \<Longrightarrow> B x" and hBC: "\<And>x. B x \<Longrightarrow> C x" shows "\<And>x. A x \<Longrightarrow> C x"
  using hAB hBC by auto

lemma nat_le_trans: assumes hxy: "(x::nat) \<le> y" and hyz: "y \<le> z" shows "x \<le> z"
  using hxy hyz by auto

end
'''
    times: list[float] = []
    codes: list[int] = []
    note = ""
    for i in range(repeats):
        work = out_dir / f"isabelle_run_{i}"
        work.mkdir(parents=True, exist_ok=True)
        (work / "ALCBaselines.thy").write_text(theory, encoding="utf-8")
        (work / "ROOT.ML").write_text('use_thys ["ALCBaselines"];\n', encoding="utf-8")
        rc, sec, out, err = run_command([str(isa), "usedir", "-q", "0", "HOL", str(work)], timeout=180)
        times.append(sec)
        codes.append(rc)
        note = (err or out).strip()[:500]
    return timed_result("Isabelle2011-1/HOL auto", "core_logic_batch", times, codes, note)


def run_all(out_dir: Path, *, repeats_lean: int = 5, repeats_alc_full: int = 3, repeats_isabelle: int = 3) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[TimedRun] = []
    for case in LEAN_CASES:
        ok, times, codes, note = time_lean_source(case["manual"], repeats=repeats_lean)
        results.append(timed_result("Lean manual/check", case["name"], times, codes, note if not ok else ""))
        ok, times, codes, note = time_lean_source(case["aesop"], imports="import Aesop\n\n", repeats=repeats_lean)
        results.append(timed_result("Lean+Aesop", case["name"], times, codes, note if not ok else ""))
        results.append(time_alc_inprocess(case["state"], repeats=50))
        results[-1] = TimedRun(results[-1].system, case["name"], results[-1].ok, results[-1].seconds_mean, results[-1].seconds_median, results[-1].seconds_min, results[-1].seconds_max, results[-1].repeats, results[-1].returncodes, results[-1].note)
        results.append(time_alc_full(case, repeats=repeats_alc_full))
    results.append(run_isabelle_baseline(out_dir, repeats=repeats_isabelle))
    data = {"results": [asdict(r) for r in results]}
    (out_dir / "actual_baseline_timings_v8.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (out_dir / "actual_baseline_timings_v8.md").write_text(markdown_report(results), encoding="utf-8")
    return data


def markdown_report(results: list[TimedRun]) -> str:
    lines = [
        "# Actual baseline timing comparison (v8)",
        "",
        "These timings execute real processes in the local artifact environment. They are wall-clock smoke tests, not a statistically controlled benchmark. Lean/Aesop rows invoke Lean 4.29.1; ALC full rows run the Lean-state ingestion, candidate patching, and Lean verification loop; Isabelle rows invoke the uploaded Isabelle2011-1 bundle through `isabelle usedir`.",
        "",
        "| System | Case | OK | Repeats | Mean s | Median s | Min s | Max s | Note |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in results:
        note = r.note.replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| {r.system} | `{r.case}` | {'yes' if r.ok else 'no'} | {r.repeats} | {r.seconds_mean:.4f} | {r.seconds_median:.4f} | {r.seconds_min:.4f} | {r.seconds_max:.4f} | {note} |")
    lines += [
        "",
        "Interpretation: ALC in-process suggestion measures only symbolic ranking. ALC full solve+verify includes launching Lean at least twice and is therefore not meant to be faster than an in-kernel tactic. A failed Aesop row is still informative: it marks a goal where the default Aesop rule set did not close the proof in this environment.",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", type=Path, default=Path("generated/timing_v8"))
    p.add_argument("--repeats-lean", type=int, default=5)
    p.add_argument("--repeats-alc-full", type=int, default=3)
    p.add_argument("--repeats-isabelle", type=int, default=3)
    args = p.parse_args()
    run_all(args.out_dir, repeats_lean=args.repeats_lean, repeats_alc_full=args.repeats_alc_full, repeats_isabelle=args.repeats_isabelle)
    print(args.out_dir / "actual_baseline_timings_v8.md")
