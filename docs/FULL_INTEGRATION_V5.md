# Full Lean integration in v5

v5 adds an end-to-end Lean integration loop. The companion no longer stops at parsing copied proof-state text or printing suggestions; it can ingest a Lean proof hole, patch a candidate proof into a Lean file, and ask Lean to verify the patched file.

## Workflow

```text
Lean source containing `alc?`, `alc_state`, or `-- ALC_TRACE`
        ↓
ALC builds the tiny Lean bridge module `ALC.Bridge`
        ↓
ALC runs `lean --json` and captures an ALC-prefixed proof-state diagnostic
        ↓
ALC parses the real Lean-emitted local context and goal
        ↓
ALC ranks abductive proof suggestions
        ↓
ALC patches the marker plus following `sorry`/`admit`
        ↓
ALC runs Lean on candidate patched files
        ↓
The first Lean-accepted candidate is written to disk
```

## Lean-side marker

The most Lean-native marker is the `alc?` tactic from `ALC.Bridge`:

```lean
import ALC.Bridge

open ALC

example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  alc?
  sorry
```

Run:

```bash
PYTHONPATH=. python -m alc solve examples/full_integration_alc_question.lean
```

ALC writes a solved file such as:

```lean
import ALC.Bridge

open ALC

example {P Q : Prop} (h : P ∧ Q) : Q ∧ P := by
  rcases h with ⟨h_0, h_1⟩
  exact ⟨h_1, h_0⟩
```

## Marker-only fallback

For files that should not import the bridge module, use a comment marker:

```lean
example {α : Type} {x y : α} (h : y = x) : x = y := by
  -- ALC_TRACE
  sorry
```

`python -m alc solve file.lean` temporarily injects `trace_state`, captures Lean's JSON diagnostic, then patches the original source.

## Trust boundary

ALC is outside the trust base. It proposes, patches, and tests. A candidate is selected only when Lean accepts the patched candidate file. The generated proof remains Lean code and can be independently rechecked with:

```bash
lean generated_or_example_file.lean
```

## Current limitation

The implemented v5 command is a file-level integration, not a persistent editor/LSP extension. It gives us a real experimental loop suitable for benchmarks and the JAR paper: marked Lean holes go in; Lean-verified patched files come out.
