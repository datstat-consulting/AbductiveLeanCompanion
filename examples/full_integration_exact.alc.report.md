# ALC full Lean integration report

Input file: `examples/full_integration_exact.lean`
Output file: `examples/full_integration_exact.alc.lean`
States captured: `1`
Patches applied: `1`
Final Lean run: `OK`
No-sorry certification: `YES`

## Applied patches

### Marker 1

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_s3jyue24.lean:2:2`

Captured proof state:
```lean
P : Prop
hp : P
⊢ P
```

Chosen strategy: `core.exact_hypothesis` — Close the goal with an exact local hypothesis
Confidence: `0.99`; cost: `0.05`

Inserted Lean tactic block:
```lean
exact hp
```

## Final verifier output

Command: `/mnt/data/lean-4.29.1-linux/bin/lean examples/full_integration_exact.alc.lean`
