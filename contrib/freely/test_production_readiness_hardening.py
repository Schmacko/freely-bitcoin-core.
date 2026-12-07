import copy
import json
import unittest
from pathlib import Path

from check_production_readiness import validate


TEMPLATE = json.loads(Path(__file__).with_name("production-readiness.json").read_text(encoding="utf-8"))
CANDIDATE = "a" * 40


def valid_evidence():
    return {
        "commit_sha": CANDIDATE,
        "workflow_url": "https://github.com/example/repo/actions/runs/123",
        "workflow_conclusion": "success",
        "tests": ["unit_test_example"],
        "evidence_type": "unit",
        "reviewer": "independent reviewer",
        "reviewed_at": "2026-11-18",
        "open_findings": 0,
    }


def passing_gate(gate_id="G1"):
    data = copy.deepcopy(TEMPLATE)
    data["release_candidate_sha"] = CANDIDATE
    gate = next(item for item in data["gates"] if item["id"] == gate_id)
    gate["status"] = "PASS"
    gate["evidence"] = valid_evidence()
    if gate_id == "G0":
        gate["owner_approvals"] = True
    if gate_id == "G8":
        gate["independent_audit"] = True
        gate["launch_authorized"] = True
        gate["evidence"]["evidence_type"] = "independent_audit"
    return data


class ProductionReadinessHardeningTests(unittest.TestCase):
    def test_unhashable_gate_ids_and_statuses_are_reported(self):
        data = copy.deepcopy(TEMPLATE)
        data["gates"][0]["id"] = []
        data["gates"][1]["status"] = []
        errors = validate(data)
        self.assertTrue(any("each unique gate G0 through G8" in error for error in errors))
        self.assertTrue(any("invalid status" in error for error in errors))

    def test_unhashable_evidence_type_is_reported(self):
        data = passing_gate()
        data["gates"][1]["evidence"]["evidence_type"] = []
        errors = validate(data)
        self.assertTrue(any("recognized evidence_type" in error for error in errors))

    def test_boolean_schema_version_is_not_integer_one(self):
        data = copy.deepcopy(TEMPLATE)
        data["schema_version"] = True
        self.assertTrue(any("schema_version must be 1" in error for error in validate(data)))

    def test_float_schema_version_is_rejected(self):
        data = copy.deepcopy(TEMPLATE)
        data["schema_version"] = 1.0
        self.assertTrue(any("schema_version must be 1" in error for error in validate(data)))

    def test_boolean_open_findings_is_not_zero(self):
        data = passing_gate()
        data["gates"][1]["evidence"]["open_findings"] = False
        self.assertTrue(any("open_findings=0" in error for error in validate(data)))

    def test_malformed_https_authority_is_rejected_without_exception(self):
        data = passing_gate()
        data["gates"][1]["evidence"]["workflow_url"] = "https://[broken"
        self.assertTrue(any("canonical HTTPS GitHub Actions run URL" in error for error in validate(data)))

    def test_non_github_workflow_host_is_rejected(self):
        data = passing_gate()
        data["gates"][1]["evidence"]["workflow_url"] = "https://example.com/example/repo/actions/runs/123"
        self.assertTrue(any("canonical HTTPS GitHub Actions run URL" in error for error in validate(data)))

    def test_url_must_identify_a_github_actions_run(self):
        data = passing_gate()
        data["gates"][1]["evidence"]["workflow_url"] = "https://github.com/example/repo"
        self.assertTrue(any("canonical HTTPS GitHub Actions run URL" in error for error in validate(data)))

    def test_github_actions_run_url_rejects_query_and_fragment(self):
        for suffix in ("?redirect=1", "#step"):
            with self.subTest(suffix=suffix):
                data = passing_gate()
                data["gates"][1]["evidence"]["workflow_url"] += suffix
                self.assertTrue(any(
                    "canonical HTTPS GitHub Actions run URL" in error
                    for error in validate(data)
                ))

    def test_final_gate_requires_independent_audit_and_launch_authorization(self):
        data = passing_gate("G8")
        gate = next(item for item in data["gates"] if item["id"] == "G8")
        gate["launch_authorized"] = False
        self.assertTrue(any("launch_authorized=true" in error for error in validate(data)))


if __name__ == "__main__":
    unittest.main()
