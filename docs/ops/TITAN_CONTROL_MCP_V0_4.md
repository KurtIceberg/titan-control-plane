# Titan Control MCP v0.4

Updated: 2026-06-24
Status: packaged as a human-approved limited-action MCP slice
Goal: allow MCP clients to run a tiny set of safe repo-local validation actions only after explicit Kurt approval is supplied in the tool call

## Plain Verdict

Titan Control MCP v0.4 extends v0.3 with one new tool:

```text
titan_limited_action
```

The tool can execute exact allowlisted repo-local checks over the same stdio-only MCP transport. All non-action status/report tools remain read-only. It cannot execute arbitrary shell, cannot mutate Hermes runtime, cannot restart services, cannot send Telegram messages, cannot read secrets/private data, cannot create patches, cannot apply repairs, and cannot commit/archive.

## v0.4 Tool Surface

| Tool | Purpose | Mutates runtime |
|---|---|---|
| `titan_status` | Summarize Titan closed-loop, health, and control tower state | No |
| `titan_progress` | Return progress percentage, progress bar, and stage list | No |
| `titan_health_check` | Return Titan self-health radar summary | No |
| `titan_repair_proposal` | Generate non-executing draft repair proposals | No |
| `titan_approval_card` | Generate non-approving approval cards | No |
| `titan_limited_action` | Execute exact allowlisted repo-local checks after valid approval | No runtime mutation |
| `harness_control_tower` | Return Harness Control Tower read-only summary | No |
| `titan_review_packet` | Return current Titan review-packet summary | No |

## Initial Allowlist

| Action ID | Fixed command |
|---|---|
| `harness_check` | `python3 scripts/check_harness.py` |
| `titan_status_smoke` | `python3 scripts/titan_control_mcp.py --once titan_status` |
| `titan_approval_card_smoke` | `python3 scripts/titan_control_mcp.py --once titan_approval_card` |
| `titan_control_mcp_template_json_check` | `python3 -m json.tool .harness/templates/titan-control-mcp.json` |

The action ID maps to a fixed argv list in source code. User text is never interpolated into a shell command.

## Approval Requirement

Execution requires all of:

- `execute: true`;
- `approval.approved: true`;
- `approval.approved_by: Kurt` or `Kurt Iceberg`;
- `approval.approval_scope` contains `titan-control-mcp-v0.4`;
- `approval.allowed_action_ids` contains every requested action;
- all requested actions are in the built-in allowlist;
- allowlist validation has no failures.

If any requirement fails, the tool returns `execution_enabled: false` and executes zero actions.

## Stop Line

v0.4 is not a repair executor. It may run allowlisted validation/smoke checks only. Patch creation, repair application, runtime mutation, Telegram send, service restart, secret/private-data read, backup/restore, cloud/offsite sync, commit, and archive remain forbidden unless a later protocol and fresh Kurt approval explicitly allow them.
