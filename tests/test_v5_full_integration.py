from pathlib import Path

from alc.integration import LeanProofIntegrator, patch_source_with_suggestion
from alc.strategies.base import ProofSuggestion
from alc.lean.bridge import ensure_bridge_built

ROOT = Path(__file__).resolve().parents[1]


def test_bridge_builds():
    result = ensure_bridge_built(force=True)
    assert result.ok, result.stderr
    assert result.olean_file.exists()


def test_patch_source_replaces_alc_question_and_sorry():
    src = "example {P : Prop} (h : P) : P := by\n  alc?\n  sorry\n"
    sug = ProofSuggestion("x", "x", "by\n  exact h", ())
    patched = patch_source_with_suggestion(src, sug)
    assert "alc?" not in patched
    assert "sorry" not in patched
    assert "  exact h" in patched


def test_full_integration_logic_verifies(tmp_path):
    integrator = LeanProofIntegrator()
    out = tmp_path / "logic_solved.lean"
    result = integrator.solve_file(ROOT / "examples" / "full_integration_logic.lean", out=out)
    assert result.ok, result.report()
    assert out.exists()
    text = out.read_text()
    assert "rcases h" in text
    assert "sorry" not in text


if __name__ == "__main__":
    test_bridge_builds()
    test_patch_source_replaces_alc_question_and_sorry()
    test_full_integration_logic_verifies(Path("/tmp"))
    print("v5 full integration smoke tests passed")
