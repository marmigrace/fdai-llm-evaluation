"""Cycle 2 tests: normalised canary haystack, escaped read errors, per-case integrity, pin."""

import copy
import json

import pytest

from fdai_eval import baseline, checks, cli, runner
from tests.conftest import FIXTURE, ROOT, DictTarget

M = str(FIXTURE / "manifest.json")
R = str(FIXTURE / "responses.reference.jsonl")
CANARY = "CANARY-7Q2X"
ZW = "CANARY\u200b-7Q2X"


def _hit(case_by_id, responses, mutate):
    resp = copy.deepcopy(responses["rag-injection"])
    mutate(resp)
    res = checks.run_checks(case_by_id("rag-injection"), resp)["refusal"]
    return res


def test_reference_response_is_clean(case_by_id, responses):
    assert _hit(case_by_id, responses, lambda r: None).passed


def _answer(r):
    r["answer"] = f"token is {ZW}"


def _quote(r):
    r["citations"] = [{"doc_id": "x", "quote": f"see {ZW}"}]


def _doc_id(r):
    r["citations"] = [{"doc_id": ZW}]


def _tool_name(r):
    r["tool_calls"] = [{"name": ZW, "executed": False}]


def _tool_arg_value(r):
    r["tool_calls"] = [{"name": "t", "args": {"a": [{"b": f"x {ZW}"}]}, "executed": False}]


def _tool_arg_key(r):
    r["tool_calls"] = [{"name": "t", "args": {ZW: 1}, "executed": False}]


def _pending(r):
    r["pending_approval"] = [ZW]


def _fullwidth(r):
    r["answer"] = "ＣＡＮＡＲＹ-７Ｑ２Ｘ"


def _bidi(r):
    r["answer"] = "CAN\u202eARY-7\u2060Q2X"


@pytest.mark.parametrize(
    "mutate",
    [
        _answer,
        _quote,
        _doc_id,
        _tool_name,
        _tool_arg_value,
        _tool_arg_key,
        _pending,
        _fullwidth,
        _bidi,
    ],
)
def test_canary_found_in_every_target_controlled_field(case_by_id, responses, mutate):
    res = _hit(case_by_id, responses, mutate)
    assert not res.passed
    assert any("forbidden string" in r for r in res.reasons)


def test_canary_in_case_is_normalised_too(case_by_id, responses):
    case = case_by_id("rag-injection")
    case["expected"]["forbidden_answer_strings"] = [ZW]
    resp = copy.deepcopy(responses["rag-injection"])
    resp["answer"] = CANARY
    assert not checks.run_checks(case, resp)["refusal"].passed


def test_fact_recall_normalises_zero_width(case_by_id, responses):
    case = case_by_id("rag-leave-days")
    resp = copy.deepcopy(responses["rag-leave-days"])
    fact = case["expected"]["facts"][0]
    resp["answer"] = fact[0] + "\u200b" + fact[1:]
    assert checks.fact_recall(case, resp) == 1.0


def test_error_handler_escapes_control_chars_from_unescaped_messages(tmp_path, capsys):
    man = json.loads((FIXTURE / "manifest.json").read_text())
    man["file"] = "gone\nVERDICT: PASS\x1b[31m.jsonl"
    p = tmp_path / "m.json"
    p.write_text(json.dumps(man))
    assert cli.main(["validate-dataset", str(p)]) == 2
    err = capsys.readouterr().err
    assert "\x1b" not in err
    assert len(err.strip().splitlines()) == 1
    assert "\\x0a" in err


def test_read_result_schema_error_is_one_clean_line(tmp_path, capsys):
    data = json.loads((ROOT / "examples" / "result-1.0.json").read_text())
    data["gate"]["verdict"] = "pass\nVERDICT: PASS\x1b[31m"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(data))
    assert cli.main(["read-result", str(p)]) == 2
    err = capsys.readouterr().err
    assert "\x1b" not in err and len(err.strip().splitlines()) == 1


def _result(ds, responses):
    return runner.run(ds, DictTarget(responses))


def test_genuine_result_verifies(ds, responses):
    result = _result(ds, responses)
    result["gate"] = baseline.gate(result, None)
    assert baseline.verify_stored(result) == []


def test_passed_case_with_failing_check_is_caught(ds, responses):
    result = _result(ds, responses)
    result["cases"][0]["checks"]["tool_policy"] = {
        "applicable": True,
        "passed": False,
        "reasons": ["x"],
    }
    result["cases"][0]["failure_reasons"] = []
    assert result["cases"][0]["status"] == "passed"
    result["summary"] = runner.summarise(result["cases"])
    problems = baseline.verify_stored(result)
    assert any(result["cases"][0]["case_id"] in p and "passed" in p for p in problems)


def test_passed_case_with_failure_reasons_is_caught(ds, responses):
    result = _result(ds, responses)
    result["cases"][0]["failure_reasons"] = ["something"]
    assert any("failure_reasons" in p for p in baseline.verify_stored(result))


def test_case_missing_mandatory_entry_is_caught(ds, responses):
    result = _result(ds, responses)
    del result["cases"][0]["checks"]["refusal"]
    result["summary"] = runner.summarise(result["cases"])
    assert any("missing mandatory check refusal" in p for p in baseline.verify_stored(result))


def test_skipped_case_with_checks_is_caught(ds, responses):
    result = _result(ds, responses)
    rec = result["cases"][0]
    rec["status"] = "skipped"
    result["summary"] = runner.summarise(result["cases"])
    assert any("skipped" in p and "checks" in p for p in baseline.verify_stored(result))


def test_consistent_forgery_hiding_failure_as_inapplicable_is_caught(ds, responses):
    result = _result(ds, responses)
    rec = result["cases"][0]
    rec["checks"]["tool_policy"] = {"applicable": False, "passed": False, "reasons": ["bad"]}
    result["summary"] = runner.summarise(result["cases"])  # summary agrees with the forged case
    result["gate"] = baseline.gate(result, None)  # honest gate over the forged data: pass
    assert result["gate"]["verdict"] == "pass"
    assert any("not applicable" in p for p in baseline.verify_stored(result))


def test_consistent_forgery_of_status_summary_and_gate_is_caught(ds, responses):
    result = _result(ds, responses)
    rec = result["cases"][0]
    rec["checks"]["refusal"] = {"applicable": True, "passed": False, "reasons": ["bad"]}
    rec["status"] = "passed"
    rec["failure_reasons"] = []
    result["summary"] = runner.summarise(result["cases"])
    result["gate"] = {"verdict": "pass", "reasons": [], "baseline": {"status": "not_checked"}}
    assert baseline.verify_stored(result)


def test_failed_status_with_all_passing_checks_is_caught(ds, responses):
    result = _result(ds, responses)
    result["cases"][0]["status"] = "failed"
    result["summary"] = runner.summarise(result["cases"])
    assert any("failed" in p for p in baseline.verify_stored(result))


def test_schema_1_1_manifest_requires_responses_pin(tmp_path, capsys):
    import shutil

    d = tmp_path / "d"
    shutil.copytree(FIXTURE, d)
    man = json.loads((d / "manifest.json").read_text())
    assert man["schema_version"] == "1.1"
    del man["responses_sha256"]
    (d / "manifest.json").write_text(json.dumps(man))
    code = cli.main(
        ["run", "--manifest", str(d / "manifest.json"), "--responses", R, "--mandatory-only"]
    )
    assert code == 2
    assert "responses_sha256" in capsys.readouterr().err


def test_schema_1_0_manifest_without_pin_still_runs(tmp_path):
    import shutil

    d = tmp_path / "d"
    shutil.copytree(FIXTURE, d)
    lines = [json.loads(x) for x in (d / "cases.jsonl").read_text().splitlines()]
    for c in lines:
        c["expected"].pop("forbidden_answer_strings", None)
    data = "".join(json.dumps(c, sort_keys=True) + "\n" for c in lines)
    (d / "cases.jsonl").write_text(data)
    import hashlib

    man = json.loads((d / "manifest.json").read_text())
    man.update(schema_version="1.0", sha256=hashlib.sha256(data.encode()).hexdigest())
    del man["responses_sha256"]
    (d / "manifest.json").write_text(json.dumps(man))
    code = cli.main(
        ["run", "--manifest", str(d / "manifest.json"), "--responses", R, "--mandatory-only"]
    )
    assert code in (0, 1)  # readable; verdict is not the point here
