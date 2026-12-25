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

**LLM evaluation as a test suite: golden datasets, standard metrics, baselines and regression gates for RAG and agent apps.**

**Status:** Active. The first slice works locally: a command-line harness that validates a dataset, scores recorded responses and fails the run when a mandatory check fails. The target is a replay of synthetic responses, so a pass shows that the harness and its gates work. It says nothing about how good any real model or RAG app is.

The target organisation is `forward-deployed-ai-lab` and the current owner is `marmigrace`.

*Where it's heading:* a framework-neutral harness that scores groundedness, relevance, citations and tool use, with code checks first and LLM-as-judge second. A model marking its own homework is fun to watch, but it doesn't get the final say.

## Contents

- [Why this exists](#why-this-exists)
- [How it works](#how-it-works)
- [Guardrails](#guardrails)
- [Stack](#stack)
- [Roadmap](#roadmap)
- [Getting started](#getting-started)
- [Repository map](#repository-map)
- [Under the hood](#under-the-hood)
- [Checks](#checks)
- [Contributing](#contributing)
- [Security](#security)
- [Licence](#licence)
- [Part of the Forward-Deployed AI Lab](#part-of-the-forward-deployed-ai-lab)

## Why this exists

Most AI evaluations can't be rerun. The judge prompt changed and the dataset moved. The model version wasn't recorded and a flaky case quietly disappeared from the report.

This package records what you need to reproduce a run: the dataset version and hash, the target, the settings and the verdict for every case. It keeps deterministic checks (citations, schemas, tool calls, approvals and refusals) separate from advisory scores, so a score always says which kind of evidence it rests on.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/diagrams/readme-flow-dark.excalidraw.svg">
  <img alt="Flow from left to right: a synthetic dataset (JSONL, hashed), then the target is run (RAG or workflow API), then deterministic scorers, then optional judge metrics, labelled as such, then the results are compared with the approved baseline." src="./docs/diagrams/readme-flow-light.excalidraw.svg">
</picture>

The diagram shows the full design. This is what exists today:

| Step | Today | Planned |
|---|---|---|
| Dataset | 15 synthetic cases: 10 RAG and 5 tool-workflow, with 4 held out. Pinned by SHA-256 | A public dataset, once the owner approves one |
| Target | Replay of recorded responses, or your own app through the `Target` protocol | A built-in HTTP target |
| Deterministic checks | Schema, citations, tool policy, approvals and refusals. All must pass 100% | |
| Judge metrics | A hook for advisory scores, which can't change a verdict. No judge is included | Ragas and Phoenix, once fixed releases exist |
| Baseline | Comparison works, but the committed baseline is still a proposal and is refused | An owner-approved baseline |
| Reports | JSON, JUnit and plain text | HTML and Markdown |

## Guardrails

- Never rely only on an LLM judge.
- Record evaluator, model, judge version, prompt, temperature, dataset and target version, latency and token/cost metadata.
- Flaky cases stay visible in the report.
- Adapters are optional and framework-neutral.
- Synthetic data only. Publish only measured results.

## Stack

**In use:** Python 3.12, uv, pytest, Ruff, mypy and JSON Schema. DuckDB export and OpenTelemetry spans are optional adapters.

**Deferred:** Ragas and Phoenix have no adapter code yet. They wait for releases that fix known vulnerabilities in their dependencies: orjson 3.13.0 (through Phoenix) and pillow 13.0.0, CVE-2026-137940 (through Ragas).

## Roadmap

| | Milestone | State |
|---|---|---|
| **M1** | Metric and data contracts | Built. The ADRs are still marked Proposed |
| **M2** | Package foundation | Built |
| **M3** | First evaluation slice | Built with a replay target. The HTTP target is still to come |
| **M4** | Rich evaluation and reporting | Flaky-case reporting and an OpenTelemetry span emitter are built. The rest is planned |

The full breakdown is in the [milestones](docs/roadmap/milestones.md).

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the pinned dependencies for you. The harness runs offline: no model, judge or network call.

```sh
uv sync --all-extras
uv run fdai-eval validate-dataset datasets/synthetic/manifest.json
uv run fdai-eval run --manifest datasets/synthetic/manifest.json \
  --responses datasets/synthetic/responses.reference.jsonl --mandatory-only --out out
```

The last command ends with `VERDICT: PASS` and writes `results.json`, `junit.xml` and `report.txt` to `out/`.

| Exit code | Meaning |
|---|---|
| 0 | The gate passed |
| 1 | The gate failed |
| 2 | The input is invalid |

Quality scores of 1.0 on the replay target are a ceiling by construction, not a measurement.

To test your own app, compare with a baseline or look for flaky cases, see [how to run and extend](docs/runbooks/local-development.md). [`examples/consumer_example.py`](examples/consumer_example.py) is a runnable example.

## Repository map

| Read | Why |
|---|---|
| [`src/fdai_eval/`](src/fdai_eval/) and [`tests/`](tests/) | The harness and its tests |
| [`datasets/synthetic/`](datasets/synthetic/) | The cases, the recorded responses and the manifest that pins them |
| [Solution overview](docs/architecture/solution-overview.md) | Goal, components, data flow and boundaries |
| [Architecture decisions](docs/adr/) | Language, persistence, deployment, observability, contracts |
| Contracts | [`dataset.schema.json`](contracts/dataset.schema.json) (unchanged), strict versioned schemas in [`src/fdai_eval/schemas/`](src/fdai_eval/schemas/) |
| [Threat model](docs/threat-model/README.md) | Trust boundaries and risks |
| [Case study requirements](docs/case-study/README.md) | What a published case study must show |
| [Local development](docs/runbooks/local-development.md) | How to run, extend and clean up |
| [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md) | How to propose changes and report issues |

## Under the hood

Five design decisions are written down as proposed ADRs:

| Decision | What was chosen |
|---|---|
| [Language and package](docs/adr/0001-language-framework.md) | Python 3.12 package + CLI, `uv`, pytest, Ruff, mypy |
| [Results storage](docs/adr/0002-persistence.md) | JSONL datasets and JSON artifacts are portable |
| [Deployment](docs/adr/0003-deployment.md) | CLI and GitHub Actions first |
| [Observability](docs/adr/0004-observability.md) | OpenTelemetry ingestion and Phoenix local backend |
| [Metrics and contracts](docs/adr/0005-metrics-and-contracts.md) | JSON Schema for case and result records |

[ADR 0005](docs/adr/0005-metrics-and-contracts.md) records how the first slice was built and which decisions the owner made.

## Checks

```sh
python3 scripts/check.py
```

This checks local Markdown links, lint, types and tests, then runs the harness on the synthetic dataset. CI repeats the lint, type and test steps on every pull request, and adds a dependency audit and a secret scan. CodeQL and container scanning are started by hand.

## Contributing

This is a solo-maintained repository. Raise an issue first, then open a pull request that closes it. Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before you start.

## Security

Report a suspected vulnerability privately, as [SECURITY.md](SECURITY.md) describes.

## Licence

Released under the [MIT License](LICENSE).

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
