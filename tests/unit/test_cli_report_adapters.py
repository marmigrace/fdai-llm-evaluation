import hashlib
import json
import shutil
import xml.etree.ElementTree as ET  # noqa: S405
from pathlib import Path

import pytest

from fdai_eval import adapters, baseline, cli, report, runner, schemas
from tests.conftest import FIXTURE, ROOT, DictTarget

M = str(FIXTURE / "manifest.json")
R = str(FIXTURE / "responses.reference.jsonl")


def unpinned_manifest(tmp_path, responses=None):
    """Copy of the fixture manifest re-pinned to `responses` (schema 1.1 requires a pin)."""
    d = tmp_path / "ds"
    shutil.copytree(FIXTURE, d)
    man = json.loads((d / "manifest.json").read_text())
    man.pop("responses_sha256")
    if responses is not None:
        man["responses_sha256"] = hashlib.sha256(Path(responses).read_bytes()).hexdigest()
    (d / "manifest.json").write_text(json.dumps(man))
    return str(d / "manifest.json")


def run_cli(*args):
    return cli.main(list(args))


def test_validate_dataset_ok(capsys):
    assert run_cli("validate-dataset", M) == 0
    assert "15 cases" in capsys.readouterr().out


def test_run_mandatory_only_writes_all_reports(tmp_path, capsys):
    assert (
        run_cli(
            "run", "--manifest", M, "--responses", R, "--mandatory-only", "--out", str(tmp_path)
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "VERDICT: PASS" in out and "Baseline: not_checked" in out and "SIMULATED" in out
    schemas.validate("result", json.loads((tmp_path / "results.json").read_text()))
    suite = ET.parse(tmp_path / "junit.xml").getroot()
    assert suite.get("tests") == "15" and suite.get("failures") == "0"
    assert (tmp_path / "report.txt").read_text() == out


def test_run_without_baseline_flag_is_usage_error(capsys):
    assert run_cli("run", "--manifest", M, "--responses", R) == 2


def test_run_with_missing_baseline_exits_nonzero(tmp_path):
    code = run_cli(
        "run",
        "--manifest",
        M,
        "--responses",
        R,
        "--baseline",
        str(tmp_path / "x.json"),
        "--out",
        str(tmp_path),
    )
    assert code == 1


def test_committed_proposed_baseline_is_refused_until_approved(tmp_path, capsys):
    code = run_cli(
        "run",
        "--manifest",
        M,
        "--responses",
        R,
        "--baseline",
        str(ROOT / "baselines" / "synthetic-fixture.baseline.json"),
        "--out",
        str(tmp_path),
    )
    assert code == 1 and "not approved" in capsys.readouterr().out


def test_regression_returns_nonzero_and_junit_failure(tmp_path):
    lines = [json.loads(x) for x in open(R)]
    for rec in lines:
        if rec["case_id"] == "rag-leave-days":
            rec["response"]["citations"] = [{"doc_id": "d-fake"}]
    bad = tmp_path / "bad.jsonl"
    bad.write_text("".join(json.dumps(x) + "\n" for x in lines))
    out = tmp_path / "o"
    assert (
        run_cli(
            "run",
            "--manifest",
            unpinned_manifest(tmp_path, bad),
            "--responses",
            str(bad),
            "--mandatory-only",
            "--out",
            str(out),
        )
        == 1
    )
    suite = ET.parse(out / "junit.xml").getroot()
    assert int(suite.get("failures")) == 2  # the case and the run gate
    assert "unsupported citation" in (out / "report.txt").read_text()


def test_invalid_dataset_exit_code_2(tmp_path, capsys):
    assert run_cli("validate-dataset", str(tmp_path / "none.json")) == 2
    assert "error:" in capsys.readouterr().err


def test_baseline_propose_writes_unapproved_and_refuses_failing_run(tmp_path, capsys):
    out = tmp_path / "b.json"
    assert (
        run_cli(
            "baseline-propose",
            "--manifest",
            M,
            "--responses",
            R,
            "--version",
            "v",
            "--output",
            str(out),
        )
        == 0
    )
    assert baseline.load(out)["approval"]["approved"] is False
    empty = tmp_path / "empty.jsonl"
    empty.write_text("")
    assert (
        run_cli(
            "baseline-propose",
            "--manifest",
            unpinned_manifest(tmp_path, empty),
            "--responses",
            str(empty),
            "--version",
            "v",
            "--output",
            str(tmp_path / "n.json"),
        )
        == 1
    )
    assert not (tmp_path / "n.json").exists()


def test_read_result_reads_stored_v1_example(capsys):
    assert run_cli("read-result", str(ROOT / "examples" / "result-1.0.json")) == 0
    assert "VERDICT" in capsys.readouterr().out


def test_read_result_unknown_version_refused(tmp_path, capsys):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"schema_version": "2.0"}))
    assert run_cli("read-result", str(p)) == 2


def test_advisory_scorer_never_changes_verdict(ds, responses):
    result = runner.run(ds, DictTarget(responses))
    result["gate"] = baseline.gate(result, None)

    class Judge:
        name = "fake-judge"

        def score(self, case, response):
            return {"groundedness": 0.0}

    adapters.add_advisory(result, Judge(), list(ds.cases), responses)
    assert result["gate"]["verdict"] == "pass"
    assert result["advisory"]["fake-judge"]["kind"] == "judge_or_advisory"
    assert "groundedness" not in json.dumps(result["summary"])


def test_otel_adapter_emits_status_only_attributes(ds, responses):
    spans = []

    class Span:
        def __init__(self):
            self.attrs = {}

        def set_attribute(self, k, v):
            self.attrs[k] = v

        def __enter__(self):
            spans.append(self)
            return self

        def __exit__(self, *a):
            return False

    class Tracer:
        def start_as_current_span(self, name):
            return Span()

    result = runner.run(ds, DictTarget(responses))
    assert adapters.emit_otel_spans(result, Tracer()) == 15
    assert set(spans[0].attrs) == {"case.id", "case.status", "case.split"}


def test_duckdb_adapter_roundtrip(ds, responses, tmp_path):
    duckdb = pytest.importorskip("duckdb")
    result = runner.run(ds, DictTarget(responses))
    path = str(tmp_path / "r.duckdb")
    assert adapters.export_duckdb(result, path) == 15
    con = duckdb.connect(path)
    assert con.execute("select count(*) from case_results where status = 'passed'").fetchone() == (
        15,
    )


def test_report_text_shows_failure_reasons(ds, responses):
    bad = {**responses, "rag-backup": None}
    result = runner.run(ds, DictTarget(bad))
    assert "[failed] rag-backup" in report.to_text(result)


def test_check_script_fails_when_a_required_tool_is_missing(monkeypatch, capsys):
    import importlib.util
    import shutil

    spec = importlib.util.spec_from_file_location("check_script", ROOT / "scripts" / "check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    assert module.main() == 1
    assert "not installed but pyproject.toml exists" in capsys.readouterr().out
