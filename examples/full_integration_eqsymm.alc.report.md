# ALC full Lean integration report

Input file: `examples/full_integration_eqsymm.lean`
Output file: `examples/full_integration_eqsymm.alc.lean`
States captured: `1`
Patches applied: `1`
Final Lean run: `OK`
No-sorry certification: `YES`

## Applied patches

### Marker 1

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_8hg_b6qa.lean:2:2`

Captured proof state:
```lean
α : Type
x y : α
h : y = x
⊢ x = y
```

Chosen strategy: `equality.symm` — Flip an equality hypothesis
Confidence: `0.97`; cost: `0.45`

Inserted Lean tactic block:
```lean
exact h.symm
```

## Final verifier output

Command: `/mnt/data/lean-4.29.1-linux/bin/lean examples/full_integration_eqsymm.alc.lean`
