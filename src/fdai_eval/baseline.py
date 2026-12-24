"""Approved-baseline handling and the regression gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fdai_eval import schemas

EPSILON = 1e-9


class BaselineError(ValueError):
    """Baseline is missing, malformed, unapproved, stale or mismatched."""


def quality_metrics(result: dict[str, Any]) -> dict[str, float]:
    return {k: v for k, v in result["summary"]["quality"].items() if v is not None}


def propose(result: dict[str, Any], version: str) -> dict[str, Any]:
    """Build an UNAPPROVED baseline from a measured run. The owner approves it by editing it."""
    run = result["run"]
    return {
        "schema_version": schemas.CURRENT_VERSION,
        "baseline_version": version,
        "dataset_id": run["dataset"]["id"],
        "dataset_sha256": run["dataset"]["sha256"],
        "target_id": run["target"]["id"],
        "simulated": run["target"]["simulated"],
        "metrics": quality_metrics(result),
        "approval": {"approved": False},
    }


def load(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text("utf-8"))
    except FileNotFoundError as exc:
        raise BaselineError(f"baseline missing: {path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise BaselineError(f"baseline malformed: {exc}") from exc
    try:
        schemas.validate("baseline", data)
    except schemas.SchemaError as exc:
        raise BaselineError(f"baseline malformed: {exc}") from exc
    return dict(data)


def gate(result: dict[str, Any], baseline_path: Path | None) -> dict[str, Any]:
    """Return the gate record. Any doubt fails: missing evidence never counts as a pass."""
    reasons: list[str] = []
    counts = result["summary"]["counts"]
    for name, stat in result["summary"]["mandatory"].items():
        if stat["applicable"] == 0:
            reasons.append(f"mandatory check {name} has no applicable cases (missing evidence)")
        elif stat["passed"] != stat["applicable"]:
            reasons.append(
                f"mandatory check {name}: {stat['passed']}/{stat['applicable']} passed, need 100%"
            )
    for status in ("failed", "flaky", "skipped"):
        if counts[status]:
            reasons.append(f"{counts[status]} {status} case(s)")

    if baseline_path is None:
        info: dict[str, Any] = {
            "status": "not_checked",
            "note": "mandatory-only run, quality not gated",
        }
    else:
        info = {"status": "checked", "path": baseline_path.name}
        try:
            reasons += _compare(result, load(baseline_path), info)
        except BaselineError as exc:
            info["status"] = "refused"
            reasons.append(str(exc))
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons, "baseline": info}


def _compare(result: dict[str, Any], base: dict[str, Any], info: dict[str, Any]) -> list[str]:
    info["version"] = base["baseline_version"]
    run = result["run"]
    if not base["approval"]["approved"]:
        raise BaselineError("baseline not approved by the owner")
    for label, want, got in (
        ("dataset_id", base["dataset_id"], run["dataset"]["id"]),
        ("dataset_sha256 (stale baseline)", base["dataset_sha256"], run["dataset"]["sha256"]),
        ("target_id", base["target_id"], run["target"]["id"]),
    ):
        if want != got:
            raise BaselineError(f"baseline mismatch: {label}: baseline {want}, run {got}")
    current = quality_metrics(result)
    reasons = []
    for name, floor in sorted(base["metrics"].items()):
        if name not in current:
            reasons.append(f"regression: metric {name} not measured")
        elif current[name] < floor - EPSILON:
            reasons.append(f"regression: {name} {current[name]} < baseline {floor}")
    return reasons
