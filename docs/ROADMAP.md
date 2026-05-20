# Roadmap

## Stage 0: Prototype

Status: implemented.

- textual Lean-state parser
- strategy registry
- ranked suggestions
- logic/order/analysis/algebra domain stubs
- CLI
- small test suite

## Stage 1: Strong local assistant

Goal: useful for theorem-proving sessions.

- parse real Lean goal snapshots reliably
- support named local constants and namespaces
- emit multiple candidates
- run Lean on generated candidates when a project is available
- cache successes and failures

## Stage 2: Mathlib-aware assistant

Goal: use Mathlib as a structured knowledge base.

- index declarations and theorem signatures
- search local context + imported declarations
- learn common proof-term shapes from existing proofs
- distinguish theorem-applicable, simp-solvable, ring/nlinarith-solvable, aesop-solvable goals

## Stage 3: Abductive proof planner

Goal: solve multi-step proof gaps.

- build proof-plan trees
- introduce intermediate goals
- infer witnesses: ε/2, N, supremum, subsequence, finite cover
- maintain constraints: positivity, nonzero denominators, compactness prerequisites, measurability prerequisites
- verify each step with Lean

## Stage 4: Domain packs

Goal: expand beyond real analysis.

- algebra: group/ring/module common bridges
- order: lattices, monotonicity, intervals
- topology: closure/interior/compactness/continuity
- measure/probability: measurability, integrability, convergence modes
- category theory: universal property bridges

## Stage 5: Benchmarking

Goal: evaluate as a serious complement to Lean.

Benchmarks should include:

- next-step success rate from Lean proof states
- full theorem completion rate for short lemmas
- median number of Lean failures before success
- average import/dependency cost
- comparison against `simp`, `aesop`, `exact?`, `apply?`, and LLM-only baselines

## Stage 6: Editor integration

Goal: appear as a useful side panel in a Lean workflow.

- given current proof state, show ranked abductive explanations
- allow inserting candidate code
- record whether Lean accepted it
- refine ranking from feedback
