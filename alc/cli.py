from __future__ import annotations

import argparse
import sys
from pathlib import Path

from alc.companion import AbductiveLeanCompanion
from alc.lean.index import TheoremIndex
from alc.lean.verification import LeanVerifier
from alc.lean.bridge import ensure_bridge_built
from alc.integration import LeanProofIntegrator


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    commands = {"suggest", "ingest", "solve", "build-bridge", "index", "search-index", "verify"}
    if argv and argv[0] not in commands and not argv[0].startswith("-"):
        argv = ["suggest", *argv]

    parser = argparse.ArgumentParser(description="Abductive Lean Companion: ranked proof-plan suggestions for Lean tactic states.")
    sub = parser.add_subparsers(dest="cmd")

    suggest = sub.add_parser("suggest", help="suggest Lean code for a tactic-state text file")
    suggest.add_argument("state_file", type=Path, help="Text file containing a Lean tactic state.")
    suggest.add_argument("--limit", type=int, default=5)
    suggest.add_argument("--index-file", type=Path, default=None, help="optional Mathlib source index jsonl")

    ingest = sub.add_parser("ingest", help="run Lean --json, capture trace_state/alc? proof states, and suggest code")
    ingest.add_argument("lean_file", type=Path, help="Lean file containing `alc?`, `alc_state`, trace_state, or -- ALC_TRACE")
    ingest.add_argument("--limit", type=int, default=5)
    ingest.add_argument("--auto", action="store_true", help="inject trace_state after the first `by` if no marker/trace_state is present")
    ingest.add_argument("--no-marker", action="store_true", help="do not replace -- ALC_TRACE with trace_state")

    solve = sub.add_parser("solve", help="full integration: ingest a marked Lean goal, patch with candidates, and verify")
    solve.add_argument("lean_file", type=Path, help="Lean file containing `alc?`/`alc_state` or an ALC marker followed by sorry/admit")
    solve.add_argument("--out", type=Path, default=None, help="where to write the first Lean-verified patched file")
    solve.add_argument("--limit", type=int, default=8)
    solve.add_argument("--max-candidates", type=int, default=8)
    solve.add_argument("--no-verify", action="store_true", help="do not run Lean verification")
    solve.add_argument("--auto", action="store_true", help="inject trace_state after first by when no marker is present")
    solve.add_argument("--report-out", type=Path, default=None, help="optional markdown report path")

    build_bridge = sub.add_parser("build-bridge", help="compile lean/ALC/Bridge.lean so `import ALC.Bridge` works")
    build_bridge.add_argument("--force", action="store_true")

    index = sub.add_parser("index", help="scan Lean source files and build a rough theorem index")
    index.add_argument("root", type=Path, help="Root directory containing .lean source files, e.g. Mathlib")
    index.add_argument("--out", type=Path, default=Path("generated/mathlib_index.jsonl"))
    index.add_argument("--max-files", type=int, default=None)

    search = sub.add_parser("search-index", help="search a generated theorem index")
    search.add_argument("index_file", type=Path)
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)

    verify = sub.add_parser("verify", help="call Lean on a generated .lean file")
    verify.add_argument("lean_file", type=Path)

    # Backward-compatible default: `python -m alc examples/state.txt`.
    parser.add_argument("legacy_state_file", nargs="?", type=Path)
    parser.add_argument("--limit", type=int, default=5)

    args = parser.parse_args(argv)

    if args.cmd == "suggest" or (args.cmd is None and args.legacy_state_file is not None):
        state_file = args.state_file if args.cmd == "suggest" else args.legacy_state_file
        limit = args.limit
        state_src = state_file.read_text(encoding="utf-8")
        companion = (AbductiveLeanCompanion.with_mathlib_index(TheoremIndex.load_jsonl(args.index_file))
                     if getattr(args, "index_file", None) else AbductiveLeanCompanion.default())
        print(companion.report(state_src, limit=limit))
        return 0

    if args.cmd == "ingest":
        companion = AbductiveLeanCompanion.default()
        print(companion.ingest_file(args.lean_file, limit=args.limit, inject_marker=not args.no_marker, inject_after_first_by=args.auto))
        return 0

    if args.cmd == "solve":
        integrator = LeanProofIntegrator()
        result = integrator.solve_file(
            args.lean_file,
            out=args.out,
            limit=args.limit,
            max_candidates=args.max_candidates,
            verify=not args.no_verify,
            inject_after_first_by=args.auto,
        )
        report = result.report()
        if args.report_out:
            args.report_out.write_text(report, encoding="utf-8")
        print(report)
        return 0 if result.ok or args.no_verify else 1

    if args.cmd == "build-bridge":
        result = ensure_bridge_built(force=args.force)
        print("OK" if result.ok else "FAILED")
        print(f"source: {result.source}")
        print(f"olean:  {result.olean_file}")
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return 0 if result.ok else 1

    if args.cmd == "index":
        idx = TheoremIndex.scan(args.root, max_files=args.max_files)
        idx.save_jsonl(args.out)
        print(f"indexed {len(idx.declarations)} declarations -> {args.out}")
        print(idx.stats())
        return 0

    if args.cmd == "search-index":
        idx = TheoremIndex.load_jsonl(args.index_file)
        for score, decl in idx.search(args.query, limit=args.limit):
            print(f"{score:5.2f} {decl.full_name} ({decl.kind}) {decl.file}:{decl.line}")
            print(f"      {decl.signature}")
        return 0

    if args.cmd == "verify":
        result = LeanVerifier().verify_file(args.lean_file)
        print("OK" if result.ok else "FAILED")
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return 0 if result.ok else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
