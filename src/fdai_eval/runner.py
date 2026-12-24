"""Run a dataset against a target and build a result record (no gate decision here)."""

from __future__ import annotations

import time
from typing import Any

from fdai_eval import checks, schemas
from fdai_eval.dataset import Dataset
from fdai_eval.targets import Target

QUALITY = ("fact_recall", "citation_recall")


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 6) if values else None


def _pin(target: Target) -> dict[str, str]:
    """Record the SHA-256 of the target's input file when it has one (replay targets do)."""
    digest = getattr(target, "responses_sha256", None)
    return {"responses_sha256": digest} if digest else {}


def _worst_quality(attempts: list[dict[str, float]]) -> dict[str, float]:
    """Gate on the minimum of each quality metric across attempts."""
    names = {n for q in attempts for n in q}
    return {n: min(q[n] for q in attempts if n in q) for n in sorted(names)}


def _evaluate(
    case: dict[str, Any], target: Target, repeats: int
) -> tuple[dict[str, Any], int, int]:
    if "skip_reason" in case:
        return (
            {
                "case_id": case["case_id"],
                "task_type": case["task_type"],
                "split": case["split"],
                "status": "skipped",
                "checks": {},
                "quality": {},
                "failure_reasons": [f"skipped: {case['skip_reason']}"],
            },
            0,
            0,
        )
    verdicts: list[str] = []
    first: dict[str, Any] = {}
    per_attempt_quality: list[dict[str, float]] = []
    tokens_in = tokens_out = 0
    for attempt in range(repeats):
        response = target.run(case, attempt)
        results = checks.run_checks(case, response)
        valid = results["schema_valid"].passed
        quality: dict[str, float] = {}
        if valid:
            tokens_in += response["usage"]["input_tokens"]
            tokens_out += response["usage"]["output_tokens"]
            for name, value in (
                ("fact_recall", checks.fact_recall(case, response)),
                ("citation_recall", checks.citation_recall(case, response)),
            ):
                if value is not None:
                    quality[name] = value
        per_attempt_quality.append(quality)
        # Verdict signature covers pass/fail of every check AND the quality values.
        verdicts.append(repr(({n: r.passed for n, r in results.items()}, sorted(quality.items()))))
        if attempt == 0:
            first = {"results": results}
    flaky = len(set(verdicts)) > 1
    results = first["results"]
    reasons = [f"{n}: {r}" for n, res in results.items() if res.applicable for r in res.reasons]
    failed = any(res.applicable and not res.passed for res in results.values())
    if flaky:
        reasons.append(f"flaky: verdicts differed across {repeats} repeats")
    status = "flaky" if flaky else ("failed" if failed else "passed")
    record = {
        "case_id": case["case_id"],
        "task_type": case["task_type"],
        "split": case["split"],
        "status": status,
        "checks": {n: r.as_dict() for n, r in results.items()},
        "quality": _worst_quality(per_attempt_quality),
        "failure_reasons": reasons,
    }
    return record, tokens_in, tokens_out


def summarise(records: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {
        s: sum(r["status"] == s for r in records) for s in ("passed", "failed", "flaky", "skipped")
    }
    counts["total"] = len(records)

    def mandatory(rs: list[dict[str, Any]]) -> dict[str, Any]:
        out = {}
        for name in checks.MANDATORY:
            app = [
                r["checks"][name]
                for r in rs
                if name in r["checks"] and r["checks"][name]["applicable"]
            ]
            ok = sum(c["passed"] for c in app)
            out[name] = {
                "applicable": len(app),
                "passed": ok,
                "rate": round(ok / len(app), 6) if app else None,
            }
        return out

    def quality(rs: list[dict[str, Any]]) -> dict[str, Any]:
        return {q: _mean([r["quality"][q] for r in rs if q in r["quality"]]) for q in QUALITY}

    splits = sorted({r["split"] for r in records})
    return {
        "counts": counts,
        "mandatory": mandatory(records),
        "quality": quality(records),
        "by_split": {
            s: {
                "cases": sum(r["split"] == s for r in records),
                "mandatory": mandatory([r for r in records if r["split"] == s]),
                "quality": quality([r for r in records if r["split"] == s]),
            }
            for s in splits
        },
    }


def run(
    dataset: Dataset,
    target: Target,
    *,
    seed: int = 0,
    repeats: int = 1,
    prompt_version: str = "not_used",
) -> dict[str, Any]:
    if repeats < 1:
        raise ValueError("repeats must be >= 1")
    started = time.perf_counter()
    records: list[dict[str, Any]] = []
    t_in = t_out = 0
    for case in dataset.cases:
        record, i, o = _evaluate(case, target, repeats)
        records.append(record)
        t_in += i
        t_out += o
    result: dict[str, Any] = {
        "schema_version": schemas.CURRENT_VERSION,
        "run": {
            "dataset": {
                "id": dataset.dataset_id,
                "version": dataset.version,
                "sha256": dataset.sha256,
            },
            "target": {
                "id": target.target_id,
                "version": target.version,
                "simulated": target.simulated,
                **_pin(target),
            },
            "prompt_version": prompt_version,
            "model": "not_used",
            "judge": "not_used",
            "seed": seed,
            "repeats": repeats,
            "duration_ms": round((time.perf_counter() - started) * 1000, 3),
            "tokens": {"input": t_in, "output": t_out, "simulated": target.simulated},
            "cost_assumption": "0 USD: local run, no external or paid model calls",
        },
        "cases": records,
        "summary": summarise(records),
        "advisory": {},
        "gate": {
            "verdict": "fail",
            "reasons": ["gate not evaluated"],
            "baseline": {"status": "not_checked"},
        },
    }
    return result
