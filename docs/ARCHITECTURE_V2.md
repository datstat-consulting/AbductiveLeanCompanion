# Architecture v2: from prototype to Lean companion

## Layers

### 1. Proof-state intake

Current: textual tactic-state parser.

Target:

```text
Lean LSP / InfoTree / RPC
  local context declarations
  metavariable goal expression
  expected type
  imported environment
  namespace/open declarations
```

### 2. Abductive strategies

Strategies produce explanations of the form:

```text
E = bridge lemma + local hypotheses + synthesized witnesses + tactic skeleton
```

A strategy is not trusted. It only proposes a candidate.

### 3. Theorem index

The source-level index stores:

```text
declaration name
kind: theorem/lemma/def/instance/abbrev
signature fragment
namespace
source file + line
attributes: simp, ext, aesop, norm_cast, fun_prop, ...
```

Current indexer scanned the bundled Mathlib source and found:

```text
205,416 declarations
118,751 theorems
44,402 lemmas
17,483 simp declarations
```

This index is only a retrieval layer. The production system should derive the same data from Lean's environment rather than regex over source.

### 4. Ranking

Current ranking:

```text
score = cost - confidence
```

Production ranking should include:

```text
Lean verification success history
proof term size
locality of hypotheses
import/dependency distance
whether lemma is canonical
whether generated code contains holes/admit/exact?
whether the theorem direction matches the goal
```

### 5. Verification loop

Target loop:

```text
suggest candidate
  ↓
run Lean on candidate
  ↓
if success: return accepted proof
if fail: parse error / subgoal state
  ↓
abduce repair step
```

## Domain-pack policy

Each pack should contain:

```text
exact strategies      produce complete candidate terms
skeleton strategies   produce useful partial proof plans
index queries         map domain goals to Mathlib search terms
constraints           reject illegal uses of a bridge
```

## Why abduction matters

Lean already checks. Search tactics already search. The missing layer is the human step:

```text
"What hidden bridge would make this goal obvious?"
```

Examples:

```text
x ≤ z        abduct y and use x ≤ y ≤ z
x = z        abduct y and use x = y = z
CauchySeq a  abduct convergence-to-limit bridge
x ∈ A ∩ B    abduct two component memberships
IsCompact image  abduct compactness preserved by continuous image
```
