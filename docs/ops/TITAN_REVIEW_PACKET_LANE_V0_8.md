# 合体泰坦系统 Review Packet Lane v0.8

Status: repo-local review-packet draft; no archive
Scope: consolidate Titan apply-execution receipts into human-reviewable archive-readiness packets
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_APPLY_EXECUTION_LANE_V0_7.md`, `outputs/reports/titan-apply-execution-v0.7.json`
Runtime boundary: no patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no archive, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Review Packet Lane v0.8 is the final Titan slice in the current chain.

It answers one question:

> What archive-readiness evidence exists after the apply-execution receipts, without authorizing archive or execution?

It does **not** archive or commit anything.

## 2. Inputs

The lane reads only approved repo-local artifacts:

- Titan self-evolution protocol v0.1
- Titan apply execution lane v0.7 report
- Supporting Harness control-plane docs as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The lane writes:

- JSON: `outputs/reports/titan-review-packet-v0.8.json`
- Markdown: `outputs/reports/titan-review-packet-v0.8.md`

Each review packet records:

- source receipt and source approval card
- archive readiness status
- review checklist and review findings
- rollback plan
- next step
- evidence refs

## 4. Permission Level

v0.8 is **L5 / Review Packet Draft**.

It may:

- inspect the apply-execution report;
- consolidate evidence into review packets;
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

## 5. Packet Model

A review packet should stay narrow:

1. select one apply-execution receipt;
2. record the exact source receipt and approval card;
3. keep archive-ready and permission flags false until evidence is complete;
4. require explicit Kurt review before any archive claim;
5. preserve rollback and stop-line boundaries.

The lane may reference a future archive step, but it does not enact one.

## 6. Definition Of Done

v0.8 is done when:

- this document exists;
- `.harness/templates/titan-review-packet.json` defines the output shape;
- `docs/examples/acp/titan-review-packet-v0-8-task-pack.json` defines the bounded task pack;
- `scripts/titan_review_packet.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify review packets stay non-executing;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 7. Stop Line

The review packet lane summarizes evidence only.

It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve archive.

The next safe step after v0.8 is manual archive review, followed by any separate experience-absorption planning Kurt wants.
