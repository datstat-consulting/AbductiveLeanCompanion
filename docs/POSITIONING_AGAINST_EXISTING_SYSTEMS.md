# Positioning Against Existing Proof Assistants and Automation

## Core thesis

The Abductive Lean Companion (ALC) is **not** a new trusted proof assistant and is not intended to replace Lean, Rocq/Coq, Isabelle, Agda, or HOL-family provers. Its role is narrower and more complementary:

> ALC is an abductive proof-discovery layer that proposes missing proof bridges, intermediate witnesses, and candidate Lean proof terms/tactics; Lean remains the trusted kernel that accepts or rejects the result.

The system is best positioned as a **proof-planning companion for Lean**.

## Trust boundary

| Component | Trusted? | Responsibility |
|---|---:|---|
| Lean kernel | Yes | Verifies final proof terms. |
| Mathlib | Conditionally trusted as normal Lean library infrastructure | Provides definitions, lemmas, and tactic infrastructure. |
| ALC abductive planner | No | Suggests proof plans, bridge lemmas, and Lean code. |
| Mathlib index search | No | Retrieves candidate declarations. |
| LLM or external systems, if later added | No | May propose tactics or sketches; never certify. |

The publishable claim should be:

> ALC improves the proof-discovery layer while preserving the ordinary Lean trust model.

## Distinction from major systems

| System family | Primary role | Typical automation style | ALC distinction |
|---|---|---|---|
| Lean | Trusted proof assistant and programming language | Tactics, elaboration, typeclass search, simplification | ALC targets the missing proof-plan layer above Lean; it emits Lean artifacts to be checked. |
| Rocq/Coq | Trusted proof assistant for specifications, programs, proofs | Tactics, automation, extraction, plugins | ALC is Lean-native and strategy-abductive rather than a separate prover. |
| Isabelle/HOL | Mature generic proof assistant | Sledgehammer, `auto`, simplifier, structured Isar proofs | ALC is closer to proof-plan explanation than ATP hammering; it tries to infer why a bridge is relevant. |
| Agda | Dependently typed programming/proving language | Hole-driven interactive construction | ALC is tactic/proof-state driven; it proposes proof bridges, not merely term refinements. |
| SMT/ATP hammers | External proof search and premise selection | Translate goals to first-order logic/SMT, call provers, reconstruct | ALC keeps proof strategies as explicit abducibles and can expose human-style proof plans. |
| LLM proof tools | Statistical tactic/proof generation | Model-generated candidate scripts, often many retries | ALC is symbolic, inspectable, constrained, and rankable; LLMs can later become only one untrusted strategy source. |

## Distinction from Lean tactics

ALC should not compete with `simp`, `aesop`, `linarith`, `omega`, `ring`, `exact?`, or `apply?` on their home ground. Instead, ALC should orchestrate and explain when these moves are likely to be part of a proof plan.

Examples:

- For `a⁻¹ * a = 1`, ALC should recommend `simp` rather than re-proving group simplification.
- For `h : Tendsto a atTop (𝓝 L) ⊢ CauchySeq a`, ALC can recommend `exact h.cauchySeq`, while also exposing the underlying human proof plan: use an ε/2 triangle bridge through the limit.
- For `hxy : x ≤ y`, `hyz : y < z ⊢ x < z`, ALC should abduce the mixed bridge `lt_of_le_of_lt hxy hyz`.

Thus the contribution is not a larger tactic collection. The contribution is a layer that represents **proof strategies themselves as abducible hypotheses**.

## Distinction from hammers

Hammers typically ask:

> Can external provers find a proof from a translated goal and a selected fact set?

ALC asks:

> What missing mathematical move would make this proof state intelligible and Lean-verifiable?

This makes ALC useful even when the final Lean code is short. The proof plan is itself an artifact: it can tell the user that the missing bridge is transitivity, compact-image, ε/2 splitting, existential witness selection, contradiction, or rewriting.

## Distinction from LLM copilots

LLM-based theorem-proving tools can be very powerful but are usually opaque and statistical. ALC should be presented as a symbolic complement:

- explicit proof-state features,
- explicit abducible strategies,
- explicit constraints,
- explicit ranking cost,
- explicit emitted Lean code,
- Lean verification as the only certification step.

A future version may include LLMs as strategy generators, but this should be framed carefully:

> LLM suggestions are additional abductive candidates, not a trusted reasoning substrate.

## JAR positioning statement

For the Journal of Automated Reasoning, the paper should be framed as:

> We present an abductive proof-planning architecture for interactive theorem proving. Given a Lean proof state, the system treats proof strategies, bridge lemmas, witnesses, and intermediate goals as abducible hypotheses. Candidate plans are constrained by the local context, ranked by explanatory cost, and compiled into Lean code for independent verification.

The novelty claim:

> Proof discovery is modeled as abductive explanation over proof states.

## What not to claim

Avoid these claims in the paper:

- “ALC is a new proof assistant.”
- “ALC proves theorems independently of Lean.”
- “ALC is sound by itself.”
- “ALC replaces hammers, tactics, or LLM provers.”
- “All generated examples are certified unless Lean has checked them.”

Use these instead:

- “ALC is a companion layer to Lean.”
- “ALC proposes proof plans and Lean candidates.”
- “Certification is delegated to Lean.”
- “ALC complements tactics, hammers, and LLM tools by making proof-plan hypotheses explicit.”
