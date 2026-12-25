<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="LLM Evaluation, part of the Forward-Deployed AI Lab: evaluate LLM apps like a test suite. A golden dataset runs against the app, metrics such as groundedness, relevance, citation accuracy, tool-call match, latency and cost are scored by code and LLM judges, compared with a baseline, and gated in CI.">
</picture>

<h1 align="center">LLM Evaluation</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-2B6A8F?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-first%20slice%2C%20simulated%20target-B26B00?style=flat-square" alt="Status: first slice, simulated target">
  <img src="https://img.shields.io/badge/data-synthetic%20only-A0473A?style=flat-square" alt="Data: synthetic only">
  <img src="https://img.shields.io/badge/project-LLM%20Evaluation-5B6773?style=flat-square" alt="Project: LLM Evaluation">
</p>

<p align="center">
  <a href="#why-this-exists">Why</a> |
  <a href="#how-it-will-work">How it works</a> |
  <a href="#guardrails">Guardrails</a> |
  <a href="#getting-started">Getting started</a> |
  <a href="#roadmap">Roadmap</a> |
  <a href="#repository-map">Map</a> |
  <a href="#contributing">Contributing</a> |
  <a href="#part-of-the-forward-deployed-ai-lab">The lab</a>
</p>

**LLM evaluation as a test suite: golden datasets, standard metrics, baselines and regression gates for RAG and agent apps.**

**Status:** Active. The first slice is implemented and tested locally against a simulated (replay) target. It proves the harness and its gates work. It says nothing about how good any real model or RAG app is. The rest of this page still describes the plan beyond that slice. The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`.

*Where it's heading:* a framework-neutral harness that scores groundedness, relevance, citations and tool use, with code checks first and LLM-as-judge second. A model marking its own homework is fun to watch, but it doesn't get the final say.

## Why this exists

Most AI evaluations can't be rerun. The judge prompt changed and the dataset moved. The model version wasn't recorded and a flaky case quietly disappeared from the report.

This package will record everything needed to reproduce a run. It will keep deterministic checks (citations, schemas, tool calls, approvals) separate from LLM-judge metrics, so a score always says which kind of evidence it rests on.

## How it will work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: a synthetic dataset (JSONL, hashed), then the target is run (RAG or workflow API), then deterministic scorers, then optional judge metrics, labelled as such, then the results are compared with the approved baseline." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The first slice will run an HTTP target against ten synthetic RAG cases and five tool-workflow cases. It will calculate deterministic citation, schema and tool checks, save reproducible JSON and JUnit results and compare them with a checked-in baseline.

## Guardrails

- Never rely only on an LLM judge.
- Record evaluator, model, judge version, prompt, temperature, dataset and target version, latency and token/cost metadata.
- Flaky cases stay visible in the report.
- Adapters are optional and framework-neutral.
- Synthetic data only. Publish only measured results.

## Planned stack

Python 3.12, uv, pytest, deterministic assertions, OpenTelemetry and DuckDB (Ragas and Phoenix deferred), with JSON, JUnit, Markdown and HTML reports.

Review the architecture, ADRs, contracts, threat model and milestones before implementing.

## Getting started

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the pinned lockfile for you.

```sh
uv sync --all-extras            # frozen by uv.lock; plain `uv sync` skips the optional adapters
uv run fdai-eval validate-dataset datasets/synthetic/manifest.json
uv run fdai-eval run --manifest datasets/synthetic/manifest.json \
  --responses datasets/synthetic/responses.reference.jsonl --mandatory-only --out out
python3 scripts/check.py        # lint, types, tests, harness run, link check
```

`run` writes `out/results.json`, `out/junit.xml` and `out/report.txt`, and exits 0 on pass, 1 when the gate fails and 2 on invalid input. Mandatory checks (schema, citation validity, tool policy, approval refusals, required refusals) must pass 100% or the run fails. Quality scores are compared with an owner-approved baseline: drop `--mandatory-only` and pass `--baseline baselines/synthetic-fixture.baseline.json`. The committed baseline is a proposal and is refused until the owner sets `approval.approved` to true, so the quality gate is not live yet. See [How to run and extend](docs/runbooks/local-development.md), including how to plug in your own app.

What is here and what is not: the target is a replay of recorded synthetic responses, so a pass means the harness and gates behave, not that a model is good. Ragas and Phoenix have no adapter code and no installable extra: they are deferred until fixed releases exist (orjson 3.13.0 PYSEC advisories via Phoenix; pillow 13.0.0 CVE-2026-137940 via Ragas). No model, judge or network call happens anywhere. The `seed` field is recorded but is a no-op (nothing is random yet). Quality scores of 1.0 on the replay target are a ceiling by construction, not a measurement.

Background reading: the [solution overview](docs/architecture/solution-overview.md), the [architecture decisions](docs/adr/), [contract](contracts/dataset.schema.json), [threat model](docs/threat-model/README.md) and [milestones](docs/roadmap/milestones.md).


## Under the hood

Five design decisions are already written down as proposed ADRs:

| Decision | What was chosen |
|---|---|
| [Language and package](docs/adr/0001-language-framework.md) | Python 3.12 package + CLI, `uv`, pytest, Ruff, mypy |
| [Results storage](docs/adr/0002-persistence.md) | JSONL datasets and JSON artifacts are portable |
| [Deployment](docs/adr/0003-deployment.md) | CLI and GitHub Actions first |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry ingestion and Phoenix local backend |
| [Metrics and contracts](docs/adr/0005-metrics-and-contracts.md) | JSON Schema for case and result records |

The quality gates already in `.github/workflows/` are CI, CodeQL code scanning, container image scanning and a release workflow. Most jobs only do real work once code exists. A dev container, Docker Compose file and `.env.example` are ready for local development.

The project is meant to show evaluation design, reproducibility metadata, deterministic scorers alongside LLM judges and CI-friendly JUnit reporting.

## Roadmap

| | Milestone |
|---|---|
| **M1** | Metric and data contracts |
| **M2** | Package foundation |
| **M3** | First evaluation slice |
| **M4** | Rich evaluation and reporting |

Full breakdown: [milestones](docs/roadmap/milestones.md).

## Repository map

| Read | Why |
|---|---|
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`dataset.schema.json`](contracts/dataset.schema.json) (unchanged), strict versioned schemas in [`src/fdai_eval/schemas/`](src/fdai_eval/schemas/) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| Runbooks | [local development](docs/runbooks/local-development.md) |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Checks

Run `python3 scripts/check.py` before you push (it covers `make lint typecheck test` and the harness run). CI runs the baseline check on every pull request.

## Contributing

This is a solo-maintained repository. Raise an issue first, then open a pull request that closes it. Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before you start. Report vulnerabilities as [SECURITY.md](SECURITY.md) describes.

## Licence

No licence is granted. All rights reserved.

## Part of the Forward-Deployed AI Lab

Nine small, honest projects that show how AI gets deployed inside an enterprise: governed, measured and safe to run.

| | Project | What it shows |
|---|---|---|
|  | [Enterprise RAG](https://github.com/marmigrace/fdai-enterprise-rag) | Policy answers with verified citations |
|  | [Agentic Workflows](https://github.com/marmigrace/fdai-agentic-workflows) | Durable investigations, human-approved writes |
|  | [Multi-Agent Research](https://github.com/marmigrace/fdai-multi-agent-research) | Cited reports; does more agents help? |
| ⭐ | **LLM Evaluation** | Reproducible evals for RAG and agents |
|  | [AI Gateway](https://github.com/marmigrace/fdai-ai-gateway) | One governed front door to model APIs |
|  | [AI FinOps](https://github.com/marmigrace/fdai-ai-finops) | What AI costs, and what it delivered |
|  | [Incident Investigator](https://github.com/marmigrace/fdai-incident-investigator) | Read-only, evidence-backed incident analysis |
|  | [Enterprise Integration](https://github.com/marmigrace/fdai-enterprise-integration) | Event-driven contract processing |
|  | [FDAI Portfolio](https://github.com/marmigrace/fdai-portfolio) | The catalogue and case studies for all nine |

---

<p align="center"><img src="assets/readme/obie-and-yuki.png" width="120" alt="Cartoon sticker of two long-haired dachshunds peeking over a laptop that shows a green tick: Yuki, cream with red speckles, on the left and Obie, black and tan, on the right. AI-generated with Gemini."><br><sub>Code review by Yuki (left) and Obie (right). Their approval process is mostly snacks. Illustration AI-generated with Gemini.</sub></p>

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
