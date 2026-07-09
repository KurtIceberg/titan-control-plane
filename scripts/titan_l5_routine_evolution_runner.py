#!/usr/bin/env python3
"""Titan L5.1/L5.2 routine evolution runner.

Manual, repo-local audit runner only. It does not create a daemon/cron/runtime
hook and cannot mutate Hermes runtime, send Telegram, restart services, read
private data, create patches, apply repairs, commit, or archive.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import uuid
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

PROTOCOL_ID = "titan-l5-routine-evolution-runner-v0.1"
SAFETY_LAYER_ID = "titan-l5-kill-switch-audit-ledger-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-routine-evolution-runner-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-routine-evolution-runner-v0.1.md"
KILL_SWITCH_PATH = REPO_ROOT / ".harness/titan/kill-switch.json"
AUDIT_LEDGER_PATH = REPO_ROOT / "outputs/reports/titan-l5-audit-ledger.jsonl"
DEFAULT_MAX_ACTIONS = 3

CHECK_ALLOWLIST: dict[str, dict[str, Any]] = {
    "harness_check": {
        "command": ["python3", "scripts/check_harness.py"],
        "description": "Run repo-local Harness required-file validator.",
        "timeout_seconds": 120,
    },
    "titan_control_status_smoke": {
        "command": ["python3", "scripts/titan_control_mcp.py", "--once", "titan_status"],
        "description": "Run Titan Control MCP status smoke locally.",
        "timeout_seconds": 120,
    },
    "l5_runner_template_json_check": {
        "command": ["python3", "-m", "json.tool", ".harness/templates/titan-l5-routine-evolution-runner.json"],
        "description": "Validate the L5.1 runner template JSON.",
        "timeout_seconds": 30,
    },
}

FORBIDDEN_ACTIONS = [
    "No daemon, cron, scheduler, runtime hook, or always-on loop.",
    "No arbitrary shell command; checks must match fixed allowlist entries.",
    "No Hermes runtime/profile/config mutation.",
    "No Telegram send, specialist mention, service restart, private-data read, backup/restore, cloud sync, commit, or archive.",
    "No patch creation, repair application, self-approval, or allowlist widening.",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def make_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"l5r-{stamp}-{uuid.uuid4().hex[:8]}"


def command_string(command: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in command)


def sanitize_output(text: str | bytes, max_chars: int = 1400) -> str:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    scrubbed = text.replace(str(Path.home()), "~")
    for marker in [".env", "TOKEN", "KEY", "SECRET", "PASSWORD", "CREDENTIAL"]:
        scrubbed = scrubbed.replace(marker, "[REDACTED_MARKER]")
    if len(scrubbed) > max_chars:
        return scrubbed[:max_chars] + "\n[TRUNCATED]"
    return scrubbed


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def read_kill_switch(path: Path | None = None) -> dict[str, Any]:
    path = path or KILL_SWITCH_PATH
    if not path.exists():
        return {
            "path": display_path(path),
            "exists": False,
            "enabled": False,
            "reason": "kill switch file absent; default allow manual audit runner",
            "errors": [],
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - fail closed on malformed kill switch.
        return {
            "path": display_path(path),
            "exists": True,
            "enabled": True,
            "reason": f"malformed kill switch file: {type(exc).__name__}",
            "errors": [str(exc)],
        }
    if not isinstance(payload, dict):
        return {
            "path": display_path(path),
            "exists": True,
            "enabled": True,
            "reason": "kill switch file must be a JSON object",
            "errors": ["non_object_kill_switch"],
        }
    enabled = bool(payload.get("enabled", False))
    return {
        "path": display_path(path),
        "exists": True,
        "enabled": enabled,
        "reason": str(payload.get("reason") or ("enabled" if enabled else "disabled")),
        "updated_by": payload.get("updated_by"),
        "updated_at": payload.get("updated_at"),
        "errors": [],
    }


def validate_allowlist() -> list[str]:
    failures: list[str] = []
    for action_id, spec in CHECK_ALLOWLIST.items():
        command = spec.get("command")
        if not isinstance(command, list) or not command:
            failures.append(f"{action_id}: command must be a non-empty argv list")
            continue
        if command[0] != "python3":
            failures.append(f"{action_id}: command must start with python3")
        rendered = command_string(command).lower()
        for forbidden in ["telegram", "restart", "rm ", " mv ", " cp ", "curl", "ssh", "scp", "rsync", ".env", "backup", "restore", "cloud", "sync"]:
            if forbidden in rendered:
                failures.append(f"{action_id}: forbidden token in command: {forbidden}")
        if int(spec.get("timeout_seconds", 0) or 0) <= 0:
            failures.append(f"{action_id}: timeout_seconds must be positive")
    return failures


def approval_status(execute_checks: bool, approved_by: str | None, approval_scope: str | None, action_ids: list[str]) -> dict[str, Any]:
    scope = approval_scope or ""
    approved = (approved_by or "").lower() in {"kurt", "kurt iceberg"} and PROTOCOL_ID in scope
    valid = execute_checks and approved and bool(action_ids)
    return {
        "valid": valid,
        "execute_checks_requested": execute_checks,
        "approved_by": approved_by,
        "approval_scope": approval_scope,
        "invalid_reasons": [] if valid else [
            reason
            for reason, failed in [
                ("--execute-checks must be set", not execute_checks),
                ("--approved-by must be Kurt", (approved_by or "").lower() not in {"kurt", "kurt iceberg"}),
                (f"--approval-scope must include {PROTOCOL_ID}", PROTOCOL_ID not in scope),
                ("at least one allowlisted action id is required", not bool(action_ids)),
            ]
            if failed
        ],
    }


def run_check(action_id: str, execute: bool) -> dict[str, Any]:
    spec = CHECK_ALLOWLIST[action_id]
    command = spec["command"]
    result: dict[str, Any] = {
        "action_id": action_id,
        "description": spec["description"],
        "command": command,
        "command_string": command_string(command),
        "executed": False,
        "returncode": None,
        "timed_out": False,
        "stdout_preview": "",
        "stderr_preview": "",
    }
    if not execute:
        return result
    try:
        completed = subprocess.run(
            command,
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=int(spec["timeout_seconds"]),
            check=False,
        )
        result.update({
            "executed": True,
            "returncode": completed.returncode,
            "stdout_preview": sanitize_output(completed.stdout),
            "stderr_preview": sanitize_output(completed.stderr, max_chars=800),
        })
    except subprocess.TimeoutExpired as exc:
        result.update({
            "executed": True,
            "timed_out": True,
            "stdout_preview": sanitize_output(exc.stdout or ""),
            "stderr_preview": sanitize_output(exc.stderr or "", max_chars=800),
        })
    return result


def append_audit_ledger(report: dict[str, Any], path: Path = AUDIT_LEDGER_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "schema_version": 1,
        "safety_layer_id": SAFETY_LAYER_ID,
        "run_id": report["run_id"],
        "generated_at": report["generated_at"],
        "protocol_id": report["protocol_id"],
        "status": report["status"],
        "stop_reason": report["routine_summary"]["stop_reason"],
        "kill_switch_enabled": report["kill_switch"]["enabled"],
        "approval_valid": report["approval"]["valid"],
        "actions_requested": report["check_summary"]["actions_requested"],
        "actions_executed": report["check_summary"]["actions_executed"],
        "actions_passed": report["check_summary"]["actions_passed"],
        "actions_failed": report["check_summary"]["actions_failed"],
        "side_effect_flags": report["side_effect_flags"],
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def build_report(
    action_ids: list[str],
    execute_checks: bool,
    approved_by: str | None,
    approval_scope: str | None,
    max_actions: int = DEFAULT_MAX_ACTIONS,
    kill_switch_path: Path | None = None,
) -> dict[str, Any]:
    run_id = make_run_id()
    kill_switch = read_kill_switch(kill_switch_path)
    allowlist_failures = validate_allowlist()
    budget = {
        "max_actions": max_actions,
        "requested_actions": len(action_ids),
        "within_action_budget": len(action_ids) <= max_actions,
    }
    approval = approval_status(execute_checks, approved_by, approval_scope, action_ids)
    checks_enabled = approval["valid"] and not allowlist_failures and budget["within_action_budget"] and not kill_switch["enabled"]
    health = summarize_health()
    health.pop("raw_payload", None)
    proposals = summarize_repair_proposals()
    cards = summarize_approval_cards()
    control = summarize_control_tower()
    results = [run_check(action_id, checks_enabled) for action_id in action_ids]
    executed_count = sum(1 for item in results if item["executed"])
    passed_count = sum(1 for item in results if item["executed"] and item["returncode"] == 0)
    failed_count = sum(1 for item in results if item["executed"] and item["returncode"] not in (0, None))
    stop_reason = "manual_audit_complete_stop_before_mutation"
    if kill_switch["enabled"]:
        stop_reason = "kill_switch_engaged"
    elif execute_checks and not budget["within_action_budget"]:
        stop_reason = "checks_rejected_budget_exceeded"
    elif execute_checks and not checks_enabled:
        stop_reason = "checks_rejected_missing_valid_approval_or_allowlist"
    elif checks_enabled:
        stop_reason = "allowlisted_checks_executed_stop_before_mutation"
    status = "pass" if failed_count == 0 and not allowlist_failures and not kill_switch["enabled"] else "blocked"
    side_effect_flags = {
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
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "safety_layer_id": SAFETY_LAYER_ID,
        "run_id": run_id,
        "generated_at": now_iso(),
        "status": status,
        "mode": "manual_routine_runner",
        "trigger": "manual_cli",
        "routine_summary": {
            "health_color": health.get("overall_color"),
            "health_score": health.get("overall_score"),
            "proposal_count": proposals.get("proposal_summary", {}).get("proposal_count"),
            "approval_card_count": cards.get("approval_summary", {}).get("approval_card_count"),
            "control_tower_status": control.get("status"),
            "stop_reason": stop_reason,
        },
        "routine_steps": [
            {"step": "read_kill_switch", "enabled": kill_switch["enabled"], "status": "blocked" if kill_switch["enabled"] else "pass"},
            {"step": "observe_health", "status": health.get("status"), "color": health.get("overall_color")},
            {"step": "generate_repair_proposals", "status": proposals.get("status"), "count": proposals.get("proposal_summary", {}).get("proposal_count")},
            {"step": "generate_approval_cards", "status": cards.get("status"), "count": cards.get("approval_summary", {}).get("approval_card_count")},
            {"step": "run_allowlisted_checks", "execution_enabled": checks_enabled, "executed_count": executed_count},
            {"step": "append_audit_ledger", "path": str(AUDIT_LEDGER_PATH.relative_to(REPO_ROOT))},
            {"step": "stop_before_mutation", "status": "enforced", "reason": stop_reason},
        ],
        "kill_switch": kill_switch,
        "budget": budget,
        "approval": approval,
        "allowlist_failures": allowlist_failures,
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
            "writes_repo_local_audit_packet": True,
            "writes_audit_ledger": True,
            **side_effect_flags,
        },
        "side_effect_flags": side_effect_flags,
        "forbidden_actions": FORBIDDEN_ACTIONS,
    }


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["routine_summary"]
    checks = report["check_summary"]
    lines = [
        "# Titan L5.1 Routine Evolution Runner v0.1",
        "",
        f"- Protocol: `{report['protocol_id']}`",
        f"- Safety layer: `{report['safety_layer_id']}`",
        f"- Run ID: `{report['run_id']}`",
        f"- Status: `{report['status']}`",
        f"- Trigger: `{report['trigger']}`",
        f"- Kill switch: `{str(report['kill_switch']['enabled']).lower()}`",
        f"- Health: `{summary.get('health_color')}` / `{summary.get('health_score')}`",
        f"- Repair proposals: `{summary.get('proposal_count')}`",
        f"- Approval cards: `{summary.get('approval_card_count')}`",
        f"- Checks executed: `{checks['actions_executed']}` / `{checks['actions_requested']}`",
        f"- Stop reason: `{summary.get('stop_reason')}`",
        "",
        "## Boundary",
        "",
    ]
    boundary = report["execution_boundary"]
    for key, value in boundary.items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    lines.extend(["", "## Check Results", ""])
    for item in report["check_results"]:
        lines.append(f"- `{item['action_id']}` executed=`{str(item['executed']).lower()}` returncode=`{item['returncode']}`")
    lines.append("")
    return "\n".join(lines)


def write_outputs(report: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(report), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manual Titan L5.1 routine evolution audit runner.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true", help="Do not write repo-local audit packet files. Audit ledger still records the run.")
    parser.add_argument("--execute-checks", action="store_true", help="Run exact allowlisted checks after valid approval flags.")
    parser.add_argument("--approved-by", help="Must be Kurt/Kurt Iceberg when --execute-checks is used.")
    parser.add_argument("--approval-scope", help=f"Must include {PROTOCOL_ID} when --execute-checks is used.")
    parser.add_argument("--max-actions", type=int, default=DEFAULT_MAX_ACTIONS, help="Maximum allowlisted checks permitted in this run.")
    parser.add_argument("--action-ids", nargs="*", choices=sorted(CHECK_ALLOWLIST), default=["harness_check", "titan_control_status_smoke", "l5_runner_template_json_check"])
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_report(args.action_ids, args.execute_checks, args.approved_by, args.approval_scope, args.max_actions)
    if not args.no_write:
        write_outputs(report)
    append_audit_ledger(report)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
