# 合体泰坦系统 Human-Gated Apply Lane v0.6

Status: repo-local approval draft; no execution
Scope: turn verified-candidate review packets into a human approval card and apply gate
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_VERIFIED_CANDIDATE_REVIEW_LANE_V0_5.md`, `outputs/reports/titan-verified-candidate-review-v0.5.json`
Runtime boundary: no patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no archive, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Human-Gated Apply Lane v0.6 is the first Titan slice that can request permission to apply a verified candidate, but it still does not apply anything on its own.

It answers one question:

> Is the verified candidate ready to be presented as a human approval card for a future apply action?

This lane renders the approval surface. It does **not** execute the patch.

## 2. Inputs

The lane reads only approved repo-local artifacts:

- Titan self-evolution protocol v0.1
- Titan verified candidate review lane v0.5 report
- Supporting Harness control-plane docs as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The lane writes:

- JSON: `outputs/reports/titan-human-gated-apply-v0.6.json`
- Markdown: `outputs/reports/titan-human-gated-apply-v0.6.md`

Each approval card records:

- source verified candidate
- requested action
- approval requirement
- decision options
- rollback plan
- next step
- evidence refs

## 4. Permission Level

v0.6 is **L4 / Human-Gated Apply Draft**.

It may:

- inspect the verified-candidate review report;
- render approval cards and apply-gate summaries;
- write repo-local report artifacts;
- prepare a human decision surface.

It may not:

- apply repairs;
- mutate Hermes runtime/profile/config;
- restart services;
- send Telegram;
- write formal Obsidian archives;
- commit changes;
- approve itself;
- execute a patch against live repo state.

## 5. Apply Model

A human-gated apply card should stay narrow:

1. select one verified candidate;
2. show the exact apply intent;
3. keep all execution flags false;
4. require explicit Kurt approval;
5. preserve rollback and next-step boundaries.

The lane may reference the future apply execution slice, but it does not enact one.

## 6. Definition Of Done

v0.6 is done when:

- this document exists;
- `.harness/templates/titan-human-gated-apply.json` defines the output shape;
- `docs/examples/acp/titan-human-gated-apply-v0-6-task-pack.json` defines the bounded task pack;
- `scripts/titan_human_gated_apply.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify approval cards stay non-executing;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 7. Stop Line

The apply lane requests permission only.

It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.

The next safe slice after v0.6 is the apply execution lane, and that lane still requires Kurt's explicit approval before any side effect.
