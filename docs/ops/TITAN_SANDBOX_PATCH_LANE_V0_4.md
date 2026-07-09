# 合体泰坦系统 Sandbox Patch Lane v0.4

Status: repo-local sandbox-candidate draft; no execution
Scope: convert non-green repair proposals into sandbox-only patch candidate outlines
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, `docs/ops/TITAN_REPAIR_PROPOSAL_GENERATOR_V0_3.md`, `outputs/reports/titan-repair-proposal-generator-v0.3.json`
Runtime boundary: no patch application, no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no archive, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Sandbox Patch Lane v0.4 is the first place where a repair proposal becomes a candidate patch outline.

It answers one question:

> What is the smallest safe patch shape we would test in an isolated sandbox if Kurt later approved it?

It does not apply the patch.

## 2. Inputs

The lane reads only approved repo-local artifacts:

- Titan self-evolution protocol v0.1
- Titan repair proposal generator v0.3 report
- Supporting Harness control-plane docs as evidence refs only

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production rows or unapproved backup data

## 3. Output Contract

The lane writes:

- JSON: `outputs/reports/titan-sandbox-patch-lane-v0.4.json`
- Markdown: `outputs/reports/titan-sandbox-patch-lane-v0.4.md`

Each sandbox candidate records:

- source proposal and source domain
- candidate patch outline
- sandbox mode and approval requirement
- planned verification commands
- rollback plan and stop conditions
- evidence refs

## 4. Permission Level

v0.4 is **L2 / Sandbox Patch Outline**.

It may:

- read the v0.3 proposal report;
- draft sandbox patch candidate outlines;
- write repo-local report artifacts;
- describe isolated worktree verification.

It may not:

- apply repairs;
- mutate Hermes runtime/profile/config;
- restart services;
- send Telegram;
- write formal Obsidian archives;
- commit changes;
- approve itself;
- execute a patch against live repo state.

## 5. Lane Model

A sandbox candidate outline should stay narrow:

1. select one repair proposal;
2. describe the smallest candidate patch shape;
3. keep all execution flags false;
4. require fresh Kurt approval before any later execution slice;
5. preserve a rollback plan and verification plan.

The lane may describe an isolated worktree or sandbox, but only as a candidate path. It does not create or apply the actual diff.

## 6. Definition Of Done

v0.4 is done when:

- this document exists;
- `.harness/templates/titan-sandbox-patch-lane.json` defines the output shape;
- `docs/examples/acp/titan-sandbox-patch-lane-v0-4-task-pack.json` defines the bounded task pack;
- `scripts/titan_sandbox_patch_lane.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the new artifacts;
- focused contract tests verify candidate outlines stay sandbox-only;
- `python3 scripts/check_harness.py`, focused tests, and `git diff --check` pass.

## 7. Stop Line

The sandbox lane may outline a candidate patch, but it does not execute one.

It does not create runtime side effects, commit changes, restart services, send Telegram messages, read secrets/private data, or self-approve a patch.

The next safe slice after v0.4 is the verified-candidate review lane.
