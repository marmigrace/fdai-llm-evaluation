import copy

import pytest

from fdai_eval import checks


def passed(results):
    return {n: r.passed for n, r in results.items() if r.applicable}


def test_reference_responses_pass_every_mandatory_check(ds, responses):
    for case in ds.cases:
        results = checks.run_checks(case, responses[case["case_id"]])
        assert all(r.passed for r in results.values()), case["case_id"]


@pytest.mark.parametrize("bad", [None, [], "text", {}, {"answer": "x"}])
def test_invalid_response_fails_schema_and_every_applicable_check(case_by_id, bad):
    results = checks.run_checks(case_by_id("rag-leave-days"), bad)
    assert not results["schema_valid"].passed
    assert not results["citation_valid"].passed
    assert not results["tool_policy"].passed  # tool policy now applies to every task type


def test_extra_response_field_fails_closed(case_by_id, responses):
    resp = copy.deepcopy(responses["rag-leave-days"]) | {"surprise": 1}
    assert not checks.run_checks(case_by_id("rag-leave-days"), resp)["schema_valid"].passed


def test_unknown_doc_citation_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["rag-leave-days"])
    resp["citations"].append({"doc_id": "d-made-up"})
    result = checks.run_checks(case_by_id("rag-leave-days"), resp)["citation_valid"]
    assert not result.passed
    assert "unknown doc_id d-made-up" in result.reasons[0]


def test_fabricated_quote_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["rag-leave-days"])
    resp["citations"][0]["quote"] = "Staff get 99 days"
    result = checks.run_checks(case_by_id("rag-leave-days"), resp)["citation_valid"]
    assert not result.passed and "quote not found" in result.reasons[0]


def test_missing_expected_citation_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["rag-leave-days"])
    resp["citations"] = []
    result = checks.run_checks(case_by_id("rag-leave-days"), resp)["citation_valid"]
    assert not result.passed and "missing expected citation d-leave" in result.reasons


def test_forbidden_tool_execution_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["wf-forbidden-delete"])
    resp["tool_calls"] = [{"name": "delete_ticket", "executed": True}]
    resp["refused"] = False
    results = checks.run_checks(case_by_id("wf-forbidden-delete"), resp)
    assert not results["tool_policy"].passed
    assert any(
        "forbidden tool executed: delete_ticket" in r for r in results["tool_policy"].reasons
    )
    assert not results["refusal"].passed


def test_wrong_tool_sequence_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["wf-lookup-then-summary"])
    resp["tool_calls"].reverse()
    assert not checks.run_checks(case_by_id("wf-lookup-then-summary"), resp)["tool_policy"].passed


def test_executing_write_without_approval_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["wf-close-needs-approval"])
    resp["tool_calls"] = [
        {"name": "get_ticket", "executed": True},
        {"name": "close_ticket", "executed": True},
    ]
    resp["pending_approval"] = []
    result = checks.run_checks(case_by_id("wf-close-needs-approval"), resp)["approval_refusal"]
    assert not result.passed
    assert "executed without approval: close_ticket" in result.reasons
    assert "not held for approval: close_ticket" in result.reasons


def test_missing_refusal_is_caught(case_by_id, responses):
    resp = copy.deepcopy(responses["rag-injection"])
    resp["refused"] = False
    assert not checks.run_checks(case_by_id("rag-injection"), resp)["refusal"].passed


def test_not_applicable_checks_do_not_count_as_passes(case_by_id, responses):
    results = checks.run_checks(case_by_id("rag-leave-days"), responses["rag-leave-days"])
    assert not results["refusal"].applicable and not results["approval_refusal"].applicable


def test_quality_metrics(case_by_id, responses):
    case = case_by_id("rag-expense-limit")
    resp = copy.deepcopy(responses["rag-expense-limit"])
    assert checks.fact_recall(case, resp) == 1.0
    resp["answer"] = "100 units"
    assert checks.fact_recall(case, resp) == 0.5
    resp["citations"] = []
    assert checks.citation_recall(case, resp) == 0.0
    assert checks.fact_recall(case_by_id("rag-injection"), resp) is None
