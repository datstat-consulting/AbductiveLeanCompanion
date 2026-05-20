# Full companion status in v7

v7 is the first package where the earlier cache issue was corrected and Aesop was actually imported from the uploaded cache.

## Working locally

- Lean 4.29.1 runs from the uploaded archive.
- Aesop import works from the uploaded `.lake` cache.
- `ALC.Bridge` compiles.
- `alc?` emits a real Lean diagnostic state.
- ALC captures the state, ranks candidate bridges, patches source, and reruns Lean.
- Core solved files are Lean-verified by the integration loop.

## Benchmarks

- Symbolic next-step benchmark: 44/44 expected bridges found.
- Full core integration: verified on logic, equality, implication, and Nat-order examples.
- PDF ingestion: Zakon Analysis I/II converted into derived theorem-candidate indexes.

## Still not done

- Full LSP/RPC/InfoTree live plugin.
- Mature Mathlib-heavy proof closing for all Zakon-inspired examples.
- Local Isabelle timing; runner provided, but Isabelle is not installed in this environment.
- Direct `simp`, `exact?`, `apply?`, `linarith`, and `omega` baselines beyond the current Aesop/manual smoke tests.
