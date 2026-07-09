# Titan L5.1 Routine Evolution Runner v0.1

Updated: 2026-06-24
Status: manual runner baseline
Scope: bounded, manually triggered routine evolution audit packet

## Plain Verdict

L5.1 gives Titan a **manual heartbeat**: one command can observe current Titan/Harness state, regenerate proposals/cards, optionally run exact allowlisted repo-local checks after explicit Kurt approval flags, write an audit packet, and stop before mutation.

This is not an always-on autopilot. It creates no daemon, cron job, scheduler, runtime hook, Telegram sender, repair executor, commit/archive lane, or self-approval path.

## Runner

```bash
python3 scripts/titan_l5_routine_evolution_runner.py --format json
python3 scripts/titan_l5_routine_evolution_runner.py --format markdown
```

Default behavior writes repo-local audit packets:

- `outputs/reports/titan-l5-routine-evolution-runner-v0.1.json`
- `outputs/reports/titan-l5-routine-evolution-runner-v0.1.md`

Use `--no-write` for stdout-only smoke.

## Optional Allowlisted Checks

Checks execute only with explicit approval flags:

```bash
python3 scripts/titan_l5_routine_evolution_runner.py \
  --execute-checks \
  --approved-by Kurt \
  --approval-scope titan-l5-routine-evolution-runner-v0.1
```

Initial fixed allowlist:

| Action ID | Fixed argv |
|---|---|
| `harness_check` | `python3 scripts/check_harness.py` |
| `titan_control_status_smoke` | `python3 scripts/titan_control_mcp.py --once titan_status` |
| `l5_runner_template_json_check` | `python3 -m json.tool .harness/templates/titan-l5-routine-evolution-runner.json` |

User text is never interpolated into shell. Action IDs map to fixed argv arrays in source code.

## Routine Loop

```text
manual trigger
  -> observe Titan/Harness health
  -> regenerate repair proposals
  -> regenerate approval cards
  -> optionally run approved allowlisted checks
  -> write audit packet
  -> stop before mutation/apply/restart/commit/archive
```

## Stop Lines

L5.1 must stop before:

- Hermes runtime/profile/config mutation;
- gateway/profile/service restart;
- Telegram send, DM fallback, specialist @mention, or broadcast;
- secret, `.env`, credential, API key, token, private key, raw log, raw session, memory DB, TencentDB, production DB, or private Telegram content read;
- patch creation, repair application, migration, cleanup, deletion, backup, restore, cloud/offsite sync, production mutation;
- commit, push, release, deploy, archive, or formal Obsidian archive write;
- self-approval, approval escalation, allowlist widening, daemon/cron/scheduler/runtime-hook creation.

## Boundary

L5.1 opens a manual, auditable routine evolution runner only. It does not open autonomous L5 execution.
