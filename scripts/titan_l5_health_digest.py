#!/usr/bin/env python3
"""Titan L5.3 manual health digest.

Reads the metadata-only L5 audit ledger and current Titan/Harness summaries,
then writes a repo-local digest. It performs no checks/actions, no mutation, no
Telegram send, no restart, no private-data read, and no repair.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from titan_control_mcp import (  # noqa: E402
    summarize_approval_cards,
    summarize_control_tower,
    summarize_health,
    summarize_repair_proposals,
)

PROTOCOL_ID = "titan-l5-health-digest-v0.1"
LEDGER_PATH = REPO_ROOT / "outputs/reports/titan-l5-audit-ledger.jsonl"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-health-digest-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-health-digest-v0.1.md"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_ledger(limit: int) -> dict[str, Any]:
    if not LEDGER_PATH.exists():
        return {
            "path": str(LEDGER_PATH.relative_to(REPO_ROOT)),
            "exists": False,
            "record_count": 0,
            "parsed_record_count": 0,
            "malformed_record_count": 0,
            "recent_records": [],
            "warnings": ["audit ledger missing; digest generated from current live summaries only"],
        }
    lines = LEDGER_PATH.read_text(encoding="utf-8").splitlines()
    parsed: list[dict[str, Any]] = []
    malformed = 0
    for line in lines:
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                parsed.append(item)
            else:
                malformed += 1
        except json.JSONDecodeError:
            malformed += 1
    return {
        "path": str(LEDGER_PATH.relative_to(REPO_ROOT)),
        "exists": True,
        "record_count": len([line for line in lines if line.strip()]),
        "parsed_record_count": len(parsed),
        "malformed_record_count": malformed,
        "recent_records": parsed[-limit:] if limit > 0 else [],
        "warnings": [] if malformed == 0 else [f"ignored {malformed} malformed ledger records"],
    }


def summarize_ledger(records: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = Counter(str(item.get("status", "unknown")) for item in records)
    stop_counts = Counter(str(item.get("stop_reason", "unknown")) for item in records)
    action_executed = sum(int(item.get("actions_executed") or 0) for item in records)
    action_passed = sum(int(item.get("actions_passed") or 0) for item in records)
    action_failed = sum(int(item.get("actions_failed") or 0) for item in records)
    kill_switch_count = sum(1 for item in records if item.get("kill_switch_enabled") is True)
    latest = records[-1] if records else {}
    return {
        "window_record_count": len(records),
        "status_counts": dict(sorted(status_counts.items())),
        "stop_reason_counts": dict(sorted(stop_counts.items())),
        "actions_executed_total": action_executed,
        "actions_passed_total": action_passed,
        "actions_failed_total": action_failed,
        "kill_switch_enabled_count": kill_switch_count,
        "latest_run_id": latest.get("run_id"),
        "latest_status": latest.get("status"),
        "latest_stop_reason": latest.get("stop_reason"),
    }


def build_digest(limit: int) -> dict[str, Any]:
    ledger = read_ledger(limit)
    ledger_summary = summarize_ledger(ledger["recent_records"])
    health = summarize_health()
    health.pop("raw_payload", None)
    proposals = summarize_repair_proposals()
    cards = summarize_approval_cards()
    control = summarize_control_tower()
    warnings = list(ledger.get("warnings", []))
    health_color = str(health.get("overall_color", "unknown"))
    if health_color != "green":
        warnings.append(f"current Titan health is {health_color}")
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "pass",
        "mode": "manual_health_digest",
        "trigger": "manual_cli",
        "digest_summary": {
            "health_color": health.get("overall_color"),
            "health_score": health.get("overall_score"),
            "proposal_count": proposals.get("proposal_summary", {}).get("proposal_count"),
            "approval_card_count": cards.get("approval_summary", {}).get("approval_card_count"),
            "control_tower_status": control.get("status"),
            "ledger_window_record_count": ledger_summary["window_record_count"],
            "latest_stop_reason": ledger_summary.get("latest_stop_reason"),
            "warning_count": len(warnings),
        },
        "current_health": health,
        "current_repair_proposals": {
            "status": proposals.get("status"),
            "proposal_count": proposals.get("proposal_summary", {}).get("proposal_count"),
            "recommended_next_slice": proposals.get("proposal_summary", {}).get("recommended_next_slice"),
        },
        "current_approval_cards": {
            "status": cards.get("status"),
            "approval_card_count": cards.get("approval_summary", {}).get("approval_card_count"),
            "approved_count": cards.get("approval_summary", {}).get("approved_count"),
            "execution_allowed_count": cards.get("approval_summary", {}).get("execution_allowed_count"),
        },
        "control_tower": {
            "status": control.get("status"),
            "branch": control.get("branch"),
            "worktree_clean": control.get("worktree_clean"),
            "dirty_entry_count": control.get("dirty_entry_count"),
        },
        "ledger": {
            "path": ledger["path"],
            "exists": ledger["exists"],
            "record_count": ledger["record_count"],
            "parsed_record_count": ledger["parsed_record_count"],
            "malformed_record_count": ledger["malformed_record_count"],
            "window_limit": limit,
            "summary": ledger_summary,
        },
        "warnings": warnings,
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "reads_audit_ledger": True,
            "writes_repo_local_digest": True,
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


def render_markdown(digest: dict[str, Any]) -> str:
    summary = digest["digest_summary"]
    ledger_summary = digest["ledger"]["summary"]
    lines = [
        "# Titan L5.3 Health Digest v0.1",
        "",
        f"- Protocol: `{digest['protocol_id']}`",
        f"- Status: `{digest['status']}`",
        f"- Trigger: `{digest['trigger']}`",
        f"- Health: `{summary.get('health_color')}` / `{summary.get('health_score')}`",
        f"- Repair proposals: `{summary.get('proposal_count')}`",
        f"- Approval cards: `{summary.get('approval_card_count')}`",
        f"- Ledger window records: `{summary.get('ledger_window_record_count')}`",
        f"- Latest stop reason: `{summary.get('latest_stop_reason')}`",
        "",
        "## Ledger Stop Reasons",
        "",
    ]
    stop_counts = ledger_summary.get("stop_reason_counts", {})
    if stop_counts:
        for reason, count in stop_counts.items():
            lines.append(f"- `{reason}`: `{count}`")
    else:
        lines.append("- No ledger records in window.")
    lines.extend(["", "## Boundary", ""])
    for key, value in digest["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    if digest.get("warnings"):
        lines.extend(["", "## Warnings", ""])
        for warning in digest["warnings"]:
            lines.append(f"- {warning}")
    lines.append("")
    return "\n".join(lines)


def write_outputs(digest: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(digest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(digest), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a manual Titan L5 health digest from current summaries and audit ledger metadata.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true", help="Do not write repo-local digest files.")
    parser.add_argument("--limit", type=int, default=20, help="Maximum recent ledger records to summarize.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    digest = build_digest(max(0, args.limit))
    if not args.no_write:
        write_outputs(digest)
    if args.format == "json":
        print(json.dumps(digest, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
