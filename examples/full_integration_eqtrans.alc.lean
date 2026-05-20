example {α : Type} {x y z : α} (hxy : x = y) (hyz : y = z) : x = z := by
  exact Eq.trans hxy hyz
