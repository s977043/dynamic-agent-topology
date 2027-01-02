# Dynamic Agent Topology (DAT)

[日本語](README.md) | [English](README_en.md)

> **Does your task need a second AI agent?**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Manual adoption-ready](https://img.shields.io/badge/Status-Manual%20adoption--ready-green.svg)](docs/NORTH_STAR.md)
[![CI](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/spec-lint.yml)
[![CodeQL](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml/badge.svg)](https://github.com/s977043/dynamic-agent-topology/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/s977043/dynamic-agent-topology/badge)](https://scorecard.dev/viewer/?uri=github.com/s977043/dynamic-agent-topology)

Dynamic Agent Topology (DAT) helps you choose the simplest team that can reliably complete a task. Its provider-independent specification and skills help you compare outcomes with the extra tokens, time and human oversight that coordination takes. You decide how to run the work. DAT does not launch agents or change runtime settings.

DAT aims to be a standalone open-source project that does not require access to related projects or private repositories. [Design principle](docs/ARCHITECTURE.md#standalone-oss-design)

- **See the evidence** — [Replay the Quick Demo](#demo) without an API key.
- **Try a task** — [First Task](examples/first-task/README.md#english) · [Claude Code](docs/guides/claude-code.md#english) · [Codex](docs/guides/codex.md#english)
- **Explore the design** — [Illustrated guide (Japanese)](docs/ARCHITECTURE_GUIDE.ja.md) · [Documentation (Japanese)](docs/README.md)
- [FAQ and troubleshooting](docs/FAQ.md#english)

<a id="demo"></a>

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

[Check the sample output](examples/quick-demo/README.md), then [try choosing a team for a task](examples/first-task/README.md#english). The demo reads existing records. Using an AI tool for your own task may incur charges.

## Try it in 5 minutes

There are only two skills: `dat-select` picks a structure before you start, and `dat-observe` records and summarizes when you finish. The skills only propose and record a structure; they do not change runtime settings.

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

## From one agent to a team

Start with a deterministic pipeline (P0) when fixed steps suffice. For work requiring judgment, compare a single agent (T0) with a worker plus an independent verifier (T1), the same team with a reviewer added (T2) or a specialized team (T3). Add coordination only when the evidence justifies its cost.

| Structure | What it is | Standing |
|---|---|---|
| [P0](baselines/P0_deterministic_pipeline.yaml) Deterministic Pipeline | Scripts and tools only, no agent | Baseline |
| [T0](topologies/canonical/T0_single_agent.yaml) Single Agent | One agent does the work | Baseline |
| [T1](topologies/canonical/T1_worker_verifier.yaml) Worker → Verifier | A worker plus an independent verifier | Hypothesis to test |
| [T2](topologies/canonical/T2_worker_reviewer_verifier.yaml) + Reviewer | T1 with a reviewer added | Hypothesis to test |
| [T3](topologies/canonical/T3_specialized_team.yaml) Specialized Team | A team split into specialized roles | Hypothesis to test (not a default) |

T1–T3 are not recommendations; they are structures whose value has to be shown. The conditions for picking a structure are defined separately in the [routing policy](policies/routing/R0_dynamic.yaml). The current R0 only has conditions for T0, T1 and T2; when none matches, `dat-select` withholds a selection instead of guessing.

- [Architecture](docs/ARCHITECTURE.md) · [Glossary (Japanese)](docs/GLOSSARY.md) · [Repository guide (Japanese)](docs/REPOSITORY_GUIDE.md)
- [Adopt in an existing project](docs/QUICKSTART.md) · [Adoption stages](docs/ADOPTION.md) · [Diagnostics](docs/ENGINEERING_LAYERS.md)

## What is in the box

| Deliverable | Where | Use |
|---|---|---|
| Specification | [topologies/](topologies/canonical/) · [roles/](roles/) · [baselines/](baselines/) · [policies/](policies/) · [schemas/](schemas/) | Structures, roles and selection rules as YAML, validated with JSON Schema |
| Skills | [skills/](skills/) | `dat-select` and `dat-observe`, distributed as a plugin for Claude Code and Codex |
| Manual adapters | [adapters/](adapters/) | Capability mappings for Claude Code, Codex, Gemini CLI and Antigravity. Nothing is applied automatically |
| Adoption kit | [examples/brownfield/](examples/brownfield/README.md) · [CI example](examples/github-actions/dat-validate.yml) | Add `.dat/` to an existing project and check it with the validators |
| Experiment base | [experiments/](experiments/) · [sample records](examples/experiment-run/README.md) | Trace and evaluation formats, plus validation and summary scripts |

## What we know so far

DAT publishes what was confirmed separately from what is still unknown.

| Subject | Confirmed | Still unknown |
|---|---|---|
| [EXP-001: T0 vs T1](experiments/EXP-001-t0-vs-t1/README.md) (18 runs, 9 pairs) | Across three scenarios, T0 and T1 both reached 100% task success. T1 used 2.21× as many tokens on average. T0 was kept for these conditions ([decision](experiments/EXP-001-t0-vs-t1/DECISION.md)) | The effect on hard tasks where T0 fails, and on other models and runtimes |
| [Adoption in an external project](docs/DOGFOODING.md) | Validation passed on the PR and on main after merge | The effect on productivity |

EXP-001 ran T0 and T1 repeatedly with the task, runtime, model and effort held fixed, and evaluated regression, human intervention, tokens, latency, topology adherence and verifier false accepts alongside task success. DAT's policy is to also evaluate the **marginal contribution of individual capabilities** such as roles, skills and verifiers through paired ablation. Being invoked is not evidence of effectiveness. [Experiment protocol](docs/EXPERIMENTS.md#capability-level-ablation) · [Metrics](docs/METRICS.md#capability-contribution)

## Current status

DAT is currently **gathering evidence**, not expanding the specification. The EXP-001 pilot has finished its runs and result review.

- Runs: **18 / 18 accepted; 9 / 9 pairs** ([Issue #15](https://github.com/s977043/dynamic-agent-topology/issues/15))
- Decision: **PILOT COMPLETE — Keep T0** ([DECISION.md](experiments/EXP-001-t0-vs-t1/DECISION.md))
- Feature Freeze: **COMPLETED** (the revision 3 experiment snapshot is retained; [freeze policy](experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md))
- New topologies, routing extensions, and Research/Production profile design: **research candidates evaluated one by one**, not adopted

The procedures used to execute and record the EXP-001 runs are kept in [EXP-001 Execution Handoff](docs/EXP-001_EXECUTION.md) and [Artifact Capture Guide](docs/EXP-001_ARTIFACT_CAPTURE.md).

## How evidence is handled

DAT separates source claims from DAT interpretations and implementation decisions.

Source references and adoption state are recorded in [knowledge/sources.yaml](knowledge/sources.yaml). A source with an empty `adopted` list may be reviewed and tracked without being adopted into current DAT contracts. See [Research Notes](knowledge/research/README.md) for tracked candidates, evidence boundaries, and the research-proposal intake path.

## Get involved

Sharing what happened when you tried DAT is the most useful contribution, including cases that did not work or where a larger team made no difference. Pick the matching [Issue Form](https://github.com/s977043/dynamic-agent-topology/issues/new/choose).

- **First use feedback** — a first impression or a stumbling block
- **Usage or adoption question** — help with using or adopting DAT ([SUPPORT.md](SUPPORT.md))
- **Bug report** — a defect in the specification, validators, examples or documentation
- **Proposal / Research or design proposal** — a change motivated by a concrete problem or by research

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community standards.

Do not disclose sensitive vulnerabilities in a public issue. Follow [SECURITY.md](SECURITY.md) instead.

## Citation

If you use DAT in research or published engineering work, cite it with [CITATION.cff](CITATION.cff), also available from "Cite this repository" on GitHub.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for published versions and unreleased changes on `main`.

## License

MIT
