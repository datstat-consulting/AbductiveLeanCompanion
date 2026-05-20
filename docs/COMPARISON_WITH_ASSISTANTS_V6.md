# Positioning against existing proof assistants and proof automation

ALC is a companion layer for Lean, not a replacement for Lean, Rocq/Coq, Isabelle, or any trusted kernel.

## Trust boundary

| Component | Trusted? | Role |
|---|---:|---|
| Lean kernel | yes | checks the final proof term/script |
| ALC strategy registry | no | proposes proof bridges |
| ALC ranking | no | prioritizes candidates |
| Mathlib index search | no | suggests candidate lemma names |
| LLMs, if later added | no | optional proposal generators only |

## Against Lean tactics

Lean tactics such as `simp`, `aesop`, `exact?`, and `apply?` are baselines, not competitors. ALC should call them when they are the best bridge. The difference is that ALC treats the missing proof move itself as an explanatory object.

Example:

```lean
hxy : x ≤ y
hyz : y ≤ z
⊢ x ≤ z
```

ALC emits not only `exact le_trans hxy hyz`, but an explanation: the goal and hypotheses share a hidden middle term `y`.

## Against Aesop

Aesop is white-box best-first proof search over rules. ALC is abductive planning over strategy schemas. The distinction is methodological: ALC searches for the explanation that would make the goal follow, then emits Lean code. In practice, ALC may use Aesop as a fallback or as a subroutine for residual goals.

## Against Sledgehammer and hammers

Hammer systems connect proof assistants to external ATPs/SMT solvers and reconstruct a proof. ALC is not a first-order hammer. It targets mathematical proof-plan recognition: transitivity bridges, limit-algebra bridges, compactness bridges, measurability bridges, and textbook proof patterns.

## Against LLM proof copilots

LLM systems generate tactic candidates statistically. ALC is symbolic and inspectable. The system can explain why a strategy was chosen, list prerequisites, and score the bridge. LLMs could later be added as untrusted strategy generators whose proposals are filtered by ALC and verified by Lean.

## Intended role

ALC is best described as:

> a symbolic abductive proof-discovery assistant for Lean.

The strongest journal framing is not "we built a new proof assistant", but:

> we built a proof-discovery layer that complements proof assistants by making proof-plan abduction explicit, inspectable, and Lean-checkable.
