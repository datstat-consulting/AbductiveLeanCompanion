import ALC.Bridge

open ALC

example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  rcases h with ⟨h_0, h_1⟩
  exact ⟨h_1, h_0⟩
