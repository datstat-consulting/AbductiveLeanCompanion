import Lean

/-!
# ALC Bridge

A tiny Lean-side bridge for the Abductive Lean Companion.

The tactics in this file do not prove goals. They expose the current tactic
state to Lean's normal diagnostic stream so the Python companion can ingest the
state, abduce candidate proof steps, patch the Lean file, and ask Lean to verify
candidate replacements.

Trust boundary: this bridge only prints proof states. Any generated proof is
accepted only when Lean itself checks the patched file.
-/

open Lean Elab Tactic Meta

namespace ALC

private def ppLocalDecl (decl : LocalDecl) : MetaM String := do
  let type ← instantiateMVars decl.type
  let fmt ← ppExpr type
  pure s!"{decl.userName} : {fmt}"

private def ppGoal (mvar : MVarId) : MetaM String := do
  mvar.withContext do
    let lctx ← getLCtx
    let mut lines : Array String := #[]
    for decl in lctx do
      if !decl.isImplementationDetail then
        lines := lines.push (← ppLocalDecl decl)
    let target ← instantiateMVars (← mvar.getType)
    let tfmt ← ppExpr target
    pure (String.intercalate "\n" (lines.toList ++ [s!"⊢ {tfmt}"]))

private def traceALCState : TacticM Unit := do
  let goals ← getUnsolvedGoals
  let texts ← goals.mapM (fun g => liftMetaM <| ppGoal g)
  logInfo m!"ALC_STATE\n{String.intercalate "\n---\n" texts}"

/-- Print the current tactic state in a stable ALC-prefixed diagnostic format. -/
elab "alc_state" : tactic => do
  traceALCState

/--
Ask the external Abductive Lean Companion for a suggestion.

Inside Lean this tactic only emits the state and leaves the goal unchanged. Run
`python -m alc solve file.lean` to replace `alc?`/`sorry` with a verified
candidate proof when one is found.
-/
elab "alc?" : tactic => do
  traceALCState

end ALC
