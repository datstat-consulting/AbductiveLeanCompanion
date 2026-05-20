example {P Q : Prop} (hp : P) (h : P → Q) : Q := by
  exact h hp
