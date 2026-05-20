example {α : Type} {x y : α} (h : y = x) : x = y := by
  exact h.symm
