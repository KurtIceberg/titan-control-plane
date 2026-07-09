# Titan Control MCP v0.3

Updated: 2026-06-24
Status: packaged as a non-approving approval-card MCP slice
Goal: let MCP clients request human-readable Titan approval cards without granting approval or execution power

## Plain Verdict

Titan Control MCP v0.3 extends v0.2 with one new tool:

```text
titan_approval_card
```

The tool converts current non-executing repair proposals into approval card objects for human review. A generated card is not approval.

## v0.3 Tool Surface

| Tool | Purpose | Mutates state |
|---|---|---|
| `titan_status` | Summarize Titan closed-loop, health, and control tower state | No |
| `titan_progress` | Return progress percentage, progress bar, and stage list | No |
| `titan_health_check` | Return Titan self-health radar summary | No |
| `titan_repair_proposal` | Generate non-executing draft repair proposals | No |
| `titan_approval_card` | Generate non-approving approval cards from repair proposals | No |
| `harness_control_tower` | Return Harness Control Tower read-only summary | No |
| `titan_review_packet` | Return current Titan review-packet summary | No |

## Approval Card Rules

Every v0.3 card must preserve:

- `approval_state: awaiting_kurt` when approval is needed;
- `requires_kurt_approval: true`;
- `decision.approved: false`;
- `decision.approval_scope: none; generated Titan MCP approval card is not an approval`;
- `execution_allowed_now: false` in the risk profile;
- explicit permission boundaries, rollback plan, verification plan, stop conditions, and evidence refs.

## MCP Transport

The server remains stdio-only:

```bash
python3 scripts/titan_control_mcp.py
```

Developer smoke helpers:

```bash
python3 scripts/titan_control_mcp.py --list-tools
python3 scripts/titan_control_mcp.py --once titan_approval_card
```

## Permission Boundary

Titan Control MCP v0.3 remains a control-tower interface, not an approver or executor. These side-effect gates remain closed:

- runtime mutation;
- note writes / Obsidian archive writes;
- Telegram sends;
- service restarts;
- private-data reads;
- backup / restore;
- cloud / offsite sync;
- commits / archive approval;
- candidate patch creation;
- approval granting;
- repair application.

## Stop Line

v0.3 stops at approval-card generation. A card can help Kurt decide, but the card itself grants no approval. Any sandbox patch, apply request, restart, commit, archive, backup/restore, or live runtime operation requires a later version plus fresh Kurt approval.
