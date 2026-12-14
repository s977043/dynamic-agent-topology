# Dynamic Agent Topology (DAT)

[日本語](README.md) | [English](README_en.md)

> **Adaptive, evidence-driven agent topologies for AI software engineering.**  
> **Which agent topology works, under what conditions, and at what cost?**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Manual adoption-ready](https://img.shields.io/badge/Status-Manual%20adoption--ready-green.svg)](docs/NORTH_STAR.md)
[![CI](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml)
[![CodeQL](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/s977043/dynamic-agent-topology/badge)](https://scorecard.dev/viewer/?uri=github.com/s977043/dynamic-agent-topology)

**Dynamic Agent Topology (DAT)** is a provider-agnostic specification and experimentation foundation for designing, selecting, evaluating, and evolving AI agent team structures.

DAT starts from one rule:

> **Use the simplest topology that reliably solves the task.**  
> **Add coordination only when evidence justifies its cost.**

Coordination cost includes not only tokens and latency, but also increased human supervision, interruptions, and concurrent decisions.

DAT is a runtime-agnostic specification and set of skills that lets an AI agent (orchestrator) choose the simplest team structure a task needs, with reasons, and then record and review what actually ran. It does not execute topologies for you.

New to DAT? Start with the [illustrated architecture guide (Japanese)](docs/ARCHITECTURE_GUIDE.ja.md) for design principles, practical examples, and experiment results. See [Documentation (Japanese)](docs/README.md) for the existing specifications and guides.

## Quick Demo — What changes when you add an independent verifier?

Across three EXP-001 pilot scenarios, a single agent (T0) and a worker with an independent verifier (T1) both achieved **100%** task success. T1 used **2.21×** as many tokens on average. The team kept T0 for these conditions. [Pilot design and decision](experiments/EXP-001-t0-vs-t1/DECISION.md)

Recompute the results from the published records with Python 3.12 on macOS or Linux. After setup, the demo runs offline without an API key or model invocation.

```sh
git clone https://github.com/s977043/dynamic-agent-topology.git
cd dynamic-agent-topology
demo_env=$(mktemp -d)
python3.12 -m venv "$demo_env"
"$demo_env/bin/python" -m pip install -r requirements-ci.txt
"$demo_env/bin/python" examples/quick-demo/demo.py
```

The first summary covers 18 completed runs. Excluding one pair with different execution environments leaves 16 runs and a mean token ratio of **2.22×**. Other tasks and models need separate evaluation.

## Try it in 5 minutes

There are only two skills: `dat-select` picks a structure before you start, and `dat-observe` records and summarizes when you finish. The skills only propose and record a structure; they do not change runtime settings. The specification and manual adapters are described below.

Prerequisites: `dat-select` needs no extra tools. Saving and summarizing with `dat-observe` requires Python 3 with `jsonschema` and `pyyaml` (e.g. `python3 -m pip install jsonschema pyyaml`; without them, the record is only displayed, not saved). Saving needs permission to write files and run commands. The plugin version (manifest `version`) moves with skill updates and is separate from the DAT spec version (`CITATION.cff`) recorded as `datVersion`.

1. Install (Claude Code)

   ```text
   /plugin marketplace add s977043/dynamic-agent-topology
   /plugin install dat@dat-marketplace
   /reload-plugins
   ```

   Codex: `codex plugin marketplace add s977043/dynamic-agent-topology`, then `codex plugin add dat@dat-marketplace`.
2. Before starting, ask "use dat-select to pick a structure for this task". You get the structure and reasons in a few lines (no settings are changed).
3. Work as usual.
4. When done, ask "record this with dat-observe". Only records validated by `scripts/run_observation.py` are saved, outside the repository (default `~/.dat/observations`, overridable with `DAT_OBSERVATION_STORE`). "Summarize with dat-observe" prints count tables.
5. Stop: run `/plugin uninstall dat@dat-marketplace` and `/plugin marketplace remove dat-marketplace` (Codex: `codex plugin remove dat@dat-marketplace`), then delete the record folder (`~/.dat/observations` or `DAT_OBSERVATION_STORE`).

Fields and redaction rules are in the [run observation design](docs/RUN_OBSERVATION_DESIGN.md) (Japanese). Records are observation counts, not evidence that one structure is better.

## What DAT is trying to do

DAT is not only about arranging multiple agents.

```text
Knowledge & Benchmarks
        ↓
Hypothesis
        ↓
Topology Specification
        ↓
Runtime Mapping
        ↓
Execution
        ↓
Evidence & Trace
        ↓
Evaluation
        ↓
Ablation
        ↓
Adopt / Reject / Evolve
```

A topology should not be adopted only because it looks reasonable. DAT treats it as a hypothesis to test.

## What DAT is not

- **Not another static topology catalog.** Canonical topologies are hypotheses and baselines, not universal best practices.
- **Not another agent runtime.** DAT is intended to work across existing runtimes such as Claude Code, Codex, Gemini CLI, and Antigravity.
- **Not multi-agent maximalism.** Deterministic pipelines and single-agent execution are first-class baselines.
- **Not agent confidence as ground truth.** Deterministic and observable evidence outrank self-assessment wherever available.

## Core topology dimensions

1. **Role Contract** — responsibility and expected outputs
2. **Permission Boundary** — separate prompt intent from enforced capability
3. **Context Boundary** — scope context and artifacts per agent
4. **Explicit Dependencies** — model auditable handoffs and dependencies
5. **Evidence** — deterministic, observable, and judgment evidence
6. **Routing & Escalation** — separate topology definition from topology selection
7. **Topology Adherence** — compare declared organization with observed execution

## Baselines and canonical topologies

| ID | Shape | Purpose |
|---|---|---|
| P0 | Deterministic Pipeline | Non-agent simplicity baseline |
| T0 | Single Agent | Default low-coordination baseline |
| T1 | Worker → Verifier | Measure independent verification value |
| T2 | Worker → Reviewer → Verifier | Measure independent judgment value |
| T3 | Specialized Team | Test specialization on higher-complexity tasks |

Dynamic routing is modeled separately under `policies/`; it is not itself a topology.

## What “dynamic” means

Dynamic does not mean “use more agents.”

```text
Select
→ Observe
→ Escalate / De-escalate
→ Recompose
→ Evaluate
```

The current scope focuses first on topology selection and escalation. Later versions may evaluate runtime de-escalation and recomposition.

## Brownfield adoption

Adopting DAT does **not** mean immediately adopting multi-agent execution.

```text
A0 Assess
→ A1 Bind Evidence
→ A2 Observe
→ A3 Recommend
→ A4 Canary
→ A5 Dynamic
```

A5 is not the goal by itself. A project may intentionally remain at A2, A3, or a fixed T0/T1 topology when the evidence supports that choice.

Start with the [Quick Start](docs/QUICKSTART.md), then see the [Brownfield Adoption Protocol](docs/ADOPTION.md).

Use [Engineering Layer Diagnostics](docs/ENGINEERING_LAYERS.md) to localize failures before adding coordination or topology complexity.

## Target runtimes

Initial targets:

- Claude Code
- Codex
- Gemini CLI
- Antigravity

Runtime-specific differences belong in `adapters/`, while canonical topology definitions remain runtime-independent.

## Repository layout

```text
docs/         North Star, architecture, glossary, metrics, adoption
knowledge/    Source ledger, research notes, adopted principles
schemas/      Machine-readable DAT contracts
roles/        Canonical role contracts
baselines/    Non-agent execution baselines
topologies/   Canonical agent topology hypotheses
policies/     Routing and escalation policies
adapters/     Runtime-specific mappings
experiments/  Experiment definitions and scenario sets
fixtures/     Small reproducible scenario fixtures
harness/      Experiment artifact validation and summary harness
examples/     Brownfield adoption examples
```

## First experiment

[EXP-001: T0 vs T1](experiments/EXP-001-t0-vs-t1/README.md) compares a Single Agent with Worker + independent Verifier under controlled Task / Runtime / Model / Effort conditions.

The evaluation considers not only task success, but regression, human intervention, tokens, latency, topology adherence, and verifier false accepts.

DAT also evaluates the **marginal contribution of internal capabilities** such as roles, skills, and verifiers through paired ablation. Being invoked is activation evidence, not effectiveness evidence. See [Experiment Protocol](docs/EXPERIMENTS.md#capability-level-ablation) and [Metrics](docs/METRICS.md#capability-contributionderived-comparison).

See the [Repository Guide (Japanese)](docs/REPOSITORY_GUIDE.md) for repository structure, evidence boundaries, and issue dependencies.

## Current focus

EXP-001 empirical collection and independent result review are complete. Follow-on research and implementation require separate evidence-based decisions and the existing approval boundaries.

- Execution tracking: Issue #15
- Empirical runs: **18 / 18 accepted; 9 / 9 paired blocks** ([Issue #15](https://github.com/s977043/dynamic-agent-topology/issues/15))
- Feature Freeze: **COMPLETED** (revision 3 frozen artifact identities retained)
- `DECISION.md`: **PILOT COMPLETE — Keep T0** (18 / 18 runs, [DECISION.md](experiments/EXP-001-t0-vs-t1/DECISION.md))
- New topologies, routing extensions, and Research/Production profile design: **post-freeze research candidates, not adopted configurations**

Freeze policy: [EXP-001 Feature Freeze](experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md)

Execution handoff: [EXP-001 Execution Handoff](docs/EXP-001_EXECUTION.md)

Artifact capture: [EXP-001 Artifact Capture Guide](docs/EXP-001_ARTIFACT_CAPTURE.md)

DAT is currently in an **evidence-acquisition phase**, not a specification-expansion phase.

## Evidence base

DAT separates source claims from DAT interpretations and implementation decisions.

Source references and adoption state are recorded in [knowledge/sources.yaml](knowledge/sources.yaml). A source with an empty `adopted` list may be reviewed and tracked without being adopted into current DAT contracts. See [Research Notes](knowledge/research/README.md) for tracked candidates, evidence boundaries, and the research-proposal intake path.

## Status

**Manual adoption-ready (check Git tags and GitHub Releases for published versions)**

The repository currently provides:

- North Star, architecture, and glossary
- Role / topology / runtime / evaluation schemas
- P0 execution baseline and canonical T0–T3 topologies
- Routing and escalation policies
- Brownfield adoption protocol
- External project validator
- Runtime Binding / DAT Lock
- GitHub Actions integration template
- Runtime adapter contracts
- Initial knowledge base
- Schema and semantic validation CI
- EXP-001: T0 vs T1
- ExecutionTrace / RunEvaluation schemas
- Per-condition RunEvaluation summary

Manual adoption into external repositories is supported. Automatic runtime compile/apply and agent execution orchestration remain out of scope.

## Guiding principle

> **Do not assume a topology is better. Test it.**

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Use the repository Issue Forms for bugs, general proposals, research-derived proposals, and usage/adoption questions. See [SUPPORT.md](SUPPORT.md) for routing and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community standards.

Do not disclose sensitive vulnerabilities in a public issue. Follow [SECURITY.md](SECURITY.md) instead.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for published versions and unreleased changes on `main`.

## License

MIT
