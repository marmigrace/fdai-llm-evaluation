---
applyTo: "**/*.py"
---
Use typed Python 3.12, Ruff, mypy and pytest. Keep evaluator core framework-neutral; isolate HTTP adapters (Phoenix and Ragas are deferred). Use deterministic scoring when possible, retain flaky cases, and record complete run configuration.