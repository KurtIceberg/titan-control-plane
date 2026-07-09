# 合体泰坦系统 Verified Candidate Review Lane v0.5

Status: repo-local review draft; no execution
Scope: consolidate sandbox patch candidates into human-reviewable verified-candidate packets
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_SANDBOX_PATCH_LANE_V0_4.md`, `outputs/reports/titan-sandbox-patch-lane-v0.4.json`
Runtime boundary: no patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no archive, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Verified Candidate Review Lane v0.5 is the last fully non-executing Titan slice before any human-gated apply flow.

It answers one question:

> Is the sandbox candidate packet complete, internally consistent, and ready for Kurt to review as a verified candidate?

“Verified” here means evidence is consolidated and review-ready. It does **not** mean a live patch has been applied.

## 2. Inputs

The lane reads only approved repo-local artifacts:

- Titan self-evolution protocol v0.1
- Titan sandbox patch lane v0.4 report
- Supporting Harness control-plane docs as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The lane writes:

- JSON: `outputs/reports/titan-verified-candidate-review-v0.5.json`
- Markdown: `outputs/reports/titan-verified-candidate-review-v0.5.md`

Each review packet records:

- source sandbox candidate
- human-review focus
- evidence consolidation status
- approval requirement
- rollback plan
- next step
- evidence refs

## 4. Permission Level

v0.5 is **L3 / Review & Evidence Consolidation**.

It may:

- inspect the sandbox patch lane report;
- consolidate evidence into verified-candidate review packets;
- write repo-local report artifacts;
- prepare a human-review summary.

It may not:

- apply repairs;
- mutate Hermes runtime/profile/config;
- restart services;
- send Telegram;
- write formal Obsidian archives;
- commit changes;
- approve itself;
- execute a patch against live repo state.

## 5. Review Model

A verified-candidate packet should stay narrow:

1. select one sandbox candidate;
2. confirm the evidence bundle is complete;
3. keep all execution flags false;
4. make human review explicit;
5. preserve rollback and next-step boundaries.

The lane may reference a future human-gated apply slice, but it does not enact one.

## 6. Definition Of Done

v0.5 is done when:

- this document exists;
- `.harness/templates/titan-verified-candidate-review.json` defines the output shape;
- `docs/examples/acp/titan-verified-candidate-review-v0-5-task-pack.json` defines the bounded task pack;
- `scripts/titan_verified_candidate_review.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify review packets stay non-executing;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 7. Stop Line

The review lane consolidates evidence only.

It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.

The next safe slice after v0.5 is the human-gated apply lane.
