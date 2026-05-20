from alc import AbductiveLeanCompanion, parse_tactic_state
from alc.evaluation.baselines import baseline_applicability


def suggest_code(src: str, needle: str) -> None:
    suggestions = AbductiveLeanCompanion.default().suggest(parse_tactic_state(src), limit=10)
    assert any(needle in s.lean_code for s in suggestions), f"missing {needle!r}; got {[s.lean_code for s in suggestions]}"


def test_iff_forward_and_reverse():
    suggest_code("""
P : Prop
Q : Prop
hiff : P ↔ Q
hp : P
⊢ Q
""", "hiff.mp hp")
    suggest_code("""
P : Prop
Q : Prop
hiff : P ↔ Q
hq : Q
⊢ P
""", "hiff.mpr hq")


def test_or_intro_and_exists_intro():
    suggest_code("""
P : Prop
Q : Prop
hp : P
⊢ P ∨ Q
""", "Or.inl hp")
    suggest_code("""
P : α → Prop
a : α
ha : P a
⊢ ∃ x, P x
""", "exact ⟨a, ha⟩")


def test_baseline_classifier_smoke():
    results = baseline_applicability("""
P : Prop
hp : P
⊢ P ∨ Q
""")
    assert any(r.name == "constructor" and r.likely_applicable for r in results)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("v3 tests passed")
