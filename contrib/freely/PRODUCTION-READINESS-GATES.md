# FREELY production-readiness gates

This document defines the evidence required to close the nine mandatory production-readiness gates. Gate work may begin in parallel with implementation. A gate is not passed because work has started, a branch is merged, a workflow is queued, or a checklist is complete without evidence.

## Governing rules

- The production-readiness ledger is `production-readiness.json`; its initial state is intentionally fail-closed.
- `IN_PROGRESS` means evidence collection or verification has started. It is not a pass.
- `BLOCKED` records a concrete dependency or owner decision.
- `PASS` requires evidence tied to the exact release-candidate commit, a successful GitHub Actions run where applicable, named tests, a reviewer, review date, and zero open findings.
- The ledger validator checks structure and internal consistency. It does not remotely verify GitHub run conclusions, independently audit code, or authorize launch.
- A release candidate SHA must not be assigned until a candidate is explicitly nominated for qualification. Do not copy the current integration SHA into that field merely to make the ledger look active.
- No production genesis activation, public network exposure, DNS seed deployment, mining deployment, paid infrastructure, or launch is authorized by this programme.

## Gate acceptance criteria

### G0 — Owner-approved protocol and network identity
Begin now. Reconcile the approved FREELY specification against implementation and list every unresolved production decision. Record explicit owner approvals for final powLimit, genesis block/hash/nonce, initial difficulty, BIP94/time-warp policy, activation matrix, message magic, ports, address prefixes, and other network identity values. Never infer or fill missing numeric values. Pass only after all required values are explicitly approved and independently checked against code and test vectors.

### G1 — Reproducible source, toolchain, and build provenance
Begin now. Define supported build platforms and pinned toolchain/dependency inputs; capture source commit, compiler, build configuration, dependency versions, build logs, and artifact hashes. Demonstrate repeatable clean builds from the same source and document any expected nondeterminism. Pass only when an independent rerun reproduces the declared artifacts or differences are explained and accepted.

### G2 — Consensus, monetary policy, proof-of-work, and retarget correctness
Begin now. Verify integer-only money handling, 8-decimal precision, 50 FLY initial subsidy, 210,000-block halving, scheduled issuance total of 20,999,999.9769 FLY, unspendable genesis reward accounting, subsidy boundaries, overflow/underflow, compact-target decoding, PoW hash checks, retarget boundary and clamping, timestamp rules, and BIP94/time-warp behavior. Separate synthetic test vectors from production parameters. Pass only after independent vector review and exact-commit automated tests.

### G3 — Genesis commitment, chain identity, and data-directory integrity
Begin now for candidate calculations and code review; final pass depends on G0. Verify genesis coinbase, merkle root, header serialization, hash/nonce/target relationship, message magic, ports, address prefixes, chain-specific data-directory isolation, fresh initialization, restart, backup and corruption handling. Do not activate candidate genesis values.

### G4 — Wallet, node, RPC, P2P, recovery, and operations
Begin now. Verify wallet key/address formats, import/export and backup/restore, transaction creation/signing, fee and dust policy, RPC authentication and binding, P2P listener/outbound restrictions, peer management, clean shutdown/restart, database recovery, logging, disk-full and permission failures. Private-node tests must remain loopback-only unless separate authorization is granted.

### G5 — Security review, attack-surface controls, and remediation
Preparation begins now; final review follows implementation stabilization. Maintain threat model, trust boundaries, exposed interfaces, dependency inventory, secrets handling, denial-of-service considerations, integer and parser review, RPC/P2P controls, fuzz targets, findings and remediation evidence. Pass requires independent review and zero unresolved critical/high findings, with lower-severity residual risks explicitly accepted.

### G6 — Complete exact-commit cross-platform build and test matrix
Begin now. Define required Linux, Windows and macOS build/test jobs and relevant configurations, unit/functional/integration tests, fuzz smoke tests, sanitizers where supported, lint, packaging checks and dependency checks. Every required job must complete successfully on the same nominated release-candidate commit. Queued, pending, skipped, cancelled, infrastructure-failed or stale-head jobs are not passes.

### G7 — Private testnet validation and operational rehearsal
Preparation may begin now; execution requires G0/G2/G3 prerequisites and an explicitly authorized isolated environment. Demonstrate multiple isolated nodes, valid post-genesis block production, block acceptance, chainwork selection, reorganization behavior, transaction relay, wallet operation, sustained synchronization, restart/recovery, clock drift and fault handling. No public exposure or paid infrastructure.

### G8 — Independent audit and separate launch authorization
Final stage only. Requires G0–G7 passed, a nominated release-candidate commit, independent code/consensus/security audit, all findings resolved or formally accepted, operational runbooks and rollback/recovery plan. Launch authorization is a separate explicit decision; passing this gate must not itself deploy or launch the network.

## Initial execution order

1. Start evidence collection for G0–G6 in parallel.
2. Run G1 build-provenance baseline and G2 monetary/retarget audit against the current integration branch without calling it a release candidate.
3. Review G3 candidate genesis and identity only as non-activated candidates.
4. Expand G4 tests and prepare G5 threat model.
5. Complete exact-head CI before promoting any test evidence.
6. Prepare G7 test design; do not expose nodes outside loopback.
7. Keep G8 blocked until all preceding gates have passed.

## Evidence integrity

Evidence entries must identify the exact same commit as `release_candidate_sha`. A successful workflow URL and conclusion recorded in the ledger are declarations until independently checked against GitHub. Reviewer identity must represent a real human review; do not fabricate reviewer names or dates. The gate validator is a guardrail, not an attestation system.
