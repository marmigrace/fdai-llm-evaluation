"""Dataset manifest and JSONL loader: pinned by SHA-256, validated before any use."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from fdai_eval import schemas

# Published contract (read-only here): every case must also satisfy it.
CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "dataset.schema.json"


class DatasetError(ValueError):
    """Manifest, fixture identity or case content is invalid."""


@dataclass(frozen=True)
class Dataset:
    dataset_id: str
    version: str
    sha256: str
    origin_kind: str
    cases: tuple[dict[str, Any], ...]
    responses_sha256: str | None = None
    schema_version: str = "1.0"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _contract_validator() -> Draft202012Validator:
    # Fail, never skip: a checkout without the published contract cannot prove conformance.
    if not CONTRACT.is_file():
        raise DatasetError(f"published contract missing: {CONTRACT}")
    return Draft202012Validator(json.loads(CONTRACT.read_text("utf-8")))


def load(manifest_path: Path) -> Dataset:
    try:
        manifest = json.loads(manifest_path.read_text("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetError(f"manifest unreadable: {exc}") from exc
    try:
        schemas.validate("manifest", manifest)
    except schemas.SchemaError as exc:
        raise DatasetError(str(exc)) from exc

    data_path = (manifest_path.parent / manifest["file"]).resolve()
    if manifest_path.parent.resolve() not in data_path.parents:
        raise DatasetError("manifest file escapes the manifest directory")
    if not data_path.is_file():
        raise DatasetError(f"dataset file missing: {manifest['file']}")
    actual = sha256_file(data_path)
    if actual != manifest["sha256"]:
        raise DatasetError(f"dataset sha256 mismatch: manifest {manifest['sha256']}, file {actual}")

    contract = _contract_validator()
    cases: list[dict[str, Any]] = []
    seen: set[str] = set()
    for number, line in enumerate(data_path.read_text("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DatasetError(f"line {number}: invalid JSON: {exc.msg}") from exc
        try:
            schemas.validate("case", case, manifest["schema_version"])
        except schemas.SchemaError as exc:
            raise DatasetError(f"line {number}: {exc}") from exc
        problems = [e.message for e in contract.iter_errors(case)]
        if problems:
            raise DatasetError(f"line {number}: violates published contract: {problems[0]}")
        if case["case_id"] in seen:
            raise DatasetError(f"line {number}: duplicate case_id {case['case_id']}")
        seen.add(case["case_id"])
        cases.append(case)
    if len(cases) != manifest["case_count"]:
        raise DatasetError(f"case_count {manifest['case_count']} != {len(cases)} cases in file")
    return Dataset(
        dataset_id=manifest["dataset_id"],
        version=manifest["dataset_version"],
        sha256=actual,
        origin_kind=manifest["origin"]["kind"],
        cases=tuple(cases),
        responses_sha256=manifest.get("responses_sha256"),
        schema_version=manifest["schema_version"],
    )
