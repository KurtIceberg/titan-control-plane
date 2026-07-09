# 合体泰坦系统 Self-Health Radar v0.2

Status: v0.2 baseline draft
Scope: repo-local, read-only health radar for the 合体泰坦系统 self-evolution loop
Depends on: `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`, Harness Control Tower, Second Brain unified status panel
Runtime boundary: no Hermes runtime mutation, no Telegram send, no gateway/profile restart, no commit, no backup/restore, no cloud/offsite sync, no secret/private-data reads

## 1. Purpose

Self-Health Radar v0.2 is the first practical sense organ for the 合体泰坦系统.

It does not repair anything. It answers one question:

> Is the integrated Titan system healthy enough to continue working, and what kind of self-evolution proposal should be created next?

The radar is deliberately read-only. It observes the current repo-local control plane, existing status panels, and safe boundary flags, then emits a compact health report.

## 2. Inputs

The v0.2 radar reads only these approved surfaces:

- `docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md`
- `scripts/harness_control_tower.py` output
- `outputs/reports/hermes-system-status-panel-v1.json` as produced by the existing status panel generator
- `~/Projects/second-brain/evals/v1.7/unified-status-panel.json`
- Harness feature/progress state indirectly through Control Tower

It must not read:

- `.env`, tokens, API keys, private keys, credential stores
- raw Hermes sessions/logs/memory databases
- private Telegram content
- production SQLite rows
- cloud/offsite backups
- unapproved Obsidian formal archive write targets

## 3. Health Domains

| Domain | Meaning | Expected v0.2 behavior |
|---|---|---|
| `self_evolution_protocol` | Whether the v0.1 self-evolution constitution exists and contains L0-L5 / stop lines | Green if present and referenced |
| `harness_control_tower` | Whether Harness can still summarize the control plane | Green if Control Tower is ready |
| `hermes_system_panel` | Whether Hermes architecture/status cockpit is generated and read-only | Green if available, read-only, no risk gates open |
| `second_brain_obsidian` | Whether 黑曜石 × 第二大脑 chain is available | Green if current unified panel is green |
| `runtime_boundaries` | Whether risky permissions remain closed | Green if runtime, Telegram, service, backup, Gate G, private-read flags are false |
| `worktree_hygiene` | Whether repo state is clean or a bounded slice is in progress | Green if clean, yellow if current bounded docs/control slice is dirty |
| `repair_permission` | Whether the radar itself is only observing | Green if no repair patch, runtime mutation, or formal archive permission is granted |

## 4. Output Contract

The script emits:

- JSON: `outputs/reports/titan-self-health-radar-v0.2.json`
- Markdown: `outputs/reports/titan-self-health-radar-v0.2.md`

The JSON includes:

- `protocol_id`
- `overall_color`
- `overall_score`
- `health_domains`
- `self_evolution_permissions`
- `boundaries`
- `recommended_next_slice`
- `validation.errors` / `validation.warnings`
- source paths and evidence refs

## 5. Interpretation

- **Green**: the system is stable enough to continue normal bounded work.
- **Yellow**: work can continue, but the next slice should address the named warning.
- **Red**: stop and create a Harness task pack / approval card before any repair.

Dirty worktree does not automatically mean red. During an intentional bounded maintenance slice, dirty state is yellow and must be reported as in-progress evidence, not silently ignored.

## 6. Relationship To Self-Evolution Levels

Self-Health Radar v0.2 is an **L0 / Observe** capability.

It may:

- inspect approved status artifacts;
- classify health domains;
- recommend the next safe slice;
- write repo-local report artifacts under `outputs/reports/`.

It may not:

- create repair patches;
- modify Hermes runtime/profile/config;
- restart services;
- send Telegram messages;
- write formal Obsidian archives;
- commit changes;
- approve its own recommendations.

## 7. Recommended Next Slice

If v0.2 is green/yellow with no red domain, the next safe slice is:

> `titan-repair-proposal-generator-v0.3`

That future slice should turn radar warnings into non-executing repair proposals with scope, risk, verification plan, rollback plan, and required approval state.

## 8. Definition Of Done

Self-Health Radar v0.2 is done when:

- this document exists;
- `.harness/templates/titan-self-health-radar.json` defines the output shape;
- `docs/examples/acp/titan-self-health-radar-v0-2-task-pack.json` describes the bounded task pack;
- `scripts/titan_self_health_radar.py` emits JSON and Markdown reports;
- `scripts/check_harness.py` requires the artifacts;
- focused contract tests verify the radar remains read-only and non-repairing;
- Harness validation and contract tests pass.
