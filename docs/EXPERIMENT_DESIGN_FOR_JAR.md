# Experiment Design for a Journal of Automated Reasoning Submission

## Objective

Evaluate whether abductive proof planning helps identify useful next proof steps in Lean-style proof states, while preserving Lean as the final verifier.

## Core questions

1. Does the expected proof bridge appear among ALC's ranked suggestions?
2. How often is the expected bridge top-ranked?
3. How often does emitted Lean code verify?
4. Which domains benefit most from abductive strategy plugins?
5. Does the Mathlib index improve recall over hand-coded strategies alone?
6. Does explanation improve usability compared with opaque tactic search?

## Metrics

| Metric | Definition |
|---|---|
| Top-1 bridge recovery | Expected proof step is the first suggestion. |
| Top-k bridge recovery | Expected proof step appears among first k suggestions. |
| MRR | Mean reciprocal rank of expected proof step. |
| Verified rate | Candidate Lean code accepted by Lean. |
| Suggestion count | Number of candidates generated per state. |
| Explanation coverage | Fraction of suggestions with nonempty explanatory proof-plan data. |

## Benchmark tiers

### Tier 1: Micro proof states

Small proof states where the expected bridge is unambiguous:

- exact hypothesis,
- reflexivity,
- equality symmetry/transitivity,
- implication application,
- universal specialization,
- subset transitivity,
- membership in intersections,
- order bridges,
- contradiction.

### Tier 2: Mathlib bridge states

States where a named library theorem or method is the expected bridge:

- `Tendsto.cauchySeq`,
- compact image under continuous maps,
- closure/interior monotonicity,
- image/preimage membership rewrites,
- algebraic simp/ring/norm_num cases.

### Tier 3: Human proof-plan states

States where the useful output is an explanatory proof plan even if final Lean code delegates to a lemma:

- ε/2 triangle arguments,
- extracting witnesses from existential hypotheses,
- choosing intermediate transitivity nodes,
- induction setup,
- contradiction setup,
- finite-set/cardinality bridge.

## Baselines

Run each benchmark against:

- local exact-hypothesis lookup,
- `simp`,
- `aesop`,
- `exact?`,
- `apply?`,
- premise-overlap retrieval,
- ALC without Mathlib index,
- ALC with Mathlib index.

## Reporting table

| System | Top-1 | Top-5 | MRR | Verified rate | Explanation? |
|---|---:|---:|---:|---:|---:|
| Exact local lookup | | | | | no |
| Lean `simp` | | | | | limited |
| Lean `aesop` | | | | | limited |
| Lean `exact?`/`apply?` | | | | | limited |
| Premise overlap | | | | | no |
| ALC, no index | | | | | yes |
| ALC, with index | | | | | yes |

## Acceptance standard for the prototype paper

A convincing first JAR submission should aim for:

- at least 100 curated proof states,
- at least 50 fully verified emitted Lean candidates,
- domain breakdown over at least 6 domains,
- baselines for Lean built-in tactics where practical,
- clear negative examples and failure analysis.
