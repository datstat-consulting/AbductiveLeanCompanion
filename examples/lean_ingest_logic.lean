/- ALC v4 ingestion demo.
   `-- ALC_TRACE` is replaced by `trace_state` before Lean is run. -/
example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  -- ALC_TRACE
  sorry
