import json
import shutil
from pathlib import Path

import pytest

from fdai_eval import dataset, schemas
from tests.conftest import FIXTURE


def copy_fixture(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURE, tmp_path / "d")
    return tmp_path / "d"


def rewrite(d: Path, mutate) -> None:
    lines = [json.loads(x) for x in (d / "cases.jsonl").read_text().splitlines()]
    mutate(lines)
    data = "".join(json.dumps(x, sort_keys=True) + "\n" for x in lines)
    (d / "cases.jsonl").write_text(data)
    man = json.loads((d / "manifest.json").read_text())
    man["sha256"] = dataset.hashlib.sha256(data.encode()).hexdigest()
    man["case_count"] = len(lines)
    (d / "manifest.json").write_text(json.dumps(man))


def test_fixture_has_required_mix_and_holdout(ds):
    kinds = [c["task_type"] for c in ds.cases]
    assert kinds.count("rag") == 10 and kinds.count("workflow") == 5
    assert {c["split"] for c in ds.cases} == {"dev", "holdout"}
    assert sum(c["split"] == "holdout" for c in ds.cases) >= 3


def test_tampered_dataset_is_refused_by_sha(tmp_path):
    d = copy_fixture(tmp_path)
    (d / "cases.jsonl").write_text((d / "cases.jsonl").read_text() + "\n ")
    with pytest.raises(dataset.DatasetError, match="sha256 mismatch"):
        dataset.load(d / "manifest.json")


def test_missing_dataset_file(tmp_path):
    d = copy_fixture(tmp_path)
    (d / "cases.jsonl").unlink()
    with pytest.raises(dataset.DatasetError, match="missing"):
        dataset.load(d / "manifest.json")


def test_missing_manifest(tmp_path):
    with pytest.raises(dataset.DatasetError, match="unreadable"):
        dataset.load(tmp_path / "nope.json")


def test_manifest_path_traversal_refused(tmp_path):
    d = copy_fixture(tmp_path)
    (tmp_path / "outside.jsonl").write_text("x")
    man = json.loads((d / "manifest.json").read_text())
    man["file"] = "../outside.jsonl"
    (d / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(dataset.DatasetError, match="escapes"):
        dataset.load(d / "manifest.json")


def test_invalid_case_refused(tmp_path):
    d = copy_fixture(tmp_path)
    rewrite(d, lambda cs: cs[0].pop("expected"))
    with pytest.raises(dataset.DatasetError, match="line 1"):
        dataset.load(d / "manifest.json")


def test_rag_case_without_corpus_refused(tmp_path):
    d = copy_fixture(tmp_path)
    rewrite(d, lambda cs: cs[0]["input"].pop("corpus"))
    with pytest.raises(dataset.DatasetError, match="corpus"):
        dataset.load(d / "manifest.json")


def test_duplicate_case_id_refused(tmp_path):
    d = copy_fixture(tmp_path)
    rewrite(d, lambda cs: cs[1].update(case_id=cs[0]["case_id"]))
    with pytest.raises(dataset.DatasetError, match="duplicate"):
        dataset.load(d / "manifest.json")


def test_case_count_mismatch_refused(tmp_path):
    d = copy_fixture(tmp_path)
    man = json.loads((d / "manifest.json").read_text())
    man["case_count"] = 99
    (d / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(dataset.DatasetError, match="case_count"):
        dataset.load(d / "manifest.json")


def test_invalid_json_line_refused(tmp_path):
    d = copy_fixture(tmp_path)
    data = "{not json\n"
    (d / "cases.jsonl").write_text(data)
    man = json.loads((d / "manifest.json").read_text())
    man["sha256"] = dataset.hashlib.sha256(data.encode()).hexdigest()
    (d / "manifest.json").write_text(json.dumps(man))
    with pytest.raises(dataset.DatasetError, match="invalid JSON"):
        dataset.load(d / "manifest.json")


def test_unknown_schema_version_refused_with_owner_note():
    with pytest.raises(schemas.SchemaError, match="needs owner approval"):
        schemas.validate("result", {"schema_version": "2.0"})


@pytest.mark.parametrize("bad", [None, 1.0, "1", "1.1"])
def test_unsupported_version_values_refused(bad):
    with pytest.raises(schemas.SchemaError, match="unsupported schema_version"):
        schemas.check_version("baseline", bad)


def test_stored_v1_result_stays_readable():
    example = json.loads((FIXTURE.parents[1] / "examples" / "result-1.0.json").read_text())
    schemas.validate("result", example)


def test_additive_field_keeps_old_result_readable():
    example = json.loads((FIXTURE.parents[1] / "examples" / "result-1.0.json").read_text())
    example["new_optional_field"] = {"added": "in a minor version"}
    schemas.validate("result", example)


def test_malformed_result_refused():
    with pytest.raises(schemas.SchemaError):
        schemas.validate("result", {"schema_version": "1.0", "run": {}})


def test_contract_still_accepts_cases(ds):
    contract = json.loads(dataset.CONTRACT.read_text())
    assert contract["title"] == "EvaluationCase"
