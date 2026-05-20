# Technical specification: Abductive Lean Companion

## Trust model

The companion is deliberately outside the trusted base.

```text
Untrusted: parsing, ranking, abduction, generated suggestions
Trusted:   Lean kernel checking the final term/proof
```

A result is accepted only after Lean verifies it.

## Proof-discovery model

A proof state is modeled as:

```text
Γ ⊢ G
```

The companion searches for an explanation:

```text
E = {strategy, bridge lemma, witnesses, local transformations}
```

such that:

```text
Γ + E plausibly derives G
```

and emits a Lean candidate term/tactic script.

## Strategy object

Each strategy is a rule of the form:

```python
state -> list[ProofSuggestion]
```

A suggestion carries:

```text
name
human title
Lean code
explanation
prerequisites
cost
confidence
tags
```

The ranking objective is intentionally simple in this prototype:

```text
score = cost - confidence
```

The production ranking objective should include:

```text
proof term size
locality of hypotheses
import cost
dependency distance in Mathlib
canonical lemma preference
success history under Lean verification
```

## Domain packs

Current prototype packs:

```text
logic      conjunction destruct/rebuild
order      transitivity bridge for ≤
analysis   Tendsto atTop → CauchySeq; ε/2 triangle proof plan
algebra    canonical simp suggestion
```

Intended packs:

```text
core logic
sets and functions
order and lattices
algebra and ring tactics
topology
real/complex analysis
measure theory
probability
category theory
number theory
```

## Lean integration target

The prototype uses a textual tactic-state parser. The serious version should ingest Lean data through:

```text
InfoTree / LSP / RPC proof-state snapshots
local context declarations
expression ASTs, not strings
declaration environment
available imports
```

String matching is only a bootstrapping layer.

## Mathlib indexer target

The companion should build a searchable theorem index:

```text
declaration name
type signature
namespace
imports
attributes: simp, aesop, norm_cast, mono, continuity, measurability, etc.
usage frequency in Mathlib proofs
```

Candidate bridge lemmas are then found by typed matching and ranked by dependency distance.

## Abductive kernel target

General proof search should combine:

```text
1. local hypothesis matching
2. backward chaining against theorem signatures
3. abducible strategies and witnesses
4. constraints to reject illegal moves
5. Lean verification feedback
```

Example abductive moves:

```text
insert intermediate term y for transitivity
insert limit point L inside a norm/absolute-value expression
split ε into ε/2 or ε/3
choose supremum/infimum witness
extract subsequence
switch to contradiction
use compactness to obtain a convergent subsequence
use measurability closure lemma
try canonical simplifier
```

## Success criterion

The system is successful when it can repeatedly turn proof states into Lean-verified next steps, especially when the step requires inventing a missing mathematical bridge rather than merely applying a syntactic rule.
