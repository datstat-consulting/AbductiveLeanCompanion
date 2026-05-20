#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/lean_env.sh"
echo "Lean: $(lean --version)"
cat > /tmp/alc_aesop_smoke.lean <<'LEAN'
import Aesop
example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  aesop
LEAN
timeout 20s lean /tmp/alc_aesop_smoke.lean
echo "Aesop smoke test: OK"
