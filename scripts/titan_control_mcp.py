#!/usr/bin/env python3
"""Titan Control MCP v0.4.

A minimal stdio MCP server that exposes the Titan control surface as read-only
status/progress/health tools, non-executing repair proposals, non-approving
approval cards, and human-approved limited repo-local actions. It intentionally
does not mutate Hermes runtime, send Telegram messages, restart services, read
secrets/private data, backup, restore, commit, approve, create patches, or apply
repairs.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from harness_control_tower import build_snapshot as build_control_tower_snapshot  # noqa: E402
from titan_repair_proposal_generator import blueprint_for_domain  # noqa: E402
from titan_self_evolution_closed_loop import build_report as build_closed_loop_report  # noqa: E402
from titan_self_health_radar import build_payload as build_health_payload  # noqa: E402

PROTOCOL_ID = "titan-control-mcp-v0.4"
MCP_PROTOCOL_VERSION = "2024-11-05"
REVIEW_PACKET_PATH = REPO_ROOT / "outputs/reports/titan-review-packet-v0.8.json"

EXECUTION_BOUNDARY: dict[str, bool] = {
    "read_only": True,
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
    "creates_review_packets": False,
    "writes_approval_cards": False,
    "grants_approval": False,
    "applies_repairs": False,
    "executes_patch_actions": False,
}

CAPABILITIES: dict[str, Any] = {
    "generates_repair_proposals": True,
    "generates_approval_cards": True,
    "proposal_mode": "non_executing_draft",
    "approval_card_mode": "non_approving_draft",
    "requires_fresh_approval_before_apply": True,
    "writes_reports": False,
    "writes_approval_cards": False,
    "grants_approval": False,
    "runs_limited_repo_local_actions": True,
    "requires_valid_human_approval_for_limited_actions": True,
    "applies_repairs": False,
}

LIMITED_ACTION_ALLOWLIST: dict[str, dict[str, Any]] = {
    "harness_check": {
        "command": ["python3", "scripts/check_harness.py"],
        "description": "Run repo-local Harness artifact validator.",
        "timeout_seconds": 120,
    },
    "titan_status_smoke": {
        "command": ["python3", "scripts/titan_control_mcp.py", "--once", "titan_status"],
        "description": "Run Titan Control MCP status smoke through the local script.",
        "timeout_seconds": 120,
    },
    "titan_approval_card_smoke": {
        "command": ["python3", "scripts/titan_control_mcp.py", "--once", "titan_approval_card"],
        "description": "Run Titan Control MCP approval-card smoke through the local script.",
        "timeout_seconds": 120,
    },
    "titan_control_mcp_template_json_check": {
        "command": ["python3", "-m", "json.tool", ".harness/templates/titan-control-mcp.json"],
        "description": "Validate Titan Control MCP template JSON syntax.",
        "timeout_seconds": 30,
    },
}

FORBIDDEN_KEY_MARKERS = (
    "secret",
    "token",
    "password",
    "api_key",
    "private_key",
    "credential",
    "cookie",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def git_line(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
        )
        return result.stdout.strip()
    except Exception as exc:  # pragma: no cover - defensive status only
        return f"unavailable: {type(exc).__name__}: {exc}"


def redact(value: Any) -> Any:
    """Recursively redact secret-like values before returning MCP payloads."""
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(marker in lowered for marker in FORBIDDEN_KEY_MARKERS) and not isinstance(item, (bool, int, float, type(None))):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = redact(item)
        return redacted
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def progress_bar(percent: int, width: int = 20) -> str:
    filled = max(0, min(width, round(width * percent / 100)))
    return "█" * filled + "░" * (width - filled)


def command_string(command: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in command)


def sanitize_output(text: str | bytes, max_chars: int = 1600) -> str:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    scrubbed = text.replace(str(Path.home()), "~")
    for marker in [".env", "TOKEN", "KEY", "SECRET", "PASSWORD", "CREDENTIAL"]:
        scrubbed = scrubbed.replace(marker, "[REDACTED_MARKER]")
    if len(scrubbed) > max_chars:
        return scrubbed[:max_chars] + "\n[TRUNCATED]"
    return scrubbed


def validate_limited_action_allowlist() -> list[str]:
    failures: list[str] = []
    for action_id, spec in LIMITED_ACTION_ALLOWLIST.items():
        command = spec.get("command")
        if not isinstance(command, list) or not command:
            failures.append(f"{action_id}: command must be a non-empty argv list")
            continue
        if any(not isinstance(part, str) or not part for part in command):
            failures.append(f"{action_id}: every argv part must be a non-empty string")
        if command[0] != "python3":
            failures.append(f"{action_id}: command must start with python3")
        rendered = command_string(command).lower()
        for forbidden in ["telegram", "restart", "rm ", " mv ", " cp ", "curl", "ssh", "scp", "rsync", ".env", "backup", "restore", "cloud", "sync"]:
            if forbidden in rendered:
                failures.append(f"{action_id}: forbidden token in command: {forbidden}")
        if int(spec.get("timeout_seconds", 0) or 0) <= 0:
            failures.append(f"{action_id}: timeout_seconds must be positive")
    return failures


def parse_action_ids(arguments: dict[str, Any]) -> list[str]:
    raw = arguments.get("action_ids")
    if raw is None:
        return ["harness_check"]
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, list) and all(isinstance(item, str) for item in raw):
        return raw[:5]
    raise ValueError("titan_limited_action requires action_ids as a string or list of strings")


def approval_status(arguments: dict[str, Any], action_ids: list[str]) -> dict[str, Any]:
    raw_approval = arguments.get("approval")
    approval: dict[str, Any] = raw_approval if isinstance(raw_approval, dict) else {}
    raw_allowed_action_ids = approval.get("allowed_action_ids")
    allowed_action_ids = raw_allowed_action_ids if isinstance(raw_allowed_action_ids, list) else []
    allowed_set = {item for item in allowed_action_ids if isinstance(item, str)}
    approved_by = str(approval.get("approved_by", ""))
    scope = str(approval.get("approval_scope", ""))
    valid = (
        approval.get("approved") is True
        and approved_by.lower() in {"kurt", "kurt iceberg"}
        and "titan-control-mcp-v0.4" in scope
        and bool(allowed_set)
        and set(action_ids).issubset(allowed_set)
    )
    return {
        "valid": valid,
        "approved": approval.get("approved") is True,
        "approved_by": approved_by or None,
        "approval_scope": scope or None,
        "allowed_action_ids": sorted(allowed_set),
        "invalid_reasons": [] if valid else [
            reason
            for reason, failed in [
                ("approval.approved must be true", approval.get("approved") is not True),
                ("approval.approved_by must be Kurt", approved_by.lower() not in {"kurt", "kurt iceberg"}),
                ("approval.approval_scope must include titan-control-mcp-v0.4", "titan-control-mcp-v0.4" not in scope),
                ("approval.allowed_action_ids must include every requested action", not bool(allowed_set) or not set(action_ids).issubset(allowed_set)),
            ]
            if failed
        ],
    }


def run_limited_action(action_id: str, execute: bool) -> dict[str, Any]:
    spec = LIMITED_ACTION_ALLOWLIST[action_id]
    command = spec["command"]
    item: dict[str, Any] = {
        "action_id": action_id,
        "description": spec["description"],
        "command": command,
        "command_string": command_string(command),
        "approved_by_allowlist": True,
        "executed": False,
        "returncode": None,
        "timed_out": False,
        "stdout_preview": "",
        "stderr_preview": "",
    }
    if not execute:
        return item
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
        item.update({
            "executed": True,
            "returncode": completed.returncode,
            "stdout_preview": sanitize_output(completed.stdout),
            "stderr_preview": sanitize_output(completed.stderr, max_chars=900),
        })
    except subprocess.TimeoutExpired as exc:
        item.update({
            "executed": True,
            "returncode": None,
            "timed_out": True,
            "stdout_preview": sanitize_output(exc.stdout or ""),
            "stderr_preview": sanitize_output(exc.stderr or "", max_chars=900),
        })
    return item


def summarize_limited_action(arguments: dict[str, Any]) -> dict[str, Any]:
    action_ids = parse_action_ids(arguments)
    execute_requested = bool(arguments.get("execute", False))
    allowlist_failures = validate_limited_action_allowlist()
    unknown_actions = [action_id for action_id in action_ids if action_id not in LIMITED_ACTION_ALLOWLIST]
    approval = approval_status(arguments, action_ids)
    unauthorized_actions = [action_id for action_id in action_ids if action_id not in set(approval.get("allowed_action_ids", []))]
    execution_enabled = execute_requested and approval["valid"] and not unknown_actions and not allowlist_failures
    results = [run_limited_action(action_id, execution_enabled) for action_id in action_ids if action_id in LIMITED_ACTION_ALLOWLIST]
    executed_count = sum(1 for item in results if item["executed"])
    passed_count = sum(1 for item in results if item["executed"] and item["returncode"] == 0)
    failed_count = sum(1 for item in results if item["executed"] and item["returncode"] not in (0, None))
    return {
        "protocol_id": "titan-control-mcp-limited-action-v0.4",
        "generated_at": now_iso(),
        "status": "executed" if execution_enabled else "plan_only_or_rejected",
        "mode": "execute_human_approved_allowlist" if execution_enabled else "plan_only_or_rejected",
        "execution_requested": execute_requested,
        "execution_enabled": execution_enabled,
        "approval": approval,
        "requested_actions": action_ids,
        "unknown_actions": unknown_actions,
        "unauthorized_actions": unauthorized_actions,
        "allowlist_failures": allowlist_failures,
        "results": results,
        "summary": {
            "actions_requested": len(action_ids),
            "actions_known": len(action_ids) - len(unknown_actions),
            "actions_executed": executed_count,
            "actions_passed": passed_count,
            "actions_failed": failed_count,
            "actions_timed_out": sum(1 for item in results if item["timed_out"]),
        },
        "side_effect_flags": {
            "telegram_message_sent": False,
            "specialist_mentioned": False,
            "service_restarted": False,
            "runtime_operation_performed": False,
            "profile_mutated": False,
            "config_mutated": False,
            "secret_read": False,
            "raw_log_read": False,
            "raw_session_read": False,
            "memory_store_read": False,
            "database_row_read": False,
            "backup_or_restore_performed": False,
            "cloud_sync_performed": False,
            "production_mutation_performed": False,
            "patch_created": False,
            "repair_applied": False,
        },
        "forbidden_actions": [
            "No arbitrary shell command; command must match an exact allowlist action id.",
            "No Hermes runtime/profile/config mutation.",
            "No Telegram send, service restart, private-data read, backup/restore, cloud sync, commit, or archive.",
            "No patch creation or repair application in v0.4.",
        ],
    }


def summarize_closed_loop() -> dict[str, Any]:
    report = build_closed_loop_report()
    source = report.get("source_chain_summary", {})
    loop = report.get("loop_summary", {})
    stages = [
        {
            "stage_id": stage.get("stage_id"),
            "protocol_id": stage.get("protocol_id"),
            "status": stage.get("status"),
            "color": stage.get("color"),
            "score": stage.get("score"),
            "path": stage.get("path"),
        }
        for stage in report.get("loop_stages", [])
    ]
    stage_count = int(source.get("stage_count") or len(stages))
    verified = int(source.get("verified_stage_count") or sum(1 for stage in stages if stage.get("status") == "pass"))
    percent = int(round((verified / stage_count) * 100)) if stage_count else 0
    return {
        "protocol_id": report.get("protocol_id"),
        "status": report.get("status"),
        "generated_at": report.get("generated_at"),
        "percent": percent,
        "progress_bar": progress_bar(percent),
        "stage_count": stage_count,
        "verified_stage_count": verified,
        "overall_color": source.get("overall_color"),
        "overall_score": source.get("overall_score"),
        "loop_complete": loop.get("self_evolution_loop_complete"),
        "human_gate_required": loop.get("human_gate_required"),
        "archive_permission_granted": loop.get("archive_permission_granted"),
        "recommended_next_step": loop.get("recommended_next_step"),
        "stages": stages,
        "validation": report.get("validation", {}),
    }


def summarize_health() -> dict[str, Any]:
    payload = build_health_payload()
    return {
        "protocol_id": payload.get("protocol_id"),
        "status": payload.get("status"),
        "generated_at": payload.get("generated_at"),
        "overall_color": payload.get("overall_color"),
        "overall_score": payload.get("overall_score"),
        "recommended_next_slice": payload.get("recommended_next_slice"),
        "domains": [
            {
                "id": item.get("id"),
                "label": item.get("label"),
                "color": item.get("color"),
                "score": item.get("score"),
                "recommended_action": item.get("recommended_action"),
            }
            for item in payload.get("health_domains", [])
        ],
        "self_evolution_permissions": payload.get("self_evolution_permissions", {}),
        "validation": payload.get("validation", {}),
        "raw_payload": payload,
    }


def summarize_repair_proposals() -> dict[str, Any]:
    """Generate non-executing repair proposals from the live health radar payload."""
    health = summarize_health()
    radar = health.pop("raw_payload")
    domains = radar.get("health_domains", []) if isinstance(radar.get("health_domains"), list) else []
    non_green_domains = [item for item in domains if isinstance(item, dict) and str(item.get("color", "unknown")) != "green"]
    proposals = [blueprint_for_domain(domain, radar) for domain in non_green_domains]
    validation = radar.get("validation", {}) if isinstance(radar.get("validation"), dict) else {}
    errors = [f"source radar error: {item}" for item in validation.get("errors", []) if isinstance(item, str)]
    warnings = [f"source radar warning: {item}" for item in validation.get("warnings", []) if isinstance(item, str)]
    return {
        "protocol_id": "titan-repair-proposal-generator-v0.3",
        "generated_at": now_iso(),
        "status": "pass" if not errors and radar.get("status") != "blocked" else "blocked",
        "mode": "non_executing_draft",
        "source_radar": {
            "protocol_id": radar.get("protocol_id"),
            "generated_at": radar.get("generated_at"),
            "status": radar.get("status"),
            "overall_color": radar.get("overall_color"),
            "overall_score": radar.get("overall_score"),
            "warning_count": len(validation.get("warnings", [])) if isinstance(validation.get("warnings"), list) else 0,
            "error_count": len(validation.get("errors", [])) if isinstance(validation.get("errors"), list) else 0,
        },
        "proposal_summary": {
            "proposal_count": len(proposals),
            "yellow_domain_count": sum(1 for item in non_green_domains if str(item.get("color", "unknown")) == "yellow"),
            "red_domain_count": sum(1 for item in non_green_domains if str(item.get("color", "unknown")) == "red"),
            "approval_required_count": len(proposals),
            "recommended_next_slice": "titan-sandbox-patch-lane-v0.4" if proposals else "none",
        },
        "repair_proposals": proposals,
        "capabilities": CAPABILITIES,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
    }


def build_approval_card(proposal: dict[str, Any]) -> dict[str, Any]:
    proposal_id = str(proposal.get("proposal_id", "unknown"))
    domain_id = str(proposal.get("source_domain_id", "unknown"))
    risk_level = str(proposal.get("risk_level", "low"))
    risk_summary = [
        f"risk_level={risk_level}",
        f"source_domain_color={proposal.get('source_domain_color', 'unknown')}",
        "requires_fresh_approval",
    ]
    return {
        "schema_version": 1,
        "card_id": f"approval-{proposal_id}",
        "created_at": now_iso(),
        "source_proposal_id": proposal_id,
        "source_domain_id": domain_id,
        "source_domain_label": proposal.get("source_domain_label", domain_id),
        "source_domain_color": proposal.get("source_domain_color", "unknown"),
        "source_domain_score": proposal.get("source_domain_score", 0),
        "approval_state": "awaiting_kurt",
        "requires_kurt_approval": True,
        "decision": {
            "approved": False,
            "approved_by": None,
            "approved_at": None,
            "approval_scope": "none; generated Titan MCP approval card is not an approval",
            "available_decisions": ["approve_exact_scope", "hold", "revise", "reject"],
        },
        "requested_action": {
            "title": proposal.get("title", "Review Titan repair proposal"),
            "objective": proposal.get("target_outcome", "Review the proposed Titan repair before any action."),
            "proposal_mode": proposal.get("proposal_mode", "review_only"),
            "next_safe_slice": "titan-sandbox-patch-lane-v0.4",
        },
        "risk_profile": {
            "risk_level": risk_level,
            "risk_summary": risk_summary,
            "execution_allowed_now": False,
            "proposal_execution_allowed_now": bool(proposal.get("execution_allowed_now", False)),
            "requires_fresh_approval": True,
        },
        "permission_boundary": {
            "allowed_after_card_generation": [
                "Human review of this card",
                "Revise proposal wording or scope",
                "Generate a later sandbox patch only after fresh Kurt approval",
            ],
            "forbidden_by_this_card": [
                "This card does not approve execution",
                "No patch creation or repair application",
                "No Hermes runtime/profile/config mutation",
                "No Telegram send, service restart, private-data read, backup/restore, cloud sync, commit, or archive",
            ],
            "mcp_execution_boundary": EXECUTION_BOUNDARY,
        },
        "rollback_plan": proposal.get("rollback_plan", []),
        "verification_plan": proposal.get("verification_plan", []),
        "stop_conditions": proposal.get("stop_conditions", []),
        "evidence_refs": proposal.get("evidence_refs", []),
        "privacy_policy": {
            "store_private_telegram_content": False,
            "store_credentials": False,
            "read_sessions_or_logs": False,
            "notes": "Titan Control MCP v0.4 emits an approval card object only; it does not grant approval or inspect runtime/private data.",
        },
    }


def summarize_approval_cards() -> dict[str, Any]:
    proposal_report = summarize_repair_proposals()
    proposals = proposal_report.get("repair_proposals", []) if isinstance(proposal_report.get("repair_proposals"), list) else []
    cards = [build_approval_card(proposal) for proposal in proposals if isinstance(proposal, dict)]
    return {
        "protocol_id": "titan-control-mcp-approval-card-v0.3",
        "generated_at": now_iso(),
        "status": "pass" if proposal_report.get("status") == "pass" else "blocked",
        "mode": "non_approving_draft",
        "source_repair_proposals": {
            "protocol_id": proposal_report.get("protocol_id"),
            "status": proposal_report.get("status"),
            "proposal_count": proposal_report.get("proposal_summary", {}).get("proposal_count"),
            "approval_required_count": proposal_report.get("proposal_summary", {}).get("approval_required_count"),
        },
        "approval_summary": {
            "approval_card_count": len(cards),
            "awaiting_kurt_count": sum(1 for card in cards if card.get("approval_state") == "awaiting_kurt"),
            "approved_count": 0,
            "execution_allowed_count": 0,
            "recommended_next_slice": "titan-sandbox-patch-lane-v0.4" if cards else "none",
        },
        "approval_cards": cards,
        "capabilities": CAPABILITIES,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": proposal_report.get("validation", {"errors": [], "warnings": []}),
    }


def summarize_control_tower() -> dict[str, Any]:
    snapshot = build_control_tower_snapshot()
    raw_active_feature = snapshot.get("active_feature")
    active_feature = raw_active_feature if isinstance(raw_active_feature, dict) else {}
    active_feature_label = raw_active_feature if isinstance(raw_active_feature, str) else active_feature.get("id")
    return {
        "generated_at": snapshot.get("generated_at"),
        "status": snapshot.get("control_tower", {}).get("status"),
        "mode": snapshot.get("control_tower", {}).get("mode"),
        "active_feature_id": active_feature.get("id"),
        "active_feature_status": active_feature.get("status"),
        "active_feature_label": active_feature_label,
        "branch": snapshot.get("branch"),
        "worktree_clean": snapshot.get("worktree_clean"),
        "dirty_entry_count": len(snapshot.get("dirty_entries", []) or []),
        "risk_flags": snapshot.get("risk_flags", {}),
        "health_radar": snapshot.get("health_radar", {}),
        "hermes_system_panel": snapshot.get("hermes_system_panel", {}),
        "second_brain_obsidian": snapshot.get("second_brain_obsidian", {}),
        "recommended_actions": snapshot.get("recommended_actions", []),
    }


def summarize_review_packet() -> dict[str, Any]:
    if not REVIEW_PACKET_PATH.is_file():
        return {
            "available": False,
            "path": str(REVIEW_PACKET_PATH.relative_to(REPO_ROOT)),
            "status": "missing",
            "review_packet_count": 0,
        }
    report = read_json(REVIEW_PACKET_PATH)
    summary = report.get("review_summary", {}) if isinstance(report.get("review_summary"), dict) else {}
    packets = report.get("review_packets", []) if isinstance(report.get("review_packets"), list) else []
    return {
        "available": True,
        "path": str(REVIEW_PACKET_PATH.relative_to(REPO_ROOT)),
        "protocol_id": report.get("protocol_id"),
        "status": report.get("status"),
        "mode": report.get("mode"),
        "review_packet_count": summary.get("review_packet_count", len(packets)),
        "ready_for_human_review_count": summary.get("ready_for_human_review_count"),
        "archive_ready_count": summary.get("archive_ready_count"),
        "needs_evidence_count": summary.get("needs_evidence_count"),
        "recommended_next_step": summary.get("recommended_next_step"),
        "review_color": summary.get("review_color"),
        "validation": report.get("validation", {}),
    }


def tool_titan_status(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    closed = summarize_closed_loop()
    health = summarize_health()
    control = summarize_control_tower()
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_status",
        "status": "pass" if closed.get("status") == "pass" and health.get("status") == "pass" else "degraded",
        "closed_loop": {
            key: closed.get(key)
            for key in (
                "percent",
                "progress_bar",
                "stage_count",
                "verified_stage_count",
                "overall_color",
                "overall_score",
                "loop_complete",
                "human_gate_required",
                "archive_permission_granted",
                "recommended_next_step",
            )
        },
        "health": {
            key: health.get(key)
            for key in ("status", "overall_color", "overall_score", "recommended_next_slice")
        },
        "control_tower": {
            key: control.get(key)
            for key in ("status", "mode", "active_feature_id", "active_feature_status", "branch", "worktree_clean", "dirty_entry_count")
        },
        "git": {
            "latest_commit": git_line(["rev-parse", "--short", "HEAD"]),
            "status_short": git_line(["status", "--short"]),
        },
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_progress(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    closed = summarize_closed_loop()
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_progress",
        "percent": closed["percent"],
        "progress_bar": closed["progress_bar"],
        "status": closed.get("status"),
        "overall_color": closed.get("overall_color"),
        "overall_score": closed.get("overall_score"),
        "stage_count": closed.get("stage_count"),
        "verified_stage_count": closed.get("verified_stage_count"),
        "stages": closed.get("stages"),
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_health_check(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    health = summarize_health()
    health.pop("raw_payload", None)
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_health_check",
        **health,
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_repair_proposal(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_repair_proposal",
        "summary": summarize_repair_proposals(),
        "capabilities": CAPABILITIES,
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_approval_card(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_approval_card",
        "summary": summarize_approval_cards(),
        "capabilities": CAPABILITIES,
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_limited_action(args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_limited_action",
        "summary": summarize_limited_action(args or {}),
        "capabilities": CAPABILITIES,
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_harness_control_tower(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "harness_control_tower",
        "summary": summarize_control_tower(),
        "execution_boundary": EXECUTION_BOUNDARY,
    }


def tool_titan_review_packet(_args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "tool": "titan_review_packet",
        "summary": summarize_review_packet(),
        "execution_boundary": EXECUTION_BOUNDARY,
    }


TOOL_HANDLERS: dict[str, Callable[[dict[str, Any] | None], dict[str, Any]]] = {
    "titan_status": tool_titan_status,
    "titan_progress": tool_titan_progress,
    "titan_health_check": tool_titan_health_check,
    "titan_repair_proposal": tool_titan_repair_proposal,
    "titan_approval_card": tool_titan_approval_card,
    "titan_limited_action": tool_titan_limited_action,
    "harness_control_tower": tool_harness_control_tower,
    "titan_review_packet": tool_titan_review_packet,
}

TOOL_DESCRIPTIONS: dict[str, str] = {
    "titan_status": "Read-only summary of Titan closed-loop, health, and Harness Control Tower state.",
    "titan_progress": "Read-only Titan progress percentage, progress bar, and stage rollup.",
    "titan_health_check": "Read-only Titan self-health radar summary.",
    "titan_repair_proposal": "Generate non-executing draft repair proposals from the current Titan health radar.",
    "titan_approval_card": "Generate non-approving draft approval cards from current Titan repair proposals.",
    "titan_limited_action": "Run exact allowlisted repo-local actions only when valid Kurt approval is provided.",
    "harness_control_tower": "Read-only Harness Control Tower summary.",
    "titan_review_packet": "Read-only Titan review-packet summary.",
}


def tool_input_schema(name: str) -> dict[str, Any]:
    if name == "titan_limited_action":
        return {
            "type": "object",
            "properties": {
                "execute": {"type": "boolean", "description": "Must be true to run; false or omitted returns plan-only/rejected output."},
                "action_ids": {
                    "type": "array",
                    "items": {"type": "string", "enum": sorted(LIMITED_ACTION_ALLOWLIST)},
                    "description": "Exact allowlisted action IDs to plan or run.",
                },
                "approval": {
                    "type": "object",
                    "properties": {
                        "approved": {"type": "boolean"},
                        "approved_by": {"type": "string"},
                        "approval_scope": {"type": "string"},
                        "allowed_action_ids": {
                            "type": "array",
                            "items": {"type": "string", "enum": sorted(LIMITED_ACTION_ALLOWLIST)},
                        },
                    },
                    "required": ["approved", "approved_by", "approval_scope", "allowed_action_ids"],
                    "additionalProperties": True,
                },
            },
            "additionalProperties": False,
        }
    return {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    }


def tool_specs() -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "description": TOOL_DESCRIPTIONS[name],
            "inputSchema": tool_input_schema(name),
        }
        for name in TOOL_HANDLERS
    ]


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    if name not in TOOL_HANDLERS:
        raise ValueError(f"unknown Titan Control MCP tool: {name}")
    if name != "titan_limited_action" and arguments not in (None, {}):
        raise ValueError(f"{name} does not accept arguments in v0.4")
    payload = TOOL_HANDLERS[name](arguments or {})
    return redact(payload)


def jsonrpc_result(request_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def jsonrpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle_jsonrpc(request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")

    if request_id is None:
        # JSON-RPC notification: no response.
        return None

    if method == "initialize":
        return jsonrpc_result(
            request_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "titan-control", "version": "0.4.0"},
            },
        )
    if method == "ping":
        return jsonrpc_result(request_id, {})
    if method == "tools/list":
        return jsonrpc_result(request_id, {"tools": tool_specs()})
    if method == "tools/call":
        raw_params = request.get("params")
        params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}
        name = params.get("name")
        raw_args = params.get("arguments")
        args: dict[str, Any] = raw_args if isinstance(raw_args, dict) else {}
        if not isinstance(name, str):
            return jsonrpc_error(request_id, -32602, "tools/call requires a string tool name")
        try:
            payload = call_tool(name, args)
            return jsonrpc_result(
                request_id,
                {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(payload, ensure_ascii=False, indent=2),
                        }
                    ],
                    "isError": False,
                },
            )
        except Exception as exc:  # noqa: BLE001 - MCP should return structured tool errors.
            return jsonrpc_result(
                request_id,
                {
                    "content": [{"type": "text", "text": str(exc)}],
                    "isError": True,
                },
            )
    if method in {"resources/list", "prompts/list"}:
        key = "resources" if method == "resources/list" else "prompts"
        return jsonrpc_result(request_id, {key: []})
    return jsonrpc_error(request_id, -32601, f"method not found: {method}")


def serve_stdio() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("JSON-RPC request must be an object")
            response = handle_jsonrpc(request)
        except Exception as exc:  # noqa: BLE001 - protocol boundary.
            response = jsonrpc_error(None, -32700, f"parse or request error: {exc}")
        if response is not None:
            print(json.dumps(response, ensure_ascii=False), flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Titan Control MCP v0.4")
    parser.add_argument("--list-tools", action="store_true", help="Print tool specs and exit")
    parser.add_argument("--once", choices=sorted(TOOL_HANDLERS), help="Call one tool and print JSON")
    parser.add_argument("--args", default="{}", help="JSON object arguments for --once; v0.4 tools accept {} only unless the tool explicitly documents arguments")
    args = parser.parse_args()

    if args.list_tools:
        print(json.dumps({"protocol_id": PROTOCOL_ID, "tools": tool_specs(), "capabilities": CAPABILITIES, "execution_boundary": EXECUTION_BOUNDARY}, ensure_ascii=False, indent=2))
        return 0
    if args.once:
        parsed_args = json.loads(args.args)
        if not isinstance(parsed_args, dict):
            raise SystemExit("--args must decode to a JSON object")
        print(json.dumps(call_tool(args.once, parsed_args), ensure_ascii=False, indent=2))
        return 0
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
