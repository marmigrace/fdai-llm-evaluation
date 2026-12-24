import json

from jsonschema import Draft202012Validator

from fdai_eval import dataset
from tests.conftest import FIXTURE


def test_published_contract_is_a_valid_schema_and_unchanged_in_shape():
    schema = json.loads(dataset.CONTRACT.read_text())
    Draft202012Validator.check_schema(schema)
    assert schema["required"] == [
        "case_id",
        "task_type",
        "input",
        "expected",
        "tags",
        "scoring_profile",
    ]


def test_every_fixture_case_satisfies_published_contract():
    validator = Draft202012Validator(json.loads(dataset.CONTRACT.read_text()))
    for line in (FIXTURE / "cases.jsonl").read_text().splitlines():
        assert not list(validator.iter_errors(json.loads(line)))


def test_consumer_example_runs_and_fails_closed_for_a_refuse_everything_app():
    import importlib.util

    from tests.conftest import ROOT

    spec = importlib.util.spec_from_file_location(
        "consumer_example", ROOT / "examples" / "consumer_example.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.main() == 1  # always-refusing app fails citation and tool checks
