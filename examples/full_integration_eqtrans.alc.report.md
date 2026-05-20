# ALC full Lean integration report

Input file: `examples/full_integration_eqtrans.lean`
Output file: `examples/full_integration_eqtrans.alc.lean`
States captured: `1`
Patches applied: `1`
Final Lean run: `OK`
No-sorry certification: `YES`

## Applied patches

### Marker 1

Lean trace location: `/mnt/data/abductive_lean_companion/examples/alc_trace_ue7nwul3.lean:2:2`

Captured proof state:
```lean
α : Type
x y z : α
hxy : x = y
hyz : y = z
⊢ x = z
```

Chosen strategy: `equality.trans` — Abduce an equality-transitivity bridge
Confidence: `0.96`; cost: `0.55`

Inserted Lean tactic block:
```lean
exact Eq.trans hxy hyz
```

## Final verifier output

Command: `/mnt/data/lean-4.29.1-linux/bin/lean examples/full_integration_eqtrans.alc.lean`
