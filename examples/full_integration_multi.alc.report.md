# ALC full Lean integration report

Input file: `examples/full_integration_multi.lean`
Output file: `examples/full_integration_multi.alc.lean`
States captured: `2`
Patches applied: `2`
Final Lean run: `OK`
No-sorry certification: `YES`

## Applied patches

### Marker 1

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_j8ye1td3.lean:2:2`

Captured proof state:
```lean
P Q : Prop
h : P ∧ Q
⊢ Q ∧ P
```

Chosen strategy: `logic.and_from_hypothesis` — Abduce conjunction reordering from an existing conjunctive hypothesis
Confidence: `0.92`; cost: `0.80`

Inserted Lean tactic block:
```lean
rcases h with ⟨h_0, h_1⟩
exact ⟨h_1, h_0⟩
```

### Marker 2

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_j8ye1td3.lean:6:2`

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

Command: `/mnt/data/lean-4.29.1-linux/bin/lean examples/full_integration_multi.alc.lean`
