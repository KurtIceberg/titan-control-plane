# 合体泰坦系统 Repair Proposal Generator v0.3

Status: repo-local draft generator; no execution
Scope: turn Self-Health Radar warnings into non-executing repair proposals
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_SELF_HEALTH_RADAR_V0_2.md`, `outputs/reports/titan-self-health-radar-v0.2.json`
Runtime boundary: no repair patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Repair Proposal Generator v0.3 is the next safe layer after the Self-Health Radar.

It does one thing:

> Turn health warnings into draft repair proposals with scope, risk, verification, rollback, and approval requirements.

It does **not** fix anything by itself.

## 2. Inputs

The generator reads only approved repo-local evidence:

- Titan self-evolution protocol v0.1
- Titan self-health radar v0.2 doc and generated JSON report
- Harness control-plane artifacts as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The generator writes:

- JSON: `outputs/reports/titan-repair-proposal-generator-v0.3.json`
- Markdown: `outputs/reports/titan-repair-proposal-generator-v0.3.md`

Each proposal records:

- target domain and trigger
- problem statement and target outcome
- scope and non-goals
- risk level and proposal mode
- approval requirement
- verification plan
- rollback plan
- stop conditions
- evidence refs

## 4. Permission Level

v0.3 is **L1 / Diagnose + Draft**.

It may:

- inspect the radar report;
- classify repair candidates;
- write repo-local report artifacts.

It may not:

- apply repairs;
- create repair patches;
- mutate Hermes runtime/profile/config;
- restart services;
- send Telegram;
- write formal Obsidian archives;
- commit changes;
- approve itself.

## 5. Definition Of Done

v0.3 is done when:

- this document exists;
- `.harness/templates/titan-repair-proposal-generator.json` defines the report shape;
- `docs/examples/acp/titan-repair-proposal-generator-v0-3-task-pack.json` defines the bounded task pack;
- `scripts/titan_repair_proposal_generator.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify proposals stay non-executing;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 6. Stop Line

The generator drafts proposals only.

It does not execute repairs, restart anything, send messages, read secrets/private data, commit changes, or approve its own recommendations.

The next possible slice after v0.3 is the sandbox patch lane.
