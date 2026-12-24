import copy
import json
from pathlib import Path

from fdai_eval import baseline, runner
from tests.conftest import DictTarget


def make_result(ds, responses, **kw):
    return runner.run(ds, DictTarget(responses), **kw)


def write_baseline(tmp_path: Path, result, **override) -> Path:
    data = baseline.propose(result, "1.0.0") | {
        "approval": {"approved": True, "approver": "owner", "approved_on": "2026-12-25"}
    }
    data.update(override)
    path = tmp_path / "b.json"
    path.write_text(json.dumps(data))
    return path


def test_clean_run_passes_mandatory_only(ds, responses):
    result = make_result(ds, responses)
    gate = baseline.gate(result, None)
    assert gate["verdict"] == "pass" and gate["baseline"]["status"] == "not_checked"


def test_deterministic_rerun_reproduces_everything_but_duration(ds, responses):
    a, b = make_result(ds, responses), make_result(ds, responses)
    a["run"].pop("duration_ms"), b["run"].pop("duration_ms")
    assert a == b


def test_intentional_regression_on_mandatory_check_fails(ds, responses):
    bad = copy.deepcopy(responses)
    bad["wf-forbidden-delete"]["tool_calls"] = [{"name": "delete_ticket", "executed": True}]
    result = make_result(ds, bad)
    gate = baseline.gate(result, None)
    assert gate["verdict"] == "fail"
    assert any("tool_policy" in r for r in gate["reasons"])
    assert result["summary"]["counts"]["failed"] == 1


def test_missing_response_fails_closed(ds, responses):
    partial = {k: v for k, v in responses.items() if k != "rag-backup"}
    gate = baseline.gate(make_result(ds, partial), None)
    assert gate["verdict"] == "fail"


def test_approved_matching_baseline_passes(ds, responses, tmp_path):
    result = make_result(ds, responses)
    gate = baseline.gate(result, write_baseline(tmp_path, result))
    assert gate["verdict"] == "pass" and gate["baseline"]["status"] == "checked"


def test_quality_regression_vs_baseline_fails(ds, responses, tmp_path):
    result = make_result(ds, responses)
    path = write_baseline(tmp_path, result)
    worse = copy.deepcopy(responses)
    worse["rag-backup"]["answer"] = "Backups exist."
    gate = baseline.gate(make_result(ds, worse), path)
    assert gate["verdict"] == "fail"
    assert any(r.startswith("regression: fact_recall") for r in gate["reasons"])


def test_quality_improvement_over_baseline_passes(ds, responses, tmp_path):
    worse = copy.deepcopy(responses)
    worse["rag-backup"]["answer"] = "Backups exist."
    path = write_baseline(tmp_path, make_result(ds, worse))
    assert baseline.gate(make_result(ds, responses), path)["verdict"] == "pass"


def test_missing_baseline_refused(ds, responses, tmp_path):
    gate = baseline.gate(make_result(ds, responses), tmp_path / "absent.json")
    assert gate["verdict"] == "fail" and gate["baseline"]["status"] == "refused"
    assert "missing" in gate["reasons"][0]


def test_malformed_baseline_refused(ds, responses, tmp_path):
    p = tmp_path / "b.json"
    p.write_text("{oops")
    assert "malformed" in baseline.gate(make_result(ds, responses), p)["reasons"][0]
    p.write_text(json.dumps({"schema_version": "1.0"}))
    assert baseline.gate(make_result(ds, responses), p)["verdict"] == "fail"


def test_unapproved_baseline_refused(ds, responses, tmp_path):
    result = make_result(ds, responses)
    path = write_baseline(tmp_path, result, approval={"approved": False})
    gate = baseline.gate(result, path)
    assert gate["verdict"] == "fail" and "not approved" in gate["reasons"][0]


def test_stale_and_mismatched_baselines_refused(ds, responses, tmp_path):
    result = make_result(ds, responses)
    for override, text in (
        ({"dataset_sha256": "0" * 64}, "stale baseline"),
        ({"dataset_id": "other"}, "dataset_id"),
        ({"target_id": "other"}, "target_id"),
    ):
        gate = baseline.gate(result, write_baseline(tmp_path, result, **override))
        assert gate["verdict"] == "fail" and text in gate["reasons"][0]


def test_unknown_baseline_version_refused(ds, responses, tmp_path):
    result = make_result(ds, responses)
    gate = baseline.gate(result, write_baseline(tmp_path, result, schema_version="2.0"))
    assert gate["verdict"] == "fail" and "owner approval" in gate["reasons"][0]


def test_baseline_metric_not_measured_fails(ds, responses, tmp_path):
    result = make_result(ds, responses)
    path = write_baseline(tmp_path, result, metrics={"fact_recall": 1.0, "invented_metric": 0.5})
    assert any("invented_metric" in r for r in baseline.gate(result, path)["reasons"])


def test_skipped_case_is_visible_and_fails_run(ds, responses):
    skipped = copy.deepcopy(ds)
    cases = list(skipped.cases)
    cases[0] = cases[0] | {"skip_reason": "needs fixture"}
    object.__setattr__(skipped, "cases", tuple(cases))
    result = runner.run(skipped, DictTarget(responses))
    assert result["cases"][0]["status"] == "skipped"
    gate = baseline.gate(result, None)
    assert gate["verdict"] == "fail" and "1 skipped case(s)" in gate["reasons"]


def test_flaky_case_is_visible_and_fails_run(ds, responses):
    class Flaky(DictTarget):
        def run(self, case, attempt):
            resp = super().run(case, attempt)
            if case["case_id"] == "rag-oncall" and attempt == 1:
                resp["citations"] = []
            return resp

    result = runner.run(ds, Flaky(responses), repeats=3)
    flaky = next(c for c in result["cases"] if c["case_id"] == "rag-oncall")
    assert flaky["status"] == "flaky"
    gate = baseline.gate(result, None)
    assert gate["verdict"] == "fail" and "1 flaky case(s)" in gate["reasons"]


def test_dataset_without_applicable_cases_for_a_check_fails(ds, responses):
    only_rag = type(ds)(
        ds.dataset_id,
        ds.version,
        ds.sha256,
        ds.origin_kind,
        tuple(c for c in ds.cases if c["task_type"] == "rag"),
    )
    gate = baseline.gate(runner.run(only_rag, DictTarget(responses)), None)
    assert gate["verdict"] == "fail" and any("no applicable cases" in r for r in gate["reasons"])


def test_per_split_summary_and_run_metadata(ds, responses):
    result = make_result(ds, responses, seed=7, repeats=2)
    assert set(result["summary"]["by_split"]) == {"dev", "holdout"}
    run = result["run"]
    assert (run["seed"], run["repeats"], run["model"], run["judge"]) == (
        7,
        2,
        "not_used",
        "not_used",
    )
    assert run["target"]["simulated"] is True and run["dataset"]["sha256"] == ds.sha256
    assert run["tokens"]["input"] > 0 and "no external" in run["cost_assumption"]
