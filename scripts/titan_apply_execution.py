#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Apply Execution Lane v0.7 report.

This is a repo-local, non-executing receipt-template generator. It reads the
approved Titan Human-Gated Apply Lane v0.6 report and turns each approval card
into an apply-execution receipt template without applying repairs, mutating
runtime state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = Path("outputs/reports/titan-human-gated-apply-v0.6.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_APPLY_EXECUTION_LANE_V0_7.md")
TEMPLATE_PATH = Path(".harness/templates/titan-apply-execution.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-apply-execution-v0-7-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-apply-execution-v0.7.json")
OUT_MD = Path("outputs/reports/titan-apply-execution-v0.7.md")

REQUIRED_EXECUTION_FIELDS = [
    "executor_profile",
    "approved_scope",
    "commands_run",
    "files_changed",
    "verification_results",
    "rollback_status",
    "residual_risks",
]

EXECUTION_BOUNDARY = {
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
    "creates_apply_receipts": False,
    "creates_approval_cards": False,
    "creates_review_packets": False,
    "creates_candidate_patches": False,
    "applies_repairs": False,
    "executes_patch_actions": False,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def relpath(path: Path) -> str:
    if path.is_absolute() and path.is_relative_to(REPO_ROOT):
        return str(path.relative_to(REPO_ROOT))
    return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def source_report_path_from_cli(raw: str | None) -> Path:
    if raw is None:
        return REPO_ROOT / SOURCE_PATH
    path = Path(raw)
    return path if path.is_absolute() else REPO_ROOT / path


def build_receipt(card: dict[str, Any], source: str) -> dict[str, Any]:
    card_id = str(card.get("approval_id", "unknown"))
    approval_snapshot = {
        "approval_state": card.get("approval_state", "unknown"),
        "approval_required": bool(card.get("approval_required", True)),
        "approval_granted": bool(card.get("approval_granted", False)),
        "decision_required": card.get("decision_required", "Kurt explicit approval"),
        "decision_options": card.get("decision_options", ["approve", "hold", "revise"]),
        "approval_scope": card.get("apply_scope", "repo-local Titan apply gate only"),
    }
    execution_authorized = bool(card.get("approval_granted", False))
    return {
        "schema_version": 1,
        "receipt_id": f"receipt-{card_id}",
        "created_at": now_iso(),
        "source_approval_card": source,
        "approval_card_id": card_id,
        "receipt_state": "template",
        "execution_authorized": execution_authorized,
        "execution_performed": False,
        "non_execution_notice": "Generated receipt template only. This file is not evidence that execution happened.",
        "approval_snapshot": approval_snapshot,
        "requested_action": card.get("requested_action", ""),
        "source_domain_id": card.get("source_domain_id", "unknown"),
        "source_domain_label": card.get("source_domain_label", "unknown"),
        "source_domain_color": card.get("source_domain_color", "unknown"),
        "risk_profile": {
            "risk_level": card.get("risk_level", "low"),
            "source_domain_color": card.get("source_domain_color", "unknown"),
            "source_domain_score": card.get("source_domain_score", 0),
            "approval_required": bool(card.get("approval_required", True)),
            "approval_granted": bool(card.get("approval_granted", False)),
            "execution_allowed_now": bool(card.get("execution_allowed_now", False)),
        },
        "required_execution_fields": REQUIRED_EXECUTION_FIELDS,
        "execution_evidence": {
            "executor_profile": None,
            "approved_scope": None,
            "started_at": None,
            "completed_at": None,
            "commands_run": [],
            "files_changed": [],
            "verification_results": [],
            "rollback_status": "not_applicable_until_execution",
            "residual_risks": [],
        },
        "apply_preview": card.get("apply_preview", []),
        "rollback_plan": card.get("rollback_plan", []),
        "stop_conditions": card.get("approval_notes", []),
        "evidence_refs": sorted({
            source,
            relpath(PROTOCOL_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
        }),
        "privacy_policy": {
            "store_private_telegram_content": False,
            "store_credentials": False,
            "notes": "Apply Execution Lane v0.7 reads a Titan approval-card report and emits a repo-local receipt template only; it does not execute commands, approve actions, send messages, restart services, or inspect runtime/private data.",
        },
    }


def validate_filled_receipt(receipt: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    evidence = receipt.get("execution_evidence")
    if not isinstance(evidence, dict):
        return ["execution_evidence must be an object"]
    for field in REQUIRED_EXECUTION_FIELDS:
        value = evidence.get(field)
        if value in (None, "") or value == []:
            errors.append(f"missing execution_evidence.{field}")
    if receipt.get("execution_performed") is True and receipt.get("execution_authorized") is not True:
        errors.append("execution_performed cannot be true unless execution_authorized is true")
    return errors


def build_report(source_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    source_report: dict[str, Any] | None = None

    if not source_path.is_file():
        errors.append(f"missing source approval report: {relpath(source_path)}")
    else:
        try:
            source_report = load_json(source_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source approval report: {type(exc).__name__}: {exc}")

    if source_report is None:
        source_report = {
            "protocol_id": "titan-human-gated-apply-v0.6",
            "status": "missing",
            "source_verified_review_summary": {"overall_color": "unknown", "overall_score": 0},
            "apply_summary": {"approval_card_count": 0, "pending_count": 0, "granted_count": 0},
            "approval_cards": [],
            "validation": {"errors": [], "warnings": []},
        }

    source_validation = source_report.get("validation", {}) if isinstance(source_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    cards = source_report.get("approval_cards", []) if isinstance(source_report.get("approval_cards"), list) else []
    receipts = [build_receipt(card, relpath(source_path)) for card in cards if isinstance(card, dict)]

    if source_warnings:
        warnings.extend(f"source approval warning: {item}" for item in source_warnings)
    if source_errors:
        errors.extend(f"source approval error: {item}" for item in source_errors)

    overall_color = str(source_report.get("apply_summary", {}).get("apply_color", source_report.get("source_verified_review_summary", {}).get("overall_color", "unknown")))
    overall_score = source_report.get("source_verified_review_summary", {}).get("overall_score", 0)
    overall_score = float(overall_score or 0)
    source_status = str(source_report.get("status", "unknown"))
    status = "pass" if not errors and source_status != "blocked" else "blocked"

    receipt_count = len(receipts)
    template_count = sum(1 for receipt in receipts if receipt["receipt_state"] == "template")
    execution_authorized_count = sum(1 for receipt in receipts if receipt["execution_authorized"])
    execution_performed_count = sum(1 for receipt in receipts if receipt["execution_performed"])
    apply_summary = {
        "receipt_count": receipt_count,
        "template_count": template_count,
        "execution_authorized_count": execution_authorized_count,
        "execution_performed_count": execution_performed_count,
        "recommended_next_slice": "titan-review-packet-v0.8",
        "apply_color": overall_color if overall_color in {"green", "yellow", "red"} else ("yellow" if receipt_count else "green"),
    }

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-apply-execution-v0.7",
        "generated_at": now_iso(),
        "status": status,
        "mode": "apply_receipt_template",
        "source_approval_gate": {
            "path": relpath(source_path),
            "protocol_id": source_report.get("protocol_id", "unknown"),
            "generated_at": source_report.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": overall_score,
            "approval_card_count": int(source_report.get("apply_summary", {}).get("approval_card_count", receipt_count)),
            "pending_count": int(source_report.get("apply_summary", {}).get("pending_count", receipt_count)),
            "granted_count": int(source_report.get("apply_summary", {}).get("granted_count", 0)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_approval_summary": {
            "overall_color": overall_color,
            "overall_score": overall_score,
            "approval_card_count": int(source_report.get("apply_summary", {}).get("approval_card_count", receipt_count)),
            "pending_count": int(source_report.get("apply_summary", {}).get("pending_count", receipt_count)),
            "granted_count": int(source_report.get("apply_summary", {}).get("granted_count", 0)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "apply_summary": apply_summary,
        "apply_receipts": receipts,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
        "evidence_refs": [
            relpath(PROTOCOL_PATH),
            relpath(SOURCE_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
            "scripts/titan_human_gated_apply.py",
            "scripts/titan_apply_execution.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_approval_gate"]
    summary = report["apply_summary"]
    lines = [
        "# 合体泰坦系统 Apply Execution Lane v0.7",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source approval report: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Receipt count: {summary['receipt_count']}",
        f"- Recommended next slice: {summary['recommended_next_slice']}",
        "",
        "## Apply Receipts",
    ]
    if not report["apply_receipts"]:
        lines.append("- No approval cards were available to convert into apply receipts.")
    for receipt in report["apply_receipts"]:
        lines.extend(
            [
                f"- **{receipt['source_domain_label']}** ({receipt['source_domain_color']}): {receipt['receipt_id']}",
                f"  - receipt state: {receipt['receipt_state']}",
                f"  - execution authorized: {str(receipt['execution_authorized']).lower()}",
                f"  - execution performed: {str(receipt['execution_performed']).lower()}",
                f"  - requested action: {receipt['requested_action']}",
                f"  - non-execution: {receipt['non_execution_notice']}",
            ]
        )
    lines.extend(
        [
            "",
            "## Execution Boundary",
        ]
    )
    for key, value in report["execution_boundary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## Validation",
            f"- errors: {report['validation']['errors']}",
            f"- warnings: {report['validation']['warnings']}",
            "",
            "## Stop Line",
            "- This lane prepares evidence only. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Apply Execution Lane v0.7")
    parser.add_argument("approval_report", nargs="?", help="Path to an approval-card JSON or, with --validate-filled, a receipt JSON.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--validate-filled", action="store_true", help="Validate a filled receipt JSON instead of rendering a new template.")
    args = parser.parse_args()

    source_path = source_report_path_from_cli(args.approval_report)

    if args.validate_filled:
        payload = load_json(source_path)
        errors = validate_filled_receipt(payload)
        result = {"valid": not errors, "errors": errors}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    report = build_report(source_path)
    write_reports(report)

    if args.format == "markdown":
        print(render_markdown(report), end="")
    else:
        print(
            json.dumps(
                {
                    "ok": report["status"] == "pass",
                    "protocol_id": report["protocol_id"],
                    "status": report["status"],
                    "json": str(OUT_JSON),
                    "markdown": str(OUT_MD),
                    "receipt_count": report["apply_summary"]["receipt_count"],
                    "recommended_next_slice": report["apply_summary"]["recommended_next_slice"],
                    "validation": report["validation"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
