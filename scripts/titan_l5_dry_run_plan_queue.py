#!/usr/bin/env python3
"""Titan L5.6 dry-run routine plan queue.

Builds a queue of reviewable one-shot routine plan items from the L5.5 approval
envelope. It executes no actions and grants no approval.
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

from titan_l5_approval_envelope import build_approval_envelope  # noqa: E402

PROTOCOL_ID = "titan-l5-dry-run-plan-queue-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-dry-run-plan-queue-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-dry-run-plan-queue-v0.1.md"

PLAN_ITEMS = [
    {
        "plan_id": "validate_harness_contract",
        "title": "Run Harness required-file validation as a one-shot check",
        "mapped_action_id": "harness_check",
        "risk": "low",
    },
    {
        "plan_id": "validate_titan_control_status",
        "title": "Run Titan Control MCP status smoke as a one-shot check",
        "mapped_action_id": "titan_control_status_smoke",
        "risk": "low",
    },
    {
        "plan_id": "validate_l5_runner_template_json",
        "title": "Validate L5 runner template JSON as a one-shot check",
        "mapped_action_id": "l5_runner_template_json_check",
        "risk": "low",
    },
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_dry_run_queue(limit: int) -> dict[str, Any]:
    envelope = build_approval_envelope(limit)
    queue = []
    for item in PLAN_ITEMS:
        queue.append({
            **item,
            "dry_run_only": True,
            "requires_kurt_approval_before_action": True,
            "execution_allowed_now": False,
            "rollback_required": False,
            "command_is_fixed_allowlist_mapping": True,
        })
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "dry_run_ready_for_review",
        "mode": "manual_dry_run_plan_queue",
        "trigger": "manual_cli",
        "source_approval_envelope": {
            "protocol_id": envelope.get("protocol_id"),
            "status": envelope.get("status"),
            "approved": envelope.get("approval_summary", {}).get("approved"),
            "execution_allowed_now": envelope.get("approval_summary", {}).get("execution_allowed_now"),
        },
        "queue_summary": {
            "plan_count": len(queue),
            "dry_run_only": True,
            "execution_allowed_now": False,
            "ready_for_l57_once_approved": True,
            "unknown_action_count": 0,
        },
        "plan_queue": queue,
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "reads_approval_envelope": True,
            "writes_repo_local_dry_run_queue": True,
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


def render_markdown(queue_report: dict[str, Any]) -> str:
    summary = queue_report["queue_summary"]
    lines = [
        "# Titan L5.6 Dry-Run Plan Queue v0.1",
        "",
        f"- Protocol: `{queue_report['protocol_id']}`",
        f"- Status: `{queue_report['status']}`",
        f"- Plan count: `{summary['plan_count']}`",
        f"- Dry-run only: `{str(summary['dry_run_only']).lower()}`",
        f"- Execution allowed now: `{str(summary['execution_allowed_now']).lower()}`",
        "",
        "## Plan Queue",
        "",
    ]
    for item in queue_report["plan_queue"]:
        lines.extend([
            f"### {item['plan_id']}",
            f"- Title: {item['title']}",
            f"- Mapped action id: `{item['mapped_action_id']}`",
            f"- Execution allowed now: `{str(item['execution_allowed_now']).lower()}`",
            "",
        ])
    lines.extend(["## Boundary", ""])
    for key, value in queue_report["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    lines.append("")
    return "\n".join(lines)


def write_outputs(queue_report: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(queue_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(queue_report), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a dry-run Titan L5 routine plan queue.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--limit", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    queue_report = build_dry_run_queue(max(0, args.limit))
    if not args.no_write:
        write_outputs(queue_report)
    print(json.dumps(queue_report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(queue_report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
