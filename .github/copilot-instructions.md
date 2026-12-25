# Repository instructions

Read [AGENTS.md](../AGENTS.md) first, starting with its Start here section.

Read architecture, ADRs, dataset/report schemas and threat model before writing code. Build a framework-neutral Python 3.12 package and CLI. Keep target adapters behind typed interfaces. Use `uv`, pytest, Ruff, mypy, httpx, Pandas/Polars as justified, DuckDB locally, and PostgreSQL only for shared deployment.

Support deterministic assertions for schema, citation, tool outcomes and approval compliance; Ragas/Phoenix adapters are optional and deferred (no extras are shipped); any such metric is complementary, never sole evidence. Validate JSONL datasets against schema. Preserve flaky cases and report them. Regressions compare candidate against approved baseline with thresholds. Record reproducibility metadata including judge model/version/prompt/temperature; separate judge-derived from deterministic scores. Synthetic public-safe data only; no confidential traces or prompts.