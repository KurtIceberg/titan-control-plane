#!/usr/bin/env python3
"""Titan L5.4 manual review packet draft.

Turns the L5.3 health digest into a human-reviewable packet. This script
executes no checks/actions and performs no repair, runtime mutation, Telegram
send, restart, private-data read, commit, or archive.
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

from titan_l5_health_digest import build_digest, render_markdown as render_digest_markdown  # noqa: E402

PROTOCOL_ID = "titan-l5-review-packet-draft-v0.1"
SOURCE_DIGEST_ID = "titan-l5-health-digest-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-review-packet-draft-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-review-packet-draft-v0.1.md"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def color_to_review_state(color: str | None) -> str:
    if color == "green":
        return "healthy_monitor"
    if color == "yellow":
        return "review_recommended"
    if color == "red":
        return "human_attention_required"
    return "unknown_review_needed"


def build_review_packet(limit: int) -> dict[str, Any]:
    digest = build_digest(limit)
    digest_summary = digest.get("digest_summary", {})
    ledger_summary = digest.get("ledger", {}).get("summary", {})
    health_color = str(digest_summary.get("health_color", "unknown"))
    stop_reason_counts = ledger_summary.get("stop_reason_counts", {}) if isinstance(ledger_summary, dict) else {}
    recommendations: list[dict[str, Any]] = [
        {
            "decision_id": "review_current_health",
            "title": "Review current Titan health color and score",
            "default_decision": "hold_or_monitor" if health_color == "green" else "inspect_non_green_domains",
            "requires_kurt_approval_before_action": True,
            "execution_allowed_now": False,
        },
        {
            "decision_id": "review_l5_stop_reasons",
            "title": "Review recent L5 stop reasons and failure patterns",
            "default_decision": "monitor" if not stop_reason_counts else "inspect_recent_stop_reasons",
            "requires_kurt_approval_before_action": True,
            "execution_allowed_now": False,
        },
        {
            "decision_id": "consider_next_l5_slice",
            "title": "Decide whether to proceed to a future bounded L5 slice",
            "default_decision": "do_not_auto_advance_without_kurt",
            "requires_kurt_approval_before_action": True,
            "execution_allowed_now": False,
        },
    ]
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "ready_for_human_review",
        "mode": "manual_review_packet_draft",
        "trigger": "manual_cli",
        "source_digest": {
            "protocol_id": digest.get("protocol_id"),
            "generated_at": digest.get("generated_at"),
            "status": digest.get("status"),
            "health_color": digest_summary.get("health_color"),
            "health_score": digest_summary.get("health_score"),
            "ledger_window_record_count": digest_summary.get("ledger_window_record_count"),
            "latest_stop_reason": digest_summary.get("latest_stop_reason"),
            "warning_count": digest_summary.get("warning_count"),
        },
        "review_summary": {
            "review_state": color_to_review_state(health_color),
            "proposal_count": digest_summary.get("proposal_count"),
            "approval_card_count": digest_summary.get("approval_card_count"),
            "ledger_stop_reason_count": len(stop_reason_counts),
            "ready_for_human_review": True,
            "execution_allowed_now": False,
            "recommended_next_step": "Kurt review of this packet; no action is authorized by generation alone",
        },
        "decision_cards": recommendations,
        "ledger_summary": ledger_summary,
        "warnings": digest.get("warnings", []),
        "embedded_digest_markdown_preview": render_digest_markdown(digest)[:2400],
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "reads_health_digest": True,
            "reads_audit_ledger_metadata": True,
            "writes_repo_local_review_packet": True,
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


def render_markdown(packet: dict[str, Any]) -> str:
    source = packet["source_digest"]
    summary = packet["review_summary"]
    lines = [
        "# Titan L5.4 Review Packet Draft v0.1",
        "",
        f"- Protocol: `{packet['protocol_id']}`",
        f"- Status: `{packet['status']}`",
        f"- Trigger: `{packet['trigger']}`",
        f"- Source digest: `{source.get('protocol_id')}`",
        f"- Health: `{source.get('health_color')}` / `{source.get('health_score')}`",
        f"- Review state: `{summary.get('review_state')}`",
        f"- Ready for human review: `{str(summary.get('ready_for_human_review')).lower()}`",
        f"- Execution allowed now: `{str(summary.get('execution_allowed_now')).lower()}`",
        "",
        "## Decision Cards",
        "",
    ]
    for card in packet.get("decision_cards", []):
        lines.extend([
            f"### {card['decision_id']}",
            f"- Title: {card['title']}",
            f"- Default decision: `{card['default_decision']}`",
            f"- Requires Kurt approval before action: `{str(card['requires_kurt_approval_before_action']).lower()}`",
            f"- Execution allowed now: `{str(card['execution_allowed_now']).lower()}`",
            "",
        ])
    lines.extend(["## Boundary", ""])
    for key, value in packet["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    if packet.get("warnings"):
        lines.extend(["", "## Warnings", ""])
        for warning in packet["warnings"]:
            lines.append(f"- {warning}")
    lines.append("")
    return "\n".join(lines)


def write_outputs(packet: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(packet), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Draft a manual Titan L5 human review packet from the health digest.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true", help="Do not write repo-local review-packet files.")
    parser.add_argument("--limit", type=int, default=20, help="Maximum recent ledger records to summarize via source digest.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    packet = build_review_packet(max(0, args.limit))
    if not args.no_write:
        write_outputs(packet)
    if args.format == "json":
        print(json.dumps(packet, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(packet))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
