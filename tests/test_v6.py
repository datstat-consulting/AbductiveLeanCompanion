from alc import AbductiveLeanCompanion, parse_tactic_state


def first_code(src: str) -> str:
    suggestions = AbductiveLeanCompanion.default().suggest(parse_tactic_state(src), limit=3)
    assert suggestions, "expected at least one suggestion"
    return suggestions[0].lean_code


def test_limit_add():
    code = first_code("""
a : ℕ → α
b : ℕ → α
L : α
M : α
ha : Tendsto a atTop (𝓝 L)
hb : Tendsto b atTop (𝓝 M)
⊢ Tendsto (fun n => a n + b n) atTop (𝓝 (L + M))
""")
    assert "ha.add hb" in code


def test_heine_cantor():
    code = first_code("""
X : Type u
Y : Type v
f : X → Y
s : Set X
hf : ContinuousOn f s
hs : IsCompact s
⊢ UniformContinuousOn f s
""")
    assert "hs.uniformContinuousOn_of_continuous hf" in code


def test_measurable_add():
    code = first_code("""
α : Type u
β : Type v
f : α → β
g : α → β
hf : Measurable f
hg : Measurable g
⊢ Measurable (fun x => f x + g x)
""")
    assert "hf.add hg" in code


def test_integral_add_plan():
    code = first_code("""
f : α → E
g : α → E
μ : Measure α
hf : Integrable f μ
hg : Integrable g μ
⊢ ∫ x, (f x + g x) ∂μ = ∫ x, f x ∂μ + ∫ x, g x ∂μ
""")
    assert "integral_add" in code


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("v6 tests passed")
