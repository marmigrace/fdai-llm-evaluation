"""Optional adapters. None of them can change a verdict: they only record or add advisory data."""

from __future__ import annotations

from typing import Any, Protocol


class AdvisoryScorer(Protocol):
    """Judge-style scorer (e.g. a Ragas wrapper), stored apart from deterministic checks."""

    name: str

    def score(self, case: dict[str, Any], response: Any) -> dict[str, float]: ...


def add_advisory(
    result: dict[str, Any],
    scorer: AdvisoryScorer,
    dataset_cases: list[dict[str, Any]],
    responses: dict[str, Any],
) -> None:
    """Attach advisory scores under result['advisory'][scorer.name]; gate stays untouched."""
    result["advisory"][scorer.name] = {
        "kind": "judge_or_advisory",
        "scores": {c["case_id"]: scorer.score(c, responses[c["case_id"]]) for c in dataset_cases},
    }


def export_duckdb(result: dict[str, Any], path: str) -> int:
    """Write per-case rows to a local DuckDB file. Needs the 'duckdb' extra. Returns row count."""
    try:
        import duckdb
    except ImportError as exc:  # pragma: no cover - exercised only without the extra
        raise RuntimeError("DuckDB adapter needs: uv sync --extra duckdb") from exc
    con = duckdb.connect(path)
    try:
        con.execute(
            "CREATE TABLE IF NOT EXISTS case_results (dataset_sha256 VARCHAR, target_id VARCHAR, "
            "case_id VARCHAR, split VARCHAR, status VARCHAR)"
        )
        rows = [
            (
                result["run"]["dataset"]["sha256"],
                result["run"]["target"]["id"],
                c["case_id"],
                c["split"],
                c["status"],
            )
            for c in result["cases"]
        ]
        con.executemany("INSERT INTO case_results VALUES (?, ?, ?, ?, ?)", rows)
        return len(rows)
    finally:
        con.close()


def emit_otel_spans(result: dict[str, Any], tracer: Any) -> int:
    """Emit one span per case with status attributes only (no prompts or answers). Needs OTel."""
    for c in result["cases"]:
        with tracer.start_as_current_span("fdai_eval.case") as span:
            span.set_attribute("case.id", c["case_id"])
            span.set_attribute("case.status", c["status"])
            span.set_attribute("case.split", c["split"])
    return len(result["cases"])
