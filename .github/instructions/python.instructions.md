---
applyTo: "**/*.py"
---
Use typed Python 3.12, Ruff, mypy and pytest. Keep evaluator core framework-neutral; isolate HTTP, Phoenix and Ragas adapters. Use deterministic scoring when possible, retain flaky cases, and record complete run configuration.