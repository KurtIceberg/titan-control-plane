# Titan Control MCP v0.1

Updated: 2026-06-24
Status: packaged as a read-only control-plane MCP slice
Goal: expose Titan/Harness status to MCP clients without granting mutation power

## Plain Verdict

Titan Control MCP v0.1 packages the Titan control surface as a local stdio MCP server. It is intentionally read-only:

1. list safe Titan control tools;
2. return Titan closed-loop status;
3. return Titan progress and stage rollup;
4. return Titan self-health radar summary;
5. return Harness Control Tower summary;
6. return Titan review-packet summary;
7. reject all unknown tools and any execution-like request.

## v0.1 Scope

This slice authorizes only a repo-local MCP interface over existing Harness/Titan artifacts:

- no network server;
- no daemon registration;
- no runtime Hermes mutation;
- no Telegram send;
- no service restart;
- no commit/archive permission;
- no secret, raw log, raw session, memory DB, TencentDB row, private Telegram content, backup, restore, or cloud/offsite sync access.

## Tool Surface

| Tool | Purpose | Mutates state |
|---|---|---|
| `titan_status` | Summarize Titan closed-loop, health, and control tower state | No |
| `titan_progress` | Return progress percentage, stage list, and progress bar | No |
| `titan_health_check` | Return Titan self-health radar summary | No |
| `harness_control_tower` | Return Harness Control Tower read-only summary | No |
| `titan_review_packet` | Return current Titan review-packet summary | No |

## MCP Transport

The server is stdio-only:

```bash
python3 scripts/titan_control_mcp.py
```

Developer smoke helpers:

```bash
python3 scripts/titan_control_mcp.py --list-tools
python3 scripts/titan_control_mcp.py --once titan_status
python3 scripts/titan_control_mcp.py --once titan_progress
```

## Permission Boundary

Titan Control MCP v0.1 is a control-tower interface, not an autopilot. It must keep these flags false:

- `mutates_hermes_runtime`
- `writes_notes`
- `sends_telegram`
- `restarts_services`
- `reads_private_data`
- `backup_or_restore`
- `cloud_or_offsite_sync`
- `commits_changes`
- `archive_permission_granted`
- `creates_candidate_patches`
- `creates_review_packets`
- `applies_repairs`
- `executes_patch_actions`

## Future Versions

- v0.2 may add non-executing repair-proposal generation.
- v0.3 may add approval-card generation.
- v0.4 may expose strictly allowlisted human-approved execution requests.

All future execution-capable versions require fresh Kurt approval and Harness stop lines.
