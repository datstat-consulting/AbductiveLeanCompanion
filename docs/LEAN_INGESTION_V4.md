# Lean ingestion in ALC v4

ALC v4 no longer needs proof states to be hand-copied into text files. It can ask Lean to elaborate a `.lean` file and capture the tactic state emitted by Lean itself.

## Mechanism

The ingestion layer runs:

```bash
lean --json file.lean
```

and extracts JSON diagnostic messages produced by Lean's `trace_state` tactic. Each captured state is parsed into ALC's internal `LeanState` representation, then passed to the ordinary abductive strategy registry.

This keeps the trust boundary clean:

```text
Lean elaborates and prints the proof state.
ALC parses that state and suggests candidate code.
Lean must still verify any final proof.
```

## Marker-based usage

Place `-- ALC_TRACE` inside a tactic block:

```lean
example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  -- ALC_TRACE
  sorry
```

Then run:

```bash
PYTHONPATH=. python -m alc ingest examples/lean_ingest_logic.lean
```

ALC replaces the marker with `trace_state` in a temporary file, runs Lean, captures the JSON trace, and prints ranked proof suggestions.

## Explicit trace usage

You can also put `trace_state` directly in the Lean file:

```lean
example {α : Type} {x y : α} (h : y = x) : x = y := by
  trace_state
  sorry
```

Then run:

```bash
PYTHONPATH=. python -m alc ingest examples/lean_ingest_eqsymm.lean
```

## Auto-injection usage

For small examples, ALC can insert `trace_state` after the first `by`:

```bash
PYTHONPATH=. python -m alc ingest MyFile.lean --auto
```

Marker-based tracing is preferred for real files because it specifies exactly which proof state should be captured.

## What changed from v3

- Added `alc.lean.ingest.LeanStateIngestor`.
- Added `python -m alc ingest <file.lean>`.
- Added parser support for Lean's grouped locals, e.g. `P Q : Prop` and `x y : α`.
- Added tests that run the Lean 4.29.1 binary and parse real JSON diagnostic output.
- Added generated demos showing ingestion followed by ALC suggestions.

## Limitations

This is diagnostic-message ingestion, not yet a full long-running Lean LSP/RPC session. It is enough to ground ALC in real Lean elaboration output and is much stronger than hand-written proof-state text. A later version should connect to Lean's server/RPC layer to pull InfoTree states directly from editor positions and provide interactive latency.
