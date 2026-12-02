# CI portability notes

This patch keeps the Bitcoin Core v32.1 build policy intact while adapting the workflow to the current GitHub runner environment.

## CMake 4.5

CMake 4.5 adds the `non-target-directive` developer diagnostic for legacy directory-scoped CMake commands used by the pinned v32.1/secp256k1 source. The build scripts retain `-Werror=dev` and downgrade only `non-target-directive` from an error on CMake 4.5 or later. Other developer diagnostics remain fatal.

The compatibility flag is applied consistently to:
- POSIX CI container configuration (`ci/test/03_test_script.sh`)
- Windows native CI generation (`.github/ci-windows.py`)
- Per-commit ancestor replay (`.github/ci-test-each-commit-exec.py`)

The ancestor-replay workflow copies the PR-head helper into the runner temporary directory before replaying intermediate commits, so the compatibility flag is present throughout the replay.

## Windows checkout for the trailing-period repository name

The GitHub repository name ends with a period. The default `actions/checkout` directory name creates a nested Windows path whose final component also ends with a period, which Windows cannot address through ordinary Win32 paths.

The Windows native build and cross-built Windows test jobs now fetch the exact required ref into `$RUNNER_TEMP/freely-repo`, a path without the trailing period, and run repository scripts from that directory. The cross-built executable artifact is downloaded into the same path.

## Scope

These are build/test automation changes only. They do not modify consensus rules, chain parameters, genesis data, wallet behavior, networking behavior, production startup authorization or network identity.
