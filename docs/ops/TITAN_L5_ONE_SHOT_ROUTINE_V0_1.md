# Titan L5.7 One-Shot Routine v0.1

Updated: 2026-06-25
Status: human-approved one-shot routine
Scope: run a single bounded routine from fixed repo-local allowlist checks after explicit Kurt approval flags

## Plain Verdict

L5.7 is the first executable L5 slice, but only as a manual one-shot. Default mode executes zero actions. Execution requires explicit flags and can only run fixed allowlisted repo-local validation checks.

## Runner

Plan-only:

```bash
python3 scripts/titan_l5_one_shot_routine.py --format json
```

Approved one-shot example:

```bash
python3 scripts/titan_l5_one_shot_routine.py \
  --execute \
  --approved-by Kurt \
  --approval-scope titan-l5-one-shot-routine-v0.1 \
  --action-ids l5_runner_template_json_check
```

Outputs:

- `outputs/reports/titan-l5-one-shot-routine-v0.1.json`
- `outputs/reports/titan-l5-one-shot-routine-v0.1.md`
- `outputs/reports/titan-l5-one-shot-ledger.jsonl`

## Gates

- `--execute` must be set.
- `--approved-by` must be Kurt.
- `--approval-scope` must include `titan-l5-one-shot-routine-v0.1`.
- action ids must be fixed allowlist entries.
- `--max-actions` limits action count.
- kill switch must be disabled.

## Boundary

No arbitrary shell, no repair/apply, no runtime mutation, no Telegram, no restart, no private data, no backup/cloud, no commit/archive, no self-approval, and no allowlist widening.
