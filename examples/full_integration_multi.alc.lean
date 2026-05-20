example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  rcases h with ⟨h_0, h_1⟩
  exact ⟨h_1, h_0⟩

example {α : Type} {x y : α} (h : y = x) : x = y := by
  exact h.symm
