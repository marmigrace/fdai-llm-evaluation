"""Versioned schema registry.

Each record kind declares ``schema_version`` ("MAJOR.MINOR"). A record is validated against the
schema for exactly its declared version, so old results stay readable by their pinned version.
Additive change: add a new minor file and register it. Breaking change: new major, which needs
owner approval first; until then readers refuse an unknown version.
"""

from __future__ import annotations

import json
from functools import cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator

CURRENT_VERSION = "1.0"
KINDS = ("case", "response", "manifest", "baseline", "result")
# kind -> versions this build can read. Extend (never edit) when a schema version is added.
SUPPORTED: dict[str, tuple[str, ...]] = {
    **{kind: ("1.0",) for kind in KINDS},
    # 1.1 (additive): case adds expected.forbidden_answer_strings; manifest adds responses_sha256.
    "case": ("1.0", "1.1"),
    "manifest": ("1.0", "1.1"),
}


class SchemaError(ValueError):
    """Record is invalid, or declares a schema version this build cannot read."""


@cache
def _validator(kind: str, version: str) -> Draft202012Validator:
    text = (
        resources.files("fdai_eval").joinpath(f"schemas/{kind}-{version}.json").read_text("utf-8")
    )
    return Draft202012Validator(json.loads(text))


def check_version(kind: str, version: object) -> str:
    if not isinstance(version, str) or version not in SUPPORTED[kind]:
        raise SchemaError(
            f"{kind}: unsupported schema_version {version!r}; supported {list(SUPPORTED[kind])}. "
            "A new major version is a breaking change and needs owner approval."
        )
    return version


def errors(kind: str, record: Any, version: str = CURRENT_VERSION) -> list[str]:
    """Return sorted, path-qualified validation messages (empty when valid)."""
    validator = _validator(kind, check_version(kind, version))
    return sorted(
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in validator.iter_errors(record)
    )


def validate(kind: str, record: Any, version: str | None = None) -> None:
    """Validate ``record``; for versioned kinds the version is read from the record itself."""
    if version is None:
        version = record.get("schema_version") if isinstance(record, dict) else None
        if kind == "case":  # case lines carry no per-line version: the manifest pins it
            version = CURRENT_VERSION
    problems = errors(kind, record, check_version(kind, version))
    if problems:
        raise SchemaError(f"{kind}: " + "; ".join(problems[:5]))
