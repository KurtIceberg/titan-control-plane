# Titan L5.0 Routine Evolution Autopilot v0.1

Updated: 2026-06-24
Status: design-only baseline
Scope: bounded routine evolution protocol for the 合体泰坦系统

## Plain Verdict

L5 can be opened only as **bounded routine evolution**, not as full autonomous self-healing.

This v0.1 design authorizes no daemon, no runtime mutation, no Telegram send, no restart, no commit, no archive, no backup/restore, no cloud sync, and no self-approval. It defines the future lane and its stop lines.

## Position in the Permission Ladder

| Level | Meaning | Current status |
|---|---|---|
| L0 | Observe status/health | Open |
| L1 | Diagnose and propose | Open |
| L2 | Sandbox candidate patch | Gated |
| L3 | Verified candidate/review packet | Gated |
| L4 | Human-gated apply/limited action | Open only through explicit Kurt approval |
| L5.0 | Bounded routine evolution autopilot | Design-only in this slice |

## L5.0 Definition

L5.0 means Titan may repeatedly run a narrow, pre-approved routine loop:

```text
schedule or manual trigger
  -> observe current repo-local Titan/Harness state
  -> classify health/risk
  -> generate proposal/card/review evidence
  -> run only allowlisted validation checks when approval rules allow
  -> emit audit packet
  -> stop before mutation/apply/restart/commit/archive
```

## Allowed Future Routine Classes

These classes may be considered for later implementation, but are not executable in this v0.1 design slice:

1. `routine_status_digest`: collect repo-local Titan/Harness status summaries.
2. `routine_health_radar_refresh`: refresh health summaries without private data.
3. `routine_proposal_refresh`: regenerate repair proposals from non-green domains.
4. `routine_approval_card_refresh`: regenerate non-approving approval cards.
5. `routine_validation_smoke`: run exact allowlisted local checks similar to Titan MCP v0.4.
6. `routine_review_packet_draft`: draft a human review packet without applying repairs.
7. `routine_experience_absorption_draft`: draft skill/doc lessons for human review.

## Hard Stop Lines

L5.0 must stop and require fresh Kurt approval before any of:

- Hermes runtime/profile/config mutation.
- Gateway/profile/service restart.
- Telegram send, DM fallback, specialist @mention, or broadcast.
- Secret, `.env`, credential, API key, token, private key, raw log, raw session, memory DB, TencentDB, production DB, or private Telegram content read.
- Patch application, repair application, migration, cleanup, deletion, backup, restore, cloud/offsite sync, production mutation.
- Commit, push, release, deploy, archive, or formal Obsidian archive write.
- Self-approval, approval escalation, widening allowlist, or modifying this protocol.

## Minimum Implementation Gates for a Later L5.0 Executor

Before L5.0 is executable, a later slice must add all of:

- exact action allowlist mapped to fixed argv arrays or deterministic Python functions;
- per-action risk category and rollback plan;
- audit log with request id, action ids, inputs, outputs, side-effect flags, and stop reason;
- kill switch checked before and after every action;
- time/action/token budget;
- stale-context guard;
- diff and dirty-worktree guard;
- no self-approval invariant;
- contract tests for allow, reject, timeout, rollback metadata, and secret redaction;
- explicit Kurt approval naming the exact executable scope.

## Design Boundary

This v0.1 design creates documentation, template, task pack, and contract tests only. It does not add a cron job, daemon, MCP execution tool, runtime hook, agent loop, or scheduler.
