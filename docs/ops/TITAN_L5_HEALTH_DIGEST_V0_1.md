# Titan L5.3 Health Digest v0.1

Updated: 2026-06-25
Status: manual digest baseline
Scope: summarize current Titan/Harness state and recent L5 audit ledger metadata

## Plain Verdict

L5.3 gives Titan a manual health digest: it reads the metadata-only L5 audit ledger, gathers current Titan/Harness health summaries, writes a repo-local digest, and stops. It executes no actions.

## Runner

```bash
python3 scripts/titan_l5_health_digest.py --format json
python3 scripts/titan_l5_health_digest.py --format markdown
```

Default outputs:

- `outputs/reports/titan-l5-health-digest-v0.1.json`
- `outputs/reports/titan-l5-health-digest-v0.1.md`

Use `--no-write` for stdout-only smoke.

## Inputs

- Current Titan health summary.
- Current repair proposal summary.
- Current approval-card summary.
- Current Harness Control Tower summary.
- Recent metadata rows from `outputs/reports/titan-l5-audit-ledger.jsonl`.

The digest does not read secrets, raw logs, raw sessions, memory databases, private Telegram content, or production rows.

## Digest Contents

- Current health color/score.
- Current proposal and approval-card counts.
- Control Tower status and dirty-worktree count.
- Recent ledger status counts.
- Recent stop-reason counts.
- Recent action count totals.
- Warnings, if health is non-green or ledger rows are malformed/missing.

## Boundary

L5.3 does not create daemon/cron/scheduler/runtime-hook behavior. It does not execute checks/actions, widen allowlists, self-approve, create/apply patches, mutate runtime/config, send Telegram, restart services, read private data, backup/restore/cloud sync, commit, or archive.
