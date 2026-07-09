#!/usr/bin/env python3
"""Titan L5.5 manual approval envelope.

Converts the L5.4 review packet into an explicit approval envelope. Generation
alone grants no approval and executes no actions.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from titan_l5_review_packet_draft import build_review_packet, render_markdown as render_review_markdown  # noqa: E402

PROTOCOL_ID = "titan-l5-approval-envelope-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-approval-envelope-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-approval-envelope-v0.1.md"
FUTURE_EXECUTION_SCOPE = "titan-l5-one-shot-routine-v0.1"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_approval_envelope(limit: int) -> dict[str, Any]:
    packet = build_review_packet(limit)
    cards = []
    for index, decision in enumerate(packet.get("decision_cards", []), start=1):
        cards.append({
            "approval_card_id": f"l55-card-{index:02d}-{decision['decision_id']}",
            "source_decision_id": decision["decision_id"],
            "title": decision["title"],
            "requested_scope": FUTURE_EXECUTION_SCOPE,
            "approved": False,
            "approved_by": None,
            "approval_time": None,
            "requires_kurt_approval_before_action": True,
            "requires_fresh_approval": True,
            "execution_allowed_now": False,
            "default_decision": decision.get("default_decision"),
        })
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "approval_required",
        "mode": "manual_approval_envelope",
        "trigger": "manual_cli",
        "source_review_packet": {
            "protocol_id": packet.get("protocol_id"),
            "generated_at": packet.get("generated_at"),
            "status": packet.get("status"),
            "review_state": packet.get("review_summary", {}).get("review_state"),
            "execution_allowed_now": packet.get("review_summary", {}).get("execution_allowed_now"),
        },
        "approval_summary": {
            "approval_required": True,
            "approved": False,
            "approval_card_count": len(cards),
            "approved_count": 0,
            "execution_allowed_now": False,
            "required_approver": "Kurt",
            "future_execution_scope": FUTURE_EXECUTION_SCOPE,
            "generated_card_is_not_approval": True,
        },
        "approval_cards": cards,
        "approval_payload_template": {
            "approved": False,
            "approved_by": "Kurt",
            "approval_scope": FUTURE_EXECUTION_SCOPE,
            "allowed_action_ids": [],
            "expires_at": None,
            "note": "Template only; not valid until Kurt explicitly approves a future one-shot run.",
        },
        "embedded_review_packet_markdown_preview": render_review_markdown(packet)[:2400],
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "reads_review_packet": True,
            "writes_repo_local_approval_envelope": True,
            "grants_approval": False,
            "executes_actions": False,
            "daemon_created": False,
            "cron_created": False,
            "scheduler_created": False,
            "runtime_hook_created": False,
            "mutates_hermes_runtime": False,
            "writes_notes": False,
            "sends_telegram": False,
            "restarts_services": False,
            "reads_private_data": False,
            "backup_or_restore": False,
            "cloud_or_offsite_sync": False,
            "commits_changes": False,
            "archive_permission_granted": False,
            "creates_candidate_patches": False,
            "applies_repairs": False,
            "self_approval_allowed": False,
            "widens_allowlist": False,
        },
    }


def render_markdown(envelope: dict[str, Any]) -> str:
    summary = envelope["approval_summary"]
    lines = [
        "# Titan L5.5 Approval Envelope v0.1",
        "",
        f"- Protocol: `{envelope['protocol_id']}`",
        f"- Status: `{envelope['status']}`",
        f"- Approval required: `{str(summary['approval_required']).lower()}`",
        f"- Approved: `{str(summary['approved']).lower()}`",
        f"- Execution allowed now: `{str(summary['execution_allowed_now']).lower()}`",
        f"- Required approver: `{summary['required_approver']}`",
        f"- Future scope: `{summary['future_execution_scope']}`",
        "",
        "## Approval Cards",
        "",
    ]
    for card in envelope["approval_cards"]:
        lines.extend([
            f"### {card['approval_card_id']}",
            f"- Title: {card['title']}",
            f"- Approved: `{str(card['approved']).lower()}`",
            f"- Execution allowed now: `{str(card['execution_allowed_now']).lower()}`",
            f"- Requires fresh approval: `{str(card['requires_fresh_approval']).lower()}`",
            "",
        ])
    lines.extend(["## Boundary", ""])
    for key, value in envelope["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    lines.append("")
    return "\n".join(lines)


def write_outputs(envelope: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(envelope), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a Titan L5 approval envelope from the review packet draft.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--limit", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    envelope = build_approval_envelope(max(0, args.limit))
    if not args.no_write:
        write_outputs(envelope)
    print(json.dumps(envelope, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(envelope))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
