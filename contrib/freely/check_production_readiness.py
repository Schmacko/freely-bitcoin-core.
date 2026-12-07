#!/usr/bin/env python3
# Copyright (c) 2026 The FREELY contributors
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Validate a FREELY release-evidence ledger without activating or deploying a network."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


_SHA256_RE = re.compile(r"^[0-9a-f]{40}$")
_GITHUB_RUN_PATH_RE = re.compile(r"^/[^/]+/[^/]+/actions/runs/[1-9][0-9]*/?$")
_REQUIRED_GATE_IDS = {f"G{i}" for i in range(9)}
_ALLOWED_STATUSES = {"NOT_STARTED", "IN_PROGRESS", "BLOCKED", "PASS"}
_ALLOWED_EVIDENCE_TYPES = {
    "unit",
    "integration",
    "build",
    "security",
    "manual",
    "independent_audit",
}


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_iso_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat() == value


def _is_github_actions_run_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return (
            parsed.scheme == "https"
            and parsed.hostname == "github.com"
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
            and _GITHUB_RUN_PATH_RE.fullmatch(parsed.path) is not None
        )
    except ValueError:
        return False


def _validate_evidence(
    gate_id: str,
    evidence: Any,
    release_candidate_sha: Any,
    errors: list[str],
) -> None:
    if not isinstance(evidence, dict):
        errors.append(f"{gate_id} PASS requires an evidence object")
        return

    commit_sha = evidence.get("commit_sha")
    if not isinstance(commit_sha, str) or not _SHA256_RE.fullmatch(commit_sha):
        errors.append(f"{gate_id} evidence requires a lowercase 40-character commit SHA")
    elif not isinstance(release_candidate_sha, str) or not _SHA256_RE.fullmatch(release_candidate_sha):
        errors.append(f"{gate_id} PASS requires a valid release_candidate_sha")
    elif commit_sha != release_candidate_sha:
        errors.append(f"{gate_id} evidence commit_sha must equal release_candidate_sha")

    if not _is_github_actions_run_url(evidence.get("workflow_url")):
        errors.append(f"{gate_id} evidence requires a canonical HTTPS GitHub Actions run URL")

    if evidence.get("workflow_conclusion") != "success":
        errors.append(f"{gate_id} requires workflow_conclusion=success")

    tests = evidence.get("tests")
    if not isinstance(tests, list) or not tests or not all(_nonempty_string(test) for test in tests):
        errors.append(f"{gate_id} evidence requires named tests")

    evidence_type = evidence.get("evidence_type")
    if not isinstance(evidence_type, str) or evidence_type not in _ALLOWED_EVIDENCE_TYPES:
        errors.append(f"{gate_id} evidence requires a recognized evidence_type")

    if not _nonempty_string(evidence.get("reviewer")):
        errors.append(f"{gate_id} evidence requires a named reviewer")

    if not _is_iso_date(evidence.get("reviewed_at")):
        errors.append(f"{gate_id} evidence requires reviewed_at as an ISO date (YYYY-MM-DD)")

    open_findings = evidence.get("open_findings")
    if isinstance(open_findings, bool) or not isinstance(open_findings, int) or open_findings != 0:
        errors.append(f"{gate_id} evidence requires open_findings=0")


def validate(data: Any) -> list[str]:
    """Validate ledger structure and evidence consistency; do not mutate or remotely verify claims."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["ledger must be a JSON object"]

    schema_version = data.get("schema_version")
    if type(schema_version) is not int or schema_version != 1:
        errors.append("schema_version must be 1")
    if data.get("project") != "FREELY":
        errors.append("project must be FREELY")

    release_candidate_sha = data.get("release_candidate_sha")
    if release_candidate_sha is not None and (
        not isinstance(release_candidate_sha, str)
        or not _SHA256_RE.fullmatch(release_candidate_sha)
    ):
        errors.append("release_candidate_sha must be null or a lowercase 40-character commit SHA")

    gates = data.get("gates")
    if not isinstance(gates, list):
        errors.append("gates must be a list")
        return errors

    gate_ids = [gate.get("id") for gate in gates if isinstance(gate, dict)]
    string_gate_ids = [gate_id for gate_id in gate_ids if isinstance(gate_id, str)]
    if (
        len(gate_ids) != len(_REQUIRED_GATE_IDS)
        or len(string_gate_ids) != len(gate_ids)
        or len(set(string_gate_ids)) != len(string_gate_ids)
        or set(string_gate_ids) != _REQUIRED_GATE_IDS
    ):
        errors.append("ledger requires each unique gate G0 through G8")

    for index, gate in enumerate(gates):
        if not isinstance(gate, dict):
            errors.append(f"gates[{index}] must be an object")
            continue

        gate_id = gate.get("id")
        if not isinstance(gate_id, str):
            continue

        status = gate.get("status")
        if not isinstance(status, str) or status not in _ALLOWED_STATUSES:
            errors.append(f"{gate_id} has invalid status; allowed values: {', '.join(sorted(_ALLOWED_STATUSES))}")
            continue

        if status != "PASS":
            continue

        _validate_evidence(gate_id, gate.get("evidence"), release_candidate_sha, errors)

        if gate_id == "G0" and gate.get("owner_approvals") is not True:
            errors.append("G0 PASS requires owner_approvals=true")

        if gate_id == "G8":
            if gate.get("independent_audit") is not True:
                errors.append("G8 PASS requires independent_audit=true")
            if gate.get("launch_authorized") is not True:
                errors.append("G8 PASS requires launch_authorized=true")
            evidence = gate.get("evidence")
            if isinstance(evidence, dict) and evidence.get("evidence_type") != "independent_audit":
                errors.append("G8 PASS requires evidence_type=independent_audit")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).with_name("production-readiness.json"),
        help="path to the release-evidence ledger (default: sibling production-readiness.json)",
    )
    args = parser.parse_args()

    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Invalid or unreadable evidence ledger: {exc}", file=sys.stderr)
        return 2

    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    gates = data["gates"]
    passed = sum(gate["status"] == "PASS" for gate in gates)
    print(f"Evidence ledger schema valid: {passed}/{len(gates)} gates marked PASS.")
    print("Workflow URLs and conclusions are declarations; this tool does not remotely verify GitHub runs.")
    if passed != len(gates):
        print("FREELY is NOT production-ready; outstanding gates remain.")
    else:
        print("All evidence entries are internally consistent. This validator does not authorize or launch production.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
