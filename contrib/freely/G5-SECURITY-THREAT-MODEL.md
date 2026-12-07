# FREELY G5 — Security threat model and review plan

## Scope and status

This is an initial threat-model baseline for the FREELY Bitcoin Core v32.1-derived node. It is preparation for an independent security review, not a completed audit or a claim that the listed controls are sufficient.

The project is an independent SHA-256d proof-of-work UTXO chain. It must not inherit Bitcoin's network security or hashpower assumptions. The initial budget is zero; no paid security services or public infrastructure are authorized by this plan.

## Assets to protect

- Consensus validity: blocks, transactions, UTXO state, chainwork, subsidy and monetary accounting.
- Private keys, wallet seeds, descriptors, signing material and wallet backups.
- Node data directories, block index, chainstate and wallet database integrity.
- RPC credentials, local control interfaces and operator configuration.
- P2P peer state, address manager data and network identity.
- Build provenance, release artifacts, source integrity and CI credentials.
- Operator availability, recoverability and the ability to detect and respond to faults.

## Trust boundaries

1. Untrusted P2P peers and all peer-supplied messages.
2. RPC clients, including local processes and any explicitly configured remote client.
3. Wallet files, backups, imported keys, descriptors and transaction data.
4. Filesystem paths, permissions, disk capacity and data-directory contents.
5. Build dependencies, compiler/toolchain, CI runners and downloaded source archives.
6. Maintainer accounts, review permissions, GitHub Actions tokens and release signing process.
7. Host operating system, time source, entropy source and operator-supplied configuration.

## Threat register

| ID | Threat | Required controls and evidence |
|---|---|---|
| T01 | Invalid block or transaction accepted due to consensus divergence | Differential review of validation paths; boundary vectors; independent consensus test review; exact-head tests |
| T02 | Subsidy, fee, overflow or money-range defect | Integer-only arithmetic; maximum/range tests; halving and issuance vectors; serialization boundary tests |
| T03 | Invalid PoW target or retarget acceptance | Compact-target canonicality and range tests; hash target checks; retarget boundary and timestamp vectors |
| T04 | Peer-driven denial of service or parser/resource exhaustion | Message-size and allocation limits; timeout/peer controls; fuzzing; malformed-message functional tests |
| T05 | Malicious or unauthorized RPC access | Loopback-only default; explicit bind/allow rules; strong authentication; no secrets in logs; negative access tests |
| T06 | Private key or wallet backup disclosure | File permission review; encrypted backup guidance; secret-safe logging; restore tests; no key material in CI |
| T07 | Data-directory mix-up or corruption | Chain-specific path isolation; startup identity checks; backup/restore and corruption recovery tests |
| T08 | Compromised dependency or build artifact | Pinned sources and hashes; reproducible build work; provenance; independent artifact verification |
| T09 | CI token or maintainer account compromise | Least-privilege workflow permissions; protected branch/review policy; secret scanning; audit of workflow triggers |
| T10 | Unsafe network exposure during testing | Loopback-only private-node defaults; explicit opt-in controls; no public listeners, DNS seeds or deployment without approval |
| T11 | Time manipulation or timestamp edge cases | Clock assumptions documented; timestamp validation tests; private testnet fault injection |
| T12 | Unrecoverable operational failure | Tested backups, restore, restart, disk-full handling, clean shutdown and incident runbooks |

## Review checklist

### Consensus and cryptography
- Review all FREELY-specific consensus code and every call path that changes block/transaction validity.
- Verify integer arithmetic, bounds, serialization, hashing and target comparisons.
- Check genesis commitment, subsidy accounting, retarget and timestamp edge cases.
- Confirm that no candidate or placeholder production parameters can silently become active.

### P2P and RPC
- Enumerate listeners, outbound connections, bind defaults and peer-management paths.
- Verify private-node mode is restricted as designed and fails closed on invalid configuration.
- Test malformed, oversized, repeated and adversarial peer messages.
- Verify RPC authentication, authorization, binding, error handling and log redaction.

### Wallet and data
- Review key generation, entropy, storage, encryption, import/export, transaction signing and backups.
- Test restore into a clean environment and reject cross-chain wallet/address confusion.
- Review filesystem permissions, symlink/path handling, corruption and disk exhaustion.

### Build and supply chain
- Review dependency pins/checksums, build scripts, CI action versions, workflow permissions and artifact provenance.
- Confirm workflows do not expose secrets to untrusted pull-request code.
- Verify release artifact checksums and signing process independently.

### Operations
- Define monitoring signals, incident response, backup cadence, recovery objectives and rollback.
- Test safe shutdown, restart, resynchronization and recovery after partial writes.
- Ensure no operational guide implies that FREELY inherits Bitcoin network security.

## Severity and closure

- Critical: direct consensus compromise, unauthorized key disclosure, remote code execution, or unrestricted production network control. Must be fixed before any gate pass.
- High: exploitable remote denial of service, material wallet compromise, bypass of security boundaries, or supply-chain compromise. Must be fixed before any gate pass.
- Medium/Low: document, assign an owner, define mitigation and record explicit risk acceptance where appropriate.

Every finding must include a unique ID, affected commit, reproduction or evidence, impact, severity, remediation commit, regression test, and reviewer sign-off. Do not mark a finding closed solely because a patch exists.

## Independent review requirement

G5 requires a reviewer who did not author the relevant changes, a written report tied to an exact commit, findings and remediation tracking, and confirmation that no critical/high findings remain open. This document and automated CI do not substitute for that independent review.

## Current limitations

- This is a threat-model baseline, not a completed penetration test or code audit.
- No external reviewer has signed off.
- No public network deployment or external attack-surface testing is authorized.
