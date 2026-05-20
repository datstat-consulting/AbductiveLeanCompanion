#!/usr/bin/env bash
# Source this file before running Lean/Aesop benchmarks in this artifact bundle.
export LEAN_HOME=${LEAN_HOME:-/mnt/data/lean429/lean-4.29.1-linux}
export PATH="$LEAN_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$LEAN_HOME/lib/lean:$LEAN_HOME/lib:${LD_LIBRARY_PATH:-}"
export ALC_CACHE_ROOT=${ALC_CACHE_ROOT:-/mnt/data/myproj_cache/MyProject}
export LEAN_PATH="$ALC_CACHE_ROOT/.lake/packages/aesop/.lake/build/lib/lean:$ALC_CACHE_ROOT/.lake/packages/aesop:$ALC_CACHE_ROOT/.lake/packages/batteries/.lake/build/lib/lean:$ALC_CACHE_ROOT/.lake/packages/batteries:$LEAN_HOME/lib/lean:${LEAN_PATH:-}"
