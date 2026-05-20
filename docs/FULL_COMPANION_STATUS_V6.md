# Full companion/assistant status in v6

The v6 system has the following modes.

## 1. Suggest mode

Input: a saved Lean tactic state.

Command:

```bash
PYTHONPATH=. python -m alc suggest examples/logic_state.txt
```

Output: ranked proof suggestions with explanations and candidate Lean code.

## 2. Ingest mode

Input: a Lean file containing `alc?`, `alc_state`, `trace_state`, or an `ALC_TRACE` marker.

Command:

```bash
PYTHONPATH=. python -m alc ingest examples/lean_ingest_logic.lean
```

Output: Lean-emitted proof states parsed by ALC and converted to ranked suggestions.

## 3. Solve mode

Input: a marked Lean file with a hole/sorry following the marker.

Command:

```bash
PYTHONPATH=. python -m alc solve examples/full_integration_logic.lean --out generated/out.lean
```

Output: a patched Lean file if one of the candidate suggestions verifies.

## 4. Benchmark mode

Command:

```bash
PYTHONPATH=. python -m alc.benchmark benchmarks/cases_v6.json
```

Result:

```text
44 / 44 expected next-step bridges found
```

## 5. Comparison mode

Command:

```bash
PYTHONPATH=. python -m alc.evaluation.compare benchmarks/cases_v6.json
```

Output: a lightweight baseline-applicability table. It does not execute Lean tactics yet; it records which baselines are plausible for each proof state.

## Caveat about this run

The Python-level companion and benchmark tests were run. Lean verification was not re-run in this v6 container because the local Lean toolchain archive available in the working directory is incomplete. The v5 package contains previously generated Lean-accepted core integration demos. The next reproducibility milestone is to rerun all v6 examples in a complete Lean + Mathlib environment.
