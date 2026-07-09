# 合体泰坦系统 Apply Execution Lane v0.7

Status: repo-local receipt-template renderer; no execution
Scope: turn human-gated approval cards into non-executing apply-execution receipts
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_HUMAN_GATED_APPLY_LANE_V0_6.md`, `outputs/reports/titan-human-gated-apply-v0.6.json`
Runtime boundary: no patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no archive, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Apply Execution Lane v0.7 is the preflight receipt layer after the human-gated approval card.

It answers one question:

> What execution evidence would a future approved Titan apply need to carry, without actually applying anything now?

It does **not** execute the patch.

## 2. Inputs

The lane reads only approved repo-local artifacts:

- Titan self-evolution protocol v0.1
- Titan human-gated apply lane v0.6 report
- Supporting Harness control-plane docs as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The lane writes:

- JSON: `outputs/reports/titan-apply-execution-v0.7.json`
- Markdown: `outputs/reports/titan-apply-execution-v0.7.md`

Each apply-execution receipt records:

- source approval card
- requested apply action
- execution authorization snapshot
- blank execution evidence envelope
- rollback plan
- next step
- evidence refs

## 4. Permission Level

v0.7 is **L5 / Apply Receipt Draft**.

It may:

- inspect the human-gated apply report;
- render apply-execution receipt templates;
- validate filled receipt evidence shapes;
- write repo-local report artifacts.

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

An apply-execution receipt should stay narrow:

1. select one approval card;
2. record the exact apply intent;
3. keep all execution fields false or blank in the template;
4. require explicit Kurt approval before any future execution lane;
5. preserve rollback and stop-line boundaries.

The lane may reference a future apply execution slice, but it does not enact one.

## 6. Definition Of Done

v0.7 is done when:

- this document exists;
- `.harness/templates/titan-apply-execution.json` defines the output shape;
- `docs/examples/acp/titan-apply-execution-v0-7-task-pack.json` defines the bounded task pack;
- `scripts/titan_apply_execution.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify receipts stay non-executing;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 7. Stop Line

The apply lane prepares evidence only.

It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.

The next safe slice after v0.7 is the review-packet lane.
