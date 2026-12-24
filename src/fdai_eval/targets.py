"""Target adapter boundary. The core knows only this protocol, never a framework."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Protocol


class Target(Protocol):
    target_id: str
    version: str
    simulated: bool

    def run(self, case: dict[str, Any], attempt: int) -> Any:
        """Return a TargetResponse (schemas/response-1.0.json); do not raise on bad output."""
        ...


class ReplayTarget:
    """Deterministic local stub: replays recorded responses by case_id (not a model).

    A case with no recorded response gets ``None``, which fails the schema check (fail closed).
    """

    simulated = True

    def __init__(self, path: Path, target_id: str = "replay", version: str = "1") -> None:
        self.target_id = target_id
        self.version = version
        self._responses: dict[str, Any] = {}
        self.responses_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        for line in path.read_text("utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                self._responses[record["case_id"]] = record["response"]

    def run(self, case: dict[str, Any], attempt: int) -> Any:
        return self._responses.get(case["case_id"])
