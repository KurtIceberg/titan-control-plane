#!/usr/bin/env python3
"""Titan L5.7 human-approved one-shot routine.

Executes zero actions by default. With explicit Kurt approval flags it can run a
single bounded one-shot routine composed only of fixed allowlisted repo-local
checks. It never applies repairs, mutates runtime, sends Telegram, restarts
services, reads private data, commits, or archives.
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

from titan_l5_dry_run_plan_queue import build_dry_run_queue  # noqa: E402
from titan_l5_routine_evolution_runner import CHECK_ALLOWLIST, read_kill_switch, run_check  # noqa: E402

PROTOCOL_ID = "titan-l5-one-shot-routine-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-one-shot-routine-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-one-shot-routine-v0.1.md"
AUDIT_LEDGER_PATH = REPO_ROOT / "outputs/reports/titan-l5-one-shot-ledger.jsonl"
DEFAULT_ACTION_IDS = ["l5_runner_template_json_check"]
DEFAULT_MAX_ACTIONS = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def side_effect_flags() -> dict[str, bool]:
    return {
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
    }


def approval_status(execute: bool, approved_by: str | None, approval_scope: str | None, action_ids: list[str], max_actions: int, kill_switch_enabled: bool) -> dict[str, Any]:
    scope = approval_scope or ""
    invalid_reasons = []
    if not execute:
        invalid_reasons.append("--execute must be set")
    if (approved_by or "").lower() not in {"kurt", "kurt iceberg"}:
        invalid_reasons.append("--approved-by must be Kurt")
    if PROTOCOL_ID not in scope:
        invalid_reasons.append(f"--approval-scope must include {PROTOCOL_ID}")
    if not action_ids:
        invalid_reasons.append("at least one action id is required")
    unknown = [action_id for action_id in action_ids if action_id not in CHECK_ALLOWLIST]
    if unknown:
        invalid_reasons.append(f"unknown action ids: {unknown}")
    if len(action_ids) > max_actions:
        invalid_reasons.append("requested actions exceed max_actions")
    if kill_switch_enabled:
        invalid_reasons.append("kill switch engaged")
    return {
        "valid": not invalid_reasons,
        "execute_requested": execute,
        "approved_by": approved_by,
        "approval_scope": approval_scope,
        "allowed_action_ids": action_ids,
        "max_actions": max_actions,
        "invalid_reasons": invalid_reasons,
    }


def append_ledger(report: dict[str, Any]) -> None:
    AUDIT_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": report["generated_at"],
        "status": report["status"],
        "stop_reason": report["routine_summary"]["stop_reason"],
        "approval_valid": report["approval"]["valid"],
        "kill_switch_enabled": report["kill_switch"]["enabled"],
        "actions_requested": report["check_summary"]["actions_requested"],
        "actions_executed": report["check_summary"]["actions_executed"],
        "actions_passed": report["check_summary"]["actions_passed"],
        "actions_failed": report["check_summary"]["actions_failed"],
        "side_effect_flags": report["side_effect_flags"],
    }
    with AUDIT_LEDGER_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def build_one_shot_report(action_ids: list[str], execute: bool, approved_by: str | None, approval_scope: str | None, max_actions: int) -> dict[str, Any]:
    queue = build_dry_run_queue(limit=20)
    kill_switch = read_kill_switch()
    approval = approval_status(execute, approved_by, approval_scope, action_ids, max_actions, kill_switch["enabled"])
    checks_enabled = approval["valid"]
    results = [run_check(action_id, checks_enabled) for action_id in action_ids if action_id in CHECK_ALLOWLIST]
    executed_count = sum(1 for item in results if item["executed"])
    passed_count = sum(1 for item in results if item["executed"] and item["returncode"] == 0)
    failed_count = sum(1 for item in results if item["executed"] and item["returncode"] not in (0, None))
    stop_reason = "plan_only_no_execution"
    if kill_switch["enabled"]:
        stop_reason = "kill_switch_engaged"
    elif execute and not approval["valid"]:
        stop_reason = "one_shot_rejected_missing_valid_approval_or_budget"
    elif checks_enabled:
        stop_reason = "one_shot_allowlisted_checks_executed_stop_before_mutation"
    flags = side_effect_flags()
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "pass" if failed_count == 0 and not kill_switch["enabled"] else "blocked",
        "mode": "human_approved_one_shot_routine",
        "trigger": "manual_cli",
        "source_dry_run_queue": {
            "protocol_id": queue.get("protocol_id"),
            "status": queue.get("status"),
            "plan_count": queue.get("queue_summary", {}).get("plan_count"),
            "execution_allowed_now": queue.get("queue_summary", {}).get("execution_allowed_now"),
        },
        "routine_summary": {
            "stop_reason": stop_reason,
            "actions_requested": len(action_ids),
            "actions_executed": executed_count,
            "mutation_stopped": True,
        },
        "kill_switch": kill_switch,
        "approval": approval,
        "check_results": results,
        "check_summary": {
            "actions_requested": len(action_ids),
            "actions_executed": executed_count,
            "actions_passed": passed_count,
            "actions_failed": failed_count,
            "actions_timed_out": sum(1 for item in results if item["timed_out"]),
        },
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
            "audit_ledger": str(AUDIT_LEDGER_PATH.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "requires_valid_kurt_approval": True,
            "uses_fixed_allowlist_only": True,
            "writes_repo_local_one_shot_report": True,
            "writes_audit_ledger": True,
            **flags,
        },
        "side_effect_flags": flags,
    }


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["routine_summary"]
    checks = report["check_summary"]
    lines = [
        "# Titan L5.7 One-Shot Routine v0.1",
        "",
        f"- Protocol: `{report['protocol_id']}`",
        f"- Status: `{report['status']}`",
        f"- Stop reason: `{summary['stop_reason']}`",
        f"- Approval valid: `{str(report['approval']['valid']).lower()}`",
        f"- Checks executed: `{checks['actions_executed']}` / `{checks['actions_requested']}`",
        "",
        "## Check Results",
        "",
    ]
    for item in report["check_results"]:
        lines.append(f"- `{item['action_id']}` executed=`{str(item['executed']).lower()}` returncode=`{item['returncode']}`")
    lines.extend(["", "## Boundary", ""])
    for key, value in report["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    lines.append("")
    return "\n".join(lines)


def write_outputs(report: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(report), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a human-approved Titan L5 one-shot routine from fixed allowlist checks.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--approved-by")
    parser.add_argument("--approval-scope")
    parser.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS)
    parser.add_argument("--action-ids", nargs="*", choices=sorted(CHECK_ALLOWLIST), default=DEFAULT_ACTION_IDS)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_one_shot_report(args.action_ids, args.execute, args.approved_by, args.approval_scope, args.max_actions)
    if not args.no_write:
        write_outputs(report)
    append_ledger(report)
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
