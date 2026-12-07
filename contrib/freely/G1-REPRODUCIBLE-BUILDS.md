# FREELY G1 — Reproducible build and provenance work plan

## Objective

Establish evidence that FREELY release artifacts can be rebuilt from an identified source commit with a declared, reviewable toolchain and dependency set. This plan does not assert that a reproducible FREELY release build has already succeeded.

## Existing foundation

The Bitcoin Core v32.1 source lineage includes `contrib/guix/guix-build` and the accompanying Guix build documentation. The upstream process expects a clean worktree, controlled build environment, declared host triples, and repeatable build inputs. FREELY must verify that this inherited process still works for the FREELY source tree and any FREELY-specific build changes.

## Required evidence

For every qualification attempt, record:

- Full repository name and exact 40-character source commit.
- Whether the source tree is clean; include submodule state and relevant generated files.
- Guix revision/profile and host environment identity.
- Build script revision and all non-default environment variables.
- Target platform triples and requested build products.
- Dependency source revisions and checksums as resolved by the build system.
- Build start/end timestamps, exit status, complete logs, and warnings.
- SHA-256 for each resulting artifact and the checksum manifest.
- Independent builder identity and environment description for each reproduction.
- Comparison result for every artifact: identical, expected platform-specific difference, unexplained difference, or not produced.

Do not place secrets, signing keys, credentials, or private infrastructure identifiers in public evidence.

## Execution procedure

1. Select a clean, explicitly nominated source commit. Until release qualification begins, use a clearly labelled engineering baseline, not a release candidate.
2. Review `contrib/guix/README.md`, `contrib/guix/guix-build`, and the security model before running the build.
3. Pin and record the Guix environment and required platform SDK inputs. Do not silently use moving tags or unrecorded local patches.
4. Run the upstream Guix build process in an isolated, clean environment. Capture complete logs and artifact hashes.
5. Repeat from a separately provisioned clean environment using the identical source commit and declared inputs.
6. Compare outputs byte-for-byte. Investigate every mismatch; do not normalize or suppress unexplained differences.
7. Have a second reviewer inspect provenance, build logs, and the comparison.
8. Store evidence references against the exact source SHA. Re-run if the source commit or build inputs change.

## Pass criteria

G1 may be marked PASS only when two independent clean builds of the same nominated release-candidate commit produce the expected identical artifacts for the declared supported targets, all inputs and outputs are recorded, unexplained differences are zero, and an independent reviewer has accepted the evidence.

A successful ordinary CI compile is useful build evidence but is not by itself proof of reproducibility. A checksum without a trusted source/build provenance chain is not sufficient.

## Current limitations

- No FREELY release-candidate SHA has been nominated.
- No independent clean-room FREELY Guix reproduction has been recorded in this work plan.
- No build artifacts or checksum claims are asserted here.
- macOS SDK and other platform-specific external inputs must be pinned and documented before their respective targets can pass.
