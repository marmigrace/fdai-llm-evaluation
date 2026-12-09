# Solution overview

## Goal
Evaluate RAG and agent APIs reproducibly through one Python package/CLI. Compare a single candidate run with an approved baseline and produce machine/human-readable reports.

## Components
Dataset JSONL validator; target adapters for HTTP RAG/workflow APIs; deterministic scorers; optional Ragas metrics and Phoenix/OpenTelemetry trace reader; DuckDB local analysis; optional PostgreSQL shared storage; JSON, JUnit, Markdown and HTML reporters.

## Principles
Keep adapters optional and framework-neutral. Deterministic citation/schema/tool/approval checks are distinct from LLM judge metrics. Record model, judge version/prompt/temperature, target and prompt/retrieval versions, dataset hash, latency, tokens and cost assumptions. Flaky cases remain visible. Synthetic data only.