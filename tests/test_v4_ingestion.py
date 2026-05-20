from pathlib import Path

from alc import AbductiveLeanCompanion, LeanStateIngestor, parse_tactic_state

ROOT = Path(__file__).resolve().parents[1]


def test_parser_expands_grouped_hypotheses():
    st = parse_tactic_state("""
P Q : Prop
h : P ∧ Q
⊢ Q ∧ P
""")
    assert [h.name for h in st.hypotheses] == ["P", "Q", "h"]
    assert st.goal == "Q ∧ P"


def test_ingests_trace_state_from_lean_json():
    result = LeanStateIngestor().capture_file(ROOT / "examples" / "lean_ingest_logic.lean")
    assert result.states, result.stderr or result.stdout
    st = result.first_state()
    assert st.goal == "Q ∧ P"
    assert any(h.name == "h" and "P ∧ Q" in h.type for h in st.hypotheses)


def test_companion_suggests_from_ingested_state():
    result = LeanStateIngestor().capture_file(ROOT / "examples" / "lean_ingest_logic.lean")
    st = result.first_state()
    suggestions = AbductiveLeanCompanion.default().suggest(st, limit=10)
    codes = [s.lean_code for s in suggestions]
    assert any("rcases h" in c and "⟨" in c for c in codes), codes


def test_auto_trace_injection_after_first_by():
    src = """example {α : Type} {x y : α} (h : y = x) : x = y := by
  sorry
"""
    result = LeanStateIngestor().capture_source(LeanStateIngestor.inject_trace(src, inject_after_first_by=True))
    assert result.states, result.stderr or result.stdout
    suggestions = AbductiveLeanCompanion.default().suggest(result.first_state(), limit=10)
    assert any("h.symm" in s.lean_code for s in suggestions)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("v4 ingestion tests passed")
