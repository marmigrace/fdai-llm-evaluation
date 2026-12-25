# Proposed milestones

## M1 — Metric and data contracts
Approve dataset/result schemas, metric definitions, privacy rules, baseline thresholds, and ADRs.
## M2 — Package foundation
Create CLI/package, JSONL validation, synthetic 10 RAG + 5 workflow cases, adapters, and CI.
## M3 — First evaluation slice
Run HTTP target against synthetic cases; calculate deterministic citation/schema/tool checks; save reproducible JSON and JUnit results; compare to checked-in baseline.
## M4 — Rich evaluation and reporting
Add Ragas/Phoenix (deferred until advisory-free releases exist), HTML/Markdown output, flaky-case reporting, tracing, and performance/cost summaries. Publish only measured results.