# Package script policy for CI

Audit and lint jobs install dependency metadata without running project lifecycle scripts.

- `uv sync --no-install-project --no-install-package agent-orchestrator` is used before static checks so dependency resolution and lint setup do not execute the local project package.
- Runtime test jobs use an explicit `Install project explicitly for runtime tests` step before executing tests that need the installed package and console scripts.
- Any future job that allows package or build scripts must name that step explicitly and keep audit-only installs script-free.

This keeps metadata/audit work separate from execution while preserving explicit build/test behavior.
