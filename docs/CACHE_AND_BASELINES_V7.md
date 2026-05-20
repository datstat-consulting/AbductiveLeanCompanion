# Cache recovery and baseline execution in v7

The v7 pass corrected the earlier cache handling mistake. The uploaded Lean 4.29.1 archive and the uploaded project cache were sufficient for core Lean and Aesop experiments once the missing library files were selectively extracted and the environment was configured.

## Local environment

Use:

```bash
source scripts/lean_env.sh
export LEAN_PATH=$(pwd)/generated/olean:$(pwd)/lean:$LEAN_PATH
```

Then check:

```bash
./scripts/check_lean_cache.sh
```

Observed output:

```text
Lean: Lean (version 4.29.1, x86_64-unknown-linux-gnu, commit f72c35b3f637c8c6571d353742168ab66cc22c00, Release)
Aesop smoke test: OK
```

## What was actually executed

- Lean manual baseline on core examples.
- Aesop baseline on core examples.
- ALC in-process symbolic suggestion timing.
- ALC full solve-and-verify loop on core examples.
- Isabelle runner generation, but no Isabelle runtime measurement because Isabelle is not installed in this container.

The timing report is in `generated/timing_v7/timing_report_v7.md`.
