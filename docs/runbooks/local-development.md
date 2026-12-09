# Local development runbook

Proposal stage: create synthetic JSONL datasets only. After the package is implemented, validate data with `fdai-eval validate-dataset`, run a local target, compare to an approved baseline, and emit reports. Never point the CLI at an unauthorized endpoint or send confidential traces to a judge.