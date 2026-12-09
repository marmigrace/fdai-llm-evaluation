# fdai-llm-evaluation

Framework-neutral Python evaluation package and CLI for RAG APIs and agent workflows.

**Status:** Architecture and dataset-contract proposal; no evaluator implementation yet. Target organization `forward-deployed-ai-lab`; current owner `marmigrace`.

Planned stack: Python 3.12, `uv`, pytest, Ragas plus deterministic assertions, OpenTelemetry/Phoenix, DuckDB, and JSON/JUnit/Markdown/HTML reports. Begin with ten synthetic RAG cases and five tool-workflow cases. Never rely only on an LLM judge.

Review architecture, ADRs, schemas, and milestones before implementing. Record evaluator/model/judge version, prompt, temperature, dataset and target version, latency and token/cost metadata; separate judge results from deterministic checks.