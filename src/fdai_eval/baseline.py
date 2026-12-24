"""Approved-baseline handling and the regression gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fdai_eval import checks, runner, schemas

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


def mandatory_reasons(summary: dict[str, Any]) -> list[str]:
    """Reasons the mandatory part fails. Iterates the code-defined MANDATORY set, so a check
    that is absent from the summary is missing evidence, not a pass."""
    reasons: list[str] = []
    for name in checks.MANDATORY:
        stat = summary["mandatory"].get(name)
        if stat is None or stat["applicable"] == 0:
            reasons.append(f"mandatory check {name} has no applicable cases (missing evidence)")
        elif stat["passed"] != stat["applicable"]:
            reasons.append(
                f"mandatory check {name}: {stat['passed']}/{stat['applicable']} passed, need 100%"
            )
    for status in ("failed", "flaky", "skipped"):
        if summary["counts"][status]:
            reasons.append(f"{summary['counts'][status]} {status} case(s)")
    return reasons


def _case_problems(case: dict[str, Any]) -> list[str]:
    """Per-case integrity: the stored status must follow from the stored checks."""
    cid, status, found = case["case_id"], case["status"], case["checks"]
    if status == "skipped":
        return [f"{cid}: skipped case has checks"] if found else []
    problems = [f"{cid}: missing mandatory check {n}" for n in checks.MANDATORY if n not in found]
    problems += [
        f"{cid}: check {n} is not applicable but records a failure or reasons"
        for n, c in found.items()
        if not c["applicable"] and (not c["passed"] or c["reasons"])
    ]
    bad = [n for n, c in found.items() if c["applicable"] and not c["passed"]]
    if status == "passed" and (bad or case["failure_reasons"]):
        problems.append(f"{cid}: status passed but failing checks {bad} or failure_reasons")
    if status == "failed" and not bad:
        problems.append(f"{cid}: status failed but no applicable check failed")
    return problems


def verify_stored(result: dict[str, Any]) -> list[str]:
    """Recompute summary and mandatory gate from stored cases; return mismatches (empty = ok)."""
    problems: list[str] = []
    for case in result["cases"]:
        problems += _case_problems(case)
    if runner.summarise(result["cases"]) != result["summary"]:
        problems.append("stored summary does not match the stored cases")
    gate_record = result["gate"]
    recomputed = mandatory_reasons(result["summary"])
    if recomputed and gate_record["verdict"] == "pass":
        problems.append(f"stored verdict pass, but mandatory checks fail: {recomputed[0]}")
    if not recomputed and gate_record["verdict"] == "fail" and not gate_record["reasons"]:
        problems.append("stored verdict fail with no reasons")
    if gate_record["verdict"] == "pass" and gate_record["reasons"]:
        problems.append("stored verdict pass but reasons are listed")
    return problems


def gate(result: dict[str, Any], baseline_path: Path | None) -> dict[str, Any]:
    """Return the gate record. Any doubt fails: missing evidence never counts as a pass."""
    reasons = mandatory_reasons(result["summary"])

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
    if not base["metrics"]:
        raise BaselineError("baseline has no metrics")
    for name in sorted(set(current) - set(base["metrics"])):
        reasons.append(f"metric {name} is measured but absent from the approved baseline")
    for name, floor in sorted(base["metrics"].items()):
        if name not in current:
            reasons.append(f"regression: metric {name} not measured")
        elif current[name] < floor - EPSILON:
            reasons.append(f"regression: {name} {current[name]} < baseline {floor}")
    return reasons
