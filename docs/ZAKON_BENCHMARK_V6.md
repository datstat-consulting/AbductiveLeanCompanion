# Zakon-style benchmark notes

The v6 benchmark adds a small hand-curated suite inspired by topics in Elias Zakon's *Mathematical Analysis I* and *Mathematical Analysis II*.

This is not yet a full ingestion of the textbooks. It is a proof-pattern benchmark derived from representative theorem families in the texts.

## Analysis I families represented

- continuity as a Tendsto statement
- continuity of compositions
- algebra of sequence limits
- uniqueness of sequence limits
- convergence implies Cauchy
- compact implies closed
- finite unions of compact sets
- continuous images of compact sets
- Heine--Cantor uniform continuity on compact sets
- differentiability implies continuity
- derivative of a constant
- monotone bounded convergence as a high-level proof plan

## Analysis II families represented

- measurability of constant functions
- measurability closed under addition
- a.e. strong measurability from measurability
- linearity of the integral under integrability hypotheses

## Current benchmark result

`benchmarks/cases_v6.json` contains 44 cases total.

The latest run found the expected bridge in:

```text
44 / 44 cases
```

## What counts as success

A case is successful when the expected proof bridge appears in ALC's ranked suggestions. This is a next-step planning benchmark, not a full theorem-proving benchmark.

## What remains

A paper-quality Zakon evaluation should eventually:

1. enumerate chapter-level theorem families;
2. map each family to Lean/Mathlib theorem statements;
3. run ALC against actual Lean proof states;
4. run baselines (`simp`, `aesop`, `exact?`, `apply?`, `linarith`, `omega`) on the same states;
5. classify outputs as Lean-certified, advisory skeleton, or failure.
