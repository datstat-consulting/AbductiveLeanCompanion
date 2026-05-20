# AbductiveLeanCompanion

Abductive Lean Companion is a research prototype for an abductive proof-discovery layer above Lean.

Lean remains the trusted verifier. The companion reads Lean-style proof states, abduces likely missing proof bridges, ranks candidate tactics or proof plans, emits Lean code, and can rerun Lean to check generated solutions when a Lean environment is available.

## Repository layout

```text
alc/          Python package for abductive proof planning and Lean integration
lean/         Lean bridge module, including ALC.Bridge
examples/     Lean and proof-state examples
tests/        Python regression tests
benchmarks/   JSON benchmark cases
generated/    Benchmark reports, timing reports, ingestion reports, sample indexes
docs/         Architecture, integration, positioning, and evaluation notes
scripts/      Environment helpers
paper/        Manuscript PDF, LaTeX source, and refs.bib
```

The ZIP is arranged so that these files and folders appear directly at the archive root. There is no enclosing top-level project directory.

## Installation

From a fresh clone:

```bash
python -m pip install -e .
```

For local development without installation:

```bash
PYTHONPATH=. python -m alc examples/logic_state.txt
```

## Basic usage

Rank suggestions for a saved proof-state text file:

```bash
PYTHONPATH=. python -m alc examples/analysis_state.txt
```

Run the older symbolic benchmark suite:

```bash
PYTHONPATH=. python -m alc.benchmark benchmarks/cases_v6.json --out generated/benchmark_report_local.md
```

Run/check the corrected v9 formal Zakon-style suite after setting `lean` on PATH:

```bash
lean generated/zakon_formal_v9/ZakonFormal_ALC.lean
```

The v9 reports are in:

```text
generated/zakon_formal_v9/formal_zakon_comparison_v9.md
generated/test_run_v9.md
```

Run the Python tests:

```bash
PYTHONPATH=. python tests/test_companion.py
PYTHONPATH=. python tests/test_v6.py
```

## Lean bridge

The Lean bridge lives in:

```text
lean/ALC/Bridge.lean
```

It supports proof-state emission through `alc_state` / `alc?`-style diagnostics. The Python integration layer can run Lean, capture the proof state, generate candidates, patch a file, and rerun Lean for verification when Lean and the necessary imports are available.

See:

```text
docs/FULL_LEAN_INTEGRATION_V5.md
docs/CACHE_AND_BASELINES_V7.md
docs/ZAKON_FORMAL_V9.md
```

## Paper

The manuscript is in:

```text
paper/alc_jar_paper.pdf
paper/alc_jar_paper.tex
paper/refs.bib
```

The paper uses `scrartcl`, AMS packages, `hyperref`, `booktabs`, and BibTeX. It does not use `natbib`.

## Trust boundary

```text
Untrusted: parsing, heuristic matching, abduction, ranking, emitted suggestions
Trusted:   Lean checking the final proof script or proof term
```

A mathematical proof is treated as certified only after Lean accepts the generated output.

## License

This repository is released under the MIT License. See `LICENSE`.

## v9 results

The corrected v9 evaluation separates corpus extraction from formal proof-assistant comparison. The 2,353 Zakon-extracted candidates are a corpus-mining result, not a proof benchmark. Direct comparison is run only on formal theorem statements.

```text
ALC-generated Lean batch: 100/100 verified, 2.54 s
Default Aesop batch:      68/100 solved, 17.41 s
Isabelle/HOL auto batch:  100/100 solved, 4.33 s
```
