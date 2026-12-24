import copy
import json
from pathlib import Path
from typing import Any

import pytest

from fdai_eval import dataset

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "datasets" / "synthetic"


@pytest.fixture
def ds() -> dataset.Dataset:
    return dataset.load(FIXTURE / "manifest.json")


@pytest.fixture
def responses() -> dict[str, Any]:
    lines = (FIXTURE / "responses.reference.jsonl").read_text("utf-8").splitlines()
    return {r["case_id"]: r["response"] for r in map(json.loads, lines)}


@pytest.fixture
def case_by_id(ds: dataset.Dataset):
    def get(case_id: str) -> dict[str, Any]:
        return copy.deepcopy(next(c for c in ds.cases if c["case_id"] == case_id))

    return get


class DictTarget:
    """Test double: serves responses from a dict, optionally per attempt."""

    simulated = True

    def __init__(self, responses: dict[str, Any], target_id: str = "replay") -> None:
        self.target_id = target_id
        self.version = "1"
        self.responses = responses

    def run(self, case: dict[str, Any], attempt: int) -> Any:
        return copy.deepcopy(self.responses.get(case["case_id"]))
