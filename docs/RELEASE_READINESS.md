# Release readiness

Use this checklist to decide whether a DAT revision is ready to become a published release.

A release is a **distribution boundary**, not evidence that an experiment succeeded. EXP-001 results and release readiness are reviewed independently.

## Source of truth

This document is the operational release checklist. `CHANGELOG.md` records user-visible change history, `CITATION.cff` records citation metadata, and Git tags / GitHub Releases define the published immutable boundary.

If these sources disagree, stop publication and reconcile them before creating or moving any release reference.

## Who publishes

An agent may fill in the publication date, merge the release PR, create the new version tag, publish the GitHub Release, and verify the result under the HOTL conditions in `docs/AGENT_HARNESS.md` (the source of truth), but only after a human approves that version.

**Per-version approval.** The agent asks a y/N question that shows the version and the release PR head SHA; a human answers y. The agent records the approval (version, head SHA, time, who answered) in the release PR before merging. If the head changes after approval with anything other than the publication date, the approval is void and must be obtained again. This approval exists because GitHub protection cannot yet enforce approval by another actor (the current plan cannot evaluate rulesets), so the same actor could otherwise arrange its own reviews and publish. Revisit it when protection can enforce that.

**Before merge:**

- the per-version approval is valid and recorded in the release PR;
- the final release PR head passes the Evidence gate;
- two independent reviews, in sessions other than the one that created the PR and at least one by a different model, cover completeness (records match the candidate diff) and publish-readiness; neither has unresolved required findings;
- after the reviewed head, the only change is filling in the actual publication date (`CHANGELOG.md` heading and `CITATION.cff` `date-released`), confirmed with `git diff <reviewed head>..<final head>`;
- no other PR is merged while the release PR is open;
- the release PR base has not moved from the content candidate (or from a later commit included in what was approved);
- the Compatibility boundary check finds no breaking change.

**Before creating the tag:**

- the release commit's required `main` checks succeed;
- a Scorecard run on the release commit itself succeeds (an agent may not use an earlier Scorecard result; see Scorecard evidence);
- the tag to create is new and no existing tag is moved;
- `git diff <approved head> <release commit>` shows that the release commit's tree differs from the approved head's tree only in the publication date (`CHANGELOG.md` heading and `CITATION.cff` `date-released`), and the result is recorded in the release PR. With a squash merge the trees still match when the base has not moved. On any other difference, STOP: create neither the tag nor the GitHub Release, and do not publish until a new review and a new human approval; follow Publication failure.

**After publication:**

- the tag and GitHub Release point to the release commit, and README, `CHANGELOG.md`, and `CITATION.cff` describe the same version;
- every Publication gate item is recorded in the release PR.

A human publishes instead when the release contains breaking changes (a major version from 1.0.0 on, the first 1.0.0, or a 0.x version with breaking changes), involves the Feature Freeze, or the release PR is a rule-change PR. Moving or deleting an existing tag and deleting a GitHub Release stay human-only. On any anomaly, follow Publication failure.

Changing the authority rules (this section and Compatibility boundary), Evidence gate, Publication gate, or Publication failure in this document is a rule change: a human merges it, as defined in `docs/AGENT_HARNESS.md`.

## Compatibility boundary

The public contract of a release is:

- the JSON Schemas in `schemas/`;
- the inputs, outputs, and exit codes of the validators and CLIs in `scripts/`;
- the specification: `topologies/`, `roles/`, `policies/`, `baselines/`, and the RunObservation decision rules in `docs/RUN_OBSERVATION_DESIGN.md` (including the `topologyEquivalent` criteria);
- the distributed skills in `skills/` and the plugin packaging in `.claude-plugin/` and `.codex-plugin/`.

A change to the public contract is breaking when, for example, it:

- rejects input that was previously accepted (a new required field, a narrower enum or pattern, a new validator rejection);
- removes or renames a field, file, skill, command, or option;
- changes the meaning of an existing field, value, topology, role, or decision rule, so the same record or spec is classified or interpreted differently;
- changes an exit code or output that callers may depend on.

Additive changes that keep every previously valid input valid with the same meaning are not breaking. Record the judgement and its basis in the release PR. When it cannot be determined whether a change is breaking, STOP and let a human decide.

## Release identities

Keep two revisions distinct:

- **Content candidate** — the exact `main` commit reviewed to decide whether the accumulated product/specification changes deserve a release and what version boundary they imply.
- **Release commit** — the commit produced after the release PR is merged. This is the only commit that may receive the new version tag.

The release PR changes metadata such as `CHANGELOG.md` and `CITATION.cff`, so the release commit will normally differ from the content candidate. Do not use these terms interchangeably.

## Candidate selection

Before opening a release PR:

- record the exact content-candidate SHA;
- compare it with the previous published release, or with the documented historical content point when no release exists yet;
- choose the version from the user-visible compatibility/change boundary, not from commit count;
- confirm `CHANGELOG.md` accurately describes the candidate;
- confirm no frozen experiment input or evaluation semantic was changed unintentionally.

### Current release line

`v0.3.0`, `v0.4.0`, `v0.4.1`, `v0.5.0`, `v0.6.0`, `v0.7.0`, and `v0.8.0` are published; `v0.4.0` points to release commit `f43e83e` (PR #264), `v0.4.1` points to release commit `4475b30` (PR #267), `v0.5.0` points to release commit `2144faf` (PR #283), `v0.6.0` points to release commit `efc4e66` (PR #317), `v0.7.0` points to release commit `ffee057` (PR #327), and `v0.8.0` points to release commit `d693b98` (PR #359). The previous boundary for the next release is `v0.8.0`. The next version must be decided in the release PR from the actual candidate diff and the project's evolving compatibility policy; no next version is pre-selected.

Do not publish `v0.2.1` from current `main`. If the historical `0.2.1` release is ever published, its tag must point to the historical content point documented in `CHANGELOG.md`.

## Evidence gate

### Content candidate

The content candidate should have a healthy `main` baseline before release work starts. Record the SHA and relevant successful CI/security evidence used for the version decision.

### Release PR head

The exact release PR head must have successful:

- `spec-lint / validate`;
- `codeql / Analyze Python`.

If the release PR head changes after these checks, the earlier evidence belongs to the old SHA. Wait for the new head's checks before merging.

### Release commit

After merge, wait for the release commit's required `main` checks to complete successfully before creating the version tag. The tag must not be created from an earlier PR-head SHA.

### Scorecard evidence

Review OpenSSF Scorecard as supply-chain evidence. If the candidate or release PR changes workflows, dependencies, permissions, or other supply-chain posture, require a successful Scorecard run for the release commit before publication. Otherwise, when a human publishes, a recent successful scheduled/main result may be used when its revision and freshness are recorded in the release review. When an agent publishes, this option does not apply: a successful Scorecard run on the release commit is required.

A reviewer must verify that failed, cancelled, skipped, stale, or superseded workflow runs are not being treated as successful evidence.

These are pre-publication gates, including when a human publishes a breaking release. Human-only publication changes who performs the operation, not when the evidence is required. Required `main` checks must pass on the release commit before tagging; when release-commit Scorecard evidence is required, it must also pass before tagging, not as a follow-up after the tag or GitHub Release is published. The recent-result option above remains limited to human publication without supply-chain changes.

The Scorecard workflow (`.github/workflows/scorecard.yml`) runs on pushes to `main` and on its schedule, not on release PR heads. When release-commit Scorecard evidence is required, after merge, wait for the run whose head SHA equals the release commit, and record its URL and successful conclusion. A successful content-candidate or PR-head check does not substitute for this evidence. If the required run is missing, pending, or unsuccessful, keep publication pending and follow Publication failure.

## Metadata gate

The release PR should:

- move relevant entries from `Unreleased` into the chosen version section;
- keep README status/version wording consistent with the release; version-neutral README wording may remain version-neutral;
- add matching `version` and `date-released` to `CITATION.cff` when publication is being prepared;
- keep adoption status separate from experiment conclusions;
- record the content-candidate SHA, intended version, and version rationale in the PR description.

`date-released` must represent the actual publication date. Do not leave release metadata on `main` indefinitely if the corresponding tag and GitHub Release are not published.

## Release review record

The release PR or its review should make the following auditable:

| Field | Required evidence |
|---|---|
| Content candidate | exact SHA |
| Previous boundary | previous release tag or documented historical content point |
| Version | `X.Y.Z` plus rationale |
| Release PR head | exact SHA with successful required checks |
| Freeze impact | confirmation that frozen experiment semantics are unchanged, or explicit exception handling |
| Scorecard | relevant run/ref and why it is sufficiently fresh |
| Release commit | exact post-merge SHA |
| Publication | tag and GitHub Release matching the release commit |

Do not copy statuses from an older SHA into this record as if they applied to the current release revision.

## Publication gate

After the release PR is merged, treat the repository as **publication pending** until the tag and GitHub Release exist:

1. record the release commit SHA;
2. verify and record required `main` CI/security evidence for that exact commit according to the Evidence gate, including the required Scorecard evidence, **before tagging or publishing**;
3. create immutable tag `vX.Y.Z` at the release commit;
4. publish the matching GitHub Release from that tag;
5. verify README, `CHANGELOG.md`, `CITATION.cff`, tag, and GitHub Release describe the same version boundary.

Never move an existing published version tag to a different commit. Publish a new version instead.

## Publication failure

Keep the publication-pending interval short. If tag or GitHub Release publication cannot be completed:

- do not retarget an existing tag;
- do not claim the release is published;
- fix the publication blocker or revert/correct versioned metadata on `main`;
- document the interruption in the release PR or follow-up issue when it affects the public release boundary.

## EXP-001 boundary

EXP-001 is completed (Feature Freeze revision 3, decision **Keep T0** in PR #181; see `experiments/EXP-001-t0-vs-t1/pilot/FREEZE.md`), and its historical experiment inputs remain immutable. Publishing DAT does not imply that T1, a Verifier, or any other Topology/Capability has been proven effective.

Do not delay a repository release solely to manufacture a positive experiment result. Conversely, do not use a release to imply experimental validation that has not occurred.
