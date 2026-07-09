# Titan L5.2 Kill Switch + Audit Ledger v0.1

Updated: 2026-06-25
Status: safety layer for the manual L5.1 runner
Scope: kill switch, run id, budget guard, and append-only audit ledger

## Plain Verdict

L5.2 adds brakes and a black box to Titan's manual heartbeat.

Every L5.1 runner invocation now gets a `run_id`, checks `.harness/titan/kill-switch.json`, applies an action budget, appends a JSONL audit ledger record, and stops before mutation. If the kill switch is enabled or malformed, allowlisted checks execute zero actions.

## Files

| File | Purpose |
|---|---|
| `.harness/titan/kill-switch.json` | Human-editable repo-local kill switch; default `enabled=false` |
| `outputs/reports/titan-l5-audit-ledger.jsonl` | Append-only runtime audit ledger, ignored artifact output |
| `scripts/titan_l5_routine_evolution_runner.py` | Manual runner with kill switch and ledger support |
| `.harness/templates/titan-l5-kill-switch-audit-ledger.json` | Safety-layer template |

## Kill Switch Semantics

- Missing kill-switch file: default disabled.
- Valid `enabled=false`: allow manual audit and approved checks.
- Valid `enabled=true`: block allowlisted checks; actions executed = 0.
- Malformed file: fail closed as enabled.

## Audit Ledger Semantics

Each runner call appends one JSONL row containing only metadata:

- `run_id`
- `protocol_id`
- `safety_layer_id`
- `status`
- `stop_reason`
- kill switch state
- approval validity
- action counts
- side-effect flags

The ledger does not store secrets, raw logs, sessions, memory DB contents, private Telegram content, or full command output.

## Budget Guard

The runner enforces a maximum action count through `--max-actions` before allowlisted checks can execute. Budget failure executes zero checks and records `checks_rejected_budget_exceeded`.

## Boundary

L5.2 does not create daemon/cron/scheduler/runtime-hook behavior. It does not widen allowlists, self-approve, create/apply patches, mutate runtime/config, send Telegram, restart services, read private data, backup/restore/cloud sync, commit, or archive.
