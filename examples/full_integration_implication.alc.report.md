# ALC full Lean integration report

Input file: `examples/full_integration_implication.lean`
Output file: `examples/full_integration_implication.alc.lean`
States captured: `1`
Patches applied: `1`
Final Lean run: `OK`
No-sorry certification: `YES`

## Applied patches

### Marker 1

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_w7z46miq.lean:2:2`

Captured proof state:
```lean
P Q : Prop
hp : P
h : P → Q
⊢ Q
```

Chosen strategy: `logic.apply_implication` — Apply a local implication to a matching fact
Confidence: `0.96`; cost: `0.50`

Inserted Lean tactic block:
```lean
exact h hp
```

## Final verifier output

Command: `/mnt/data/lean-4.29.1-linux/bin/lean examples/full_integration_implication.alc.lean`
