from alc import AbductiveLeanCompanion, parse_tactic_state


def first_code(src: str) -> str:
    suggestions = AbductiveLeanCompanion.default().suggest(parse_tactic_state(src), limit=1)
    assert suggestions, "expected at least one suggestion"
    return suggestions[0].lean_code


def test_analysis_cauchy():
    code = first_code("""
a : ℕ → α
L : α
h : Tendsto a atTop (𝓝 L)
⊢ CauchySeq a
""")
    assert "h.cauchySeq" in code


def test_order_trans():
    code = first_code("""
x : α
y : α
z : α
hxy : x ≤ y
hyz : y ≤ z
⊢ x ≤ z
""")
    assert "le_trans hxy hyz" in code


def test_mixed_order_trans():
    code = first_code("""
x : α
y : α
z : α
hxy : x ≤ y
hyz : y < z
⊢ x < z
""")
    assert "lt_of_le_of_lt hxy hyz" in code


def test_logic_and_reorder():
    code = first_code("""
P : Prop
Q : Prop
h : P ∧ Q
⊢ Q ∧ P
""")
    assert "rcases h" in code and "exact ⟨h_1, h_0⟩" in code


def test_implication():
    code = first_code("""
P : Prop
Q : Prop
hp : P
h : P → Q
⊢ Q
""")
    assert "exact h hp" in code


def test_forall():
    code = first_code("""
P : α → Prop
a : α
h : ∀ x, P x
⊢ P a
""")
    assert "exact h a" in code


def test_equality_symm():
    code = first_code("""
x : α
y : α
h : y = x
⊢ x = y
""")
    assert "h.symm" in code


def test_equality_trans():
    code = first_code("""
x : α
y : α
z : α
hxy : x = y
hyz : y = z
⊢ x = z
""")
    assert "Eq.trans hxy hyz" in code


def test_subset_trans():
    code = first_code("""
A : Set α
B : Set α
C : Set α
hAB : A ⊆ B
hBC : B ⊆ C
⊢ A ⊆ C
""")
    assert "exact hBC (hAB hx)" in code


def test_mem_inter():
    code = first_code("""
x : α
A : Set α
B : Set α
hA : x ∈ A
hB : x ∈ B
⊢ x ∈ A ∩ B
""")
    assert "exact ⟨hA, hB⟩" in code


def test_algebra_simp():
    code = first_code("""
G : Type u
inst : Group G
a : G
⊢ a⁻¹ * a = 1
""")
    assert "simp" in code


def test_topology_compact_image():
    code = first_code("""
f : X → Y
s : Set X
hs : IsCompact s
hf : ContinuousOn f s
⊢ IsCompact (f '' s)
""")
    assert "hs.image hf" in code


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all tests passed")
