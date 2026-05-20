import ALC.Bridge

open ALC

example {x y z : Nat} (hxy : x ≤ y) (hyz : y ≤ z) : x ≤ z := by
  exact Nat.le_trans hxy hyz
