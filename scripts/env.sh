#!/usr/bin/env bash
#
# Development environment for a triton-riscv source checkout. Source it, do not
# execute it:
#
#   source scripts/env.sh
#
# Export any of the values below beforehand to override them.

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo "Source this script instead of executing it: source scripts/env.sh" >&2
  exit 1
fi

_TRITON_RISCV_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# The LLVM build scripts/setup.sh downloads, which the Triton build links against.
export LLVM_SYSPATH="${LLVM_SYSPATH:-${_TRITON_RISCV_DIR}/.cache/llvm}"

# Build time
# ---------------------------------------------------------------------------

# Only when build.sh has built it, so a fresh checkout does not shadow the packaged copy.
amd_codegen="${_TRITON_RISCV_DIR}/triton/third_party/amd/backend/lib/libtriton_amd_codegen.so"
if [ -f "${amd_codegen}" ]; then
    export TRITON_AMD_CODEGEN_PATH="${amd_codegen}"
fi
unset amd_codegen

# Both toolchains are found on PATH, the same way an installed wheel finds them.
export PATH="${LLVM_SYSPATH}/bin:${_TRITON_RISCV_DIR}/.cache/buddy/bin:${PATH}"
# Keep the repository's own triton/ checkout from shadowing the installed one.
export PYTHONSAFEPATH=1

# Migrate this project's former selector when sourcing an existing development
# environment. A separately installed triton_shared plugin owns its own name.
if [[ ${TRITON_DEFAULT_BACKEND:-} == triton_shared ]] && python3 -c '
import os
import sys

if os.environ.get("TRITON_BACKENDS_IN_TREE") == "1":
    from importlib.machinery import PathFinder
    from importlib.util import find_spec
    from pathlib import Path

    # Looking up a dotted name with find_spec would import its parent.
    triton = find_spec("triton")
    paths = triton.submodule_search_locations if triton else None
    package = PathFinder.find_spec("triton.backends", paths) if paths else None
    if not package or not package.origin:
        sys.exit(1)
    root = Path(package.origin).parent
    migrate = (root / "riscv").is_dir() and not (root / "triton_shared").is_dir()
else:
    if sys.version_info >= (3, 10):
        from importlib.metadata import entry_points
    else:
        from importlib_metadata import entry_points

    names = {ep.name for ep in entry_points(group="triton.backends")}
    migrate = "riscv" in names and "triton_shared" not in names

sys.exit(not migrate)
'; then
  echo "TRITON_DEFAULT_BACKEND=triton_shared is deprecated for Triton-RISCV; using riscv." >&2
  export TRITON_DEFAULT_BACKEND=riscv
fi
