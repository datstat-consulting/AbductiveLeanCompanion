from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

from alc.integration import LeanProofIntegrator
from alc.evaluation.actual_baselines import LEAN_CASES


def main() -> int:
    name = sys.argv[1]
    case = next(c for c in LEAN_CASES if c["name"] == name)
    with tempfile.TemporaryDirectory(prefix="alc_case_once_") as d:
        src = Path(d) / f"{name}.lean"
        out = Path(d) / f"{name}.solved.lean"
        src.write_text(case["alc"], encoding="utf-8")
        t0 = time.perf_counter()
        result = LeanProofIntegrator().solve_file(src, out=out, verify=True, max_candidates=4, limit=4)
        sec = time.perf_counter() - t0
        print(json.dumps({"case": name, "ok": result.ok, "seconds": sec, "report": result.report()[:1000]}))
        return 0 if result.ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
