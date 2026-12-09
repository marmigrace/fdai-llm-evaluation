<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.svg">
  <img src="assets/readme/hero-light.svg" width="100%" alt="LLM Evaluation, part of the Forward-Deployed AI Lab: evaluate LLM apps like a test suite. A golden dataset runs against the app, metrics such as groundedness, relevance, citation accuracy, tool-call match, latency and cost are scored by code and LLM judges, compared with a baseline, and gated in CI.">
</picture>

<h1 align="center">LLM Evaluation</h1>

<p align="center">
  <img src="https://img.shields.io/badge/lab-Forward--Deployed%20AI-2B6A8F?style=flat-square" alt="Forward-Deployed AI Lab">
  <img src="https://img.shields.io/badge/status-proposal%2C%20no%20code%20yet-B26B00?style=flat-square" alt="Status: proposal, no code yet">
  <img src="https://img.shields.io/badge/data-synthetic%20only-A0473A?style=flat-square" alt="Data: synthetic only">
  <img src="https://img.shields.io/badge/project-LLM%20Evaluation-5B6773?style=flat-square" alt="Project: LLM Evaluation">
</p>

<p align="center">
  <a href="#why-this-exists">Why</a> ·
  <a href="#how-it-will-work">How it works</a> ·
  <a href="#guardrails">Guardrails</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="#repository-map">Map</a> ·
  <a href="#part-of-the-forward-deployed-ai-lab">The lab</a>
</p>

**LLM evaluation as a test suite: golden datasets, standard metrics, baselines and regression gates for RAG and agent apps.**

*Where it's heading:* a framework-neutral harness that scores groundedness, relevance, citations and tool use, with code checks first and LLM-as-judge second.

> **Status:** architecture and contract proposal; nothing is implemented yet. Target organisation `forward-deployed-ai-lab`; current owner `marmigrace`. Everything below is the plan, not a result.

## Why this exists

Most AI evaluations can't be rerun. The judge prompt changed, the dataset moved, the model version wasn't recorded, and a flaky case quietly disappeared from the report.

This package records everything needed to reproduce a run and keeps deterministic checks (citations, schemas, tool calls, approvals) separate from LLM-judge metrics, so a score always says which kind of evidence it rests on.

## How it will work

```mermaid
flowchart LR
    A["Synthetic dataset<br/>JSONL, hashed"]
    B["Run target<br/>RAG or workflow API"]
    C["Deterministic<br/>scorers"]
    D["Optional judge<br/>metrics, labelled"]
    E(["Compared to<br/>approved baseline"])
    A --> B --> C --> D --> E
    classDef step fill:#E3EEF5,stroke:#2B6A8F,color:#14202B
    classDef ok fill:#E2F2EA,stroke:#2E7D5B,color:#14202B
    class A,B,C,D step
    class E ok
```

**First slice:** Run an HTTP target against ten synthetic RAG cases and five tool-workflow cases, calculate deterministic citation, schema and tool checks, save reproducible JSON and JUnit results, and compare them with a checked-in baseline.

## Guardrails

- Never rely only on an LLM judge.
- Record evaluator, model, judge version, prompt, temperature, dataset and target version, latency and token/cost metadata.
- Flaky cases stay visible in the report.
- Adapters are optional and framework-neutral.
- Synthetic data only; publish only measured results.

## Planned stack

Python 3.12 · uv · pytest · Ragas plus deterministic assertions · OpenTelemetry/Phoenix · DuckDB · JSON, JUnit, Markdown and HTML reports

Review the architecture, ADRs, contracts, threat model and milestones before implementing.

## Under the hood

Five design decisions are already written down as proposed ADRs:

| Decision | What was chosen |
|---|---|
| [Language and package](docs/adr/0001-language-framework.md) | Python 3.12 package + CLI, `uv`, pytest, Ruff, mypy |
| [Results storage](docs/adr/0002-persistence.md) | JSONL datasets and JSON artifacts are portable |
| [Deployment](docs/adr/0003-deployment.md) | CLI and GitHub Actions first |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry ingestion and Phoenix local backend |
| [Metrics and contracts](docs/adr/0005-metrics-and-contracts.md) | JSON Schema for case and result records |

**Quality gates already in `.github/workflows/`:** CI, CodeQL code scanning, container image scanning and a release workflow; most jobs only do real work once code exists. A dev container, Docker Compose file and `.env.example` are ready for local development.

**Engineering on show:** evaluation design, reproducibility metadata, deterministic scorers alongside LLM judges, CI-friendly JUnit reporting.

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
| Contracts | [`dataset.schema.json`](contracts/dataset.schema.json) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| Runbooks | [local development](docs/runbooks/local-development.md) |
| [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) | How to propose changes and report issues |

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

<p align="center"><a href="https://github.com/marmigrace"><img src="assets/readme/avatar.png" height="120" alt="Marmi's avatar, a marker caricature"></a><br><sub>Built by <a href="https://github.com/marmigrace">Marmi</a>: AI does the heavy lifting, plain code says pass or fail, and a person signs off.</sub></p>
