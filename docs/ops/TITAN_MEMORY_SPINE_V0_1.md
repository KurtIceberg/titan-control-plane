# Titan Memory Spine v0.1

Updated: 2026-07-07
Status: design + contract-check baseline
Scope: repo-local memory/evidence spine for Titan, Harness, and 第二大脑 evidence surfaces

## Plain Verdict

Titan Memory Spine v0.1 absorbs the useful EverOS pattern without importing the EverOS runtime: Markdown is the human-readable truth, SQLite is the queue/audit state, and every search index is rebuildable. It is an evidence spine, not a new Hermes production memory backend.

## Goals

- Keep Titan/Harness evidence readable, diffable, and reviewable as Markdown.
- Track event state, queue status, and audit metadata in SQLite-compatible records.
- Permit a future rebuildable search index without making it the source of truth.
- Preserve source-path provenance instead of copying private content.
- Provide a small event schema and checker before any runtime integration.

## Non-Goals

- No EverOS service import or always-on daemon.
- No replacement of Hermes hot memory or TencentDB memory.
- No reading raw Hermes sessions, logs, memory DBs, Telegram content, `.env`, tokens, or secrets.
- No automatic reflection/LLM merge of memories.
- No Obsidian formal archive write without fresh Kurt approval.
- No runtime/profile/config mutation, service restart, Telegram send, backup/restore, cloud sync, commit, or archive permission.

## Layer Model

```text
Harness/Titan source artifacts
        ↓
Markdown Truth Layer       source-of-truth, human-readable, diffable
        ↓
SQLite State/Audit         event queue, LSN, validation, failure state
        ↓
Rebuildable Index          keyword/vector/semantic indexes; disposable
        ↓
Control Tower / Health Radar / 第二大脑 read-only summaries
```

## v0.1 Event Contract

The contract lives in `.harness/templates/titan-memory-spine-event.schema.json` with one checked example at `docs/examples/acp/titan-memory-spine-event.example.json`.

Required event properties:

- `event_id`: stable event id such as `tms_20260707_001`.
- `scope`: `titan`, `harness`, `second-brain`, `obsidian`, or `hermes-runtime-sanitized`.
- `kind`: source artifact class such as `review_packet`, `health_radar_summary`, or `runtime_status_snapshot`.
- `source.path`: repo-local or approved external-status path reference; source content is not copied by default.
- `truth.markdown_path`: planned Markdown truth file path.
- `state`: SQLite-compatible queue/audit metadata.
- `index`: rebuildable index metadata.
- `privacy`: explicit false flags for private/session/log/memory/secret material.
- `execution_boundary`: explicit false flags for runtime mutation, sends, restarts, commits, cloud sync, repair application, and approval grant.

## Allowed v0.1 Inputs

- Harness task packs.
- Approval cards and execution receipts.
- Review packets.
- Health Radar summaries.
- Control Tower status summaries.
- 第二大脑/Obsidian status panels by path reference only.
- Sanitized runtime-status snapshots that already obey Harness private-data gates.

## Checker

```bash
python3 scripts/check_titan_memory_spine.py
python3 scripts/check_titan_memory_spine.py --format markdown
```

The checker is read-only. It validates the event schema/example, key doc anchors, and stop-line flags. It does not write reports, start services, read private data, or register runtime tools.

## Boundary

Titan Memory Spine v0.1 is a design/contract layer only. It authorizes no new runtime memory provider, no automatic ingestion, no reflection merge, no MCP tool, no daemon/cron/scheduler, no repair path, and no archive. Future slices must stay repo-local and draft-only until Kurt approves a concrete expansion.
