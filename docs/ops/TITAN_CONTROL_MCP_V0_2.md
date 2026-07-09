# Titan Control MCP v0.2

Updated: 2026-06-24
Status: packaged as a non-executing repair-proposal MCP slice
Goal: let MCP clients request Titan repair proposals without granting execution power

## Plain Verdict

Titan Control MCP v0.2 extends the v0.1 read-only control surface with one new tool:

```text
titan_repair_proposal
```

The tool generates draft repair proposals from the current Titan health radar. It does not create patches, apply repairs, restart services, send Telegram messages, write reports, commit, archive, or approve anything.

## v0.2 Tool Surface

| Tool | Purpose | Mutates state |
|---|---|---|
| `titan_status` | Summarize Titan closed-loop, health, and control tower state | No |
| `titan_progress` | Return progress percentage, progress bar, and stage list | No |
| `titan_health_check` | Return Titan self-health radar summary | No |
| `titan_repair_proposal` | Generate non-executing draft repair proposals from non-green health domains | No |
| `harness_control_tower` | Return Harness Control Tower read-only summary | No |
| `titan_review_packet` | Return current Titan review-packet summary | No |

## Repair Proposal Boundary

A v0.2 proposal is an advisory object only. Every generated proposal must preserve:

- `proposal_mode: review_only` or equivalent non-executing mode;
- `execution_allowed_now: false`;
- `requires_fresh_approval: true`;
- rollback and verification plan text;
- explicit non-goals against runtime/config/Telegram/secrets/backup/cloud/commit expansion.

## MCP Transport

The server remains stdio-only:

```bash
python3 scripts/titan_control_mcp.py
```

Developer smoke helpers:

```bash
python3 scripts/titan_control_mcp.py --list-tools
python3 scripts/titan_control_mcp.py --once titan_repair_proposal
```

## Permission Boundary

Titan Control MCP v0.2 remains a control-tower interface, not an autopilot. These side-effect flags remain false:

- runtime mutation
- note writes / Obsidian archive writes
- Telegram sends
- service restarts
- private-data reads
- backup / restore
- cloud / offsite sync
- commits / archive approval
- candidate patch creation
- repair application

## Stop Line

v0.2 stops at proposal generation. Any sandbox patch, apply request, restart, commit, archive, backup/restore, or live runtime operation requires a later version plus fresh Kurt approval.
