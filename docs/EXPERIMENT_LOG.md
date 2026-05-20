# Experiment log

## Prototype v1

Built a small abductive real-analysis kernel capable of recognizing the textbook bridge:

```text
Tendsto a atTop (𝓝 L)  ⟹  CauchySeq a
```

It emits:

```lean
by
  exact h.cauchySeq
```

and records the human explanation: split ε, insert the limit point, use the triangle inequality.

## Companion v2

Generalized to a Lean companion with these packs:

```text
logic, equality, order, sets, topology, analysis, algebra
```

Added:

```text
- source-level Mathlib theorem indexer
- optional theorem-index bridge search
- Lean verification wrapper
- benchmark suite
- generated reports for examples
```

## Current local verification status

`generated/VerifiedCoreDemo.lean` verifies successfully with the bundled Lean executable and Std import.

Mathlib-heavy files are Lean-shaped but not fully checked in this container because the available Mathlib cache is incomplete. The verifier reports missing `.olean` dependencies such as:

```text
Mathlib/Topology/Algebra/Constructions.olean
```

This is an environment/cache issue, not a trust-boundary change: Mathlib examples should be considered suggestions until checked in a complete Lean + Mathlib environment.

## Benchmark

The included next-step benchmark passes:

```text
12/12 expected next-step patterns found
```

Benchmarks are intentionally small and textual. They are regression tests for the strategy layer, not a claim of complete theorem proving.
