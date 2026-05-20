import ALC.Bridge

open ALC

example {α : Sort u} {x y : α} (h : y = x) : x = y := by
  exact h.symm
