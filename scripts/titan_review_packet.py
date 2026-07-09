#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Review Packet Lane v0.8 report.

This is a repo-local, non-executing archive-readiness generator. It reads the
approved Titan Apply Execution Lane v0.7 report and turns each apply receipt
into a human-reviewable review packet without archiving, applying repairs,
mutating runtime state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = Path("outputs/reports/titan-apply-execution-v0.7.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_REVIEW_PACKET_LANE_V0_8.md")
TEMPLATE_PATH = Path(".harness/templates/titan-review-packet.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-review-packet-v0-8-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-review-packet-v0.8.json")
OUT_MD = Path("outputs/reports/titan-review-packet-v0.8.md")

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
    "creates_review_packets": False,
    "creates_candidate_patches": False,
    "applies_repairs": False,
    "executes_patch_actions": False,
}

REVIEW_DEFAULTS: dict[str, dict[str, Any]] = {
    "worktree_hygiene": {
        "title": "Review the Titan apply-execution evidence and confirm archive readiness",
        "review_checklist": [
            "Confirm the source apply-execution report exists and is readable.",
            "Confirm receipt template fields are present or explicitly blank.",
            "Confirm execution is not claimed without authorization.",
            "Confirm archive permission remains false.",
            "Confirm the next step is Kurt review, not automation.",
        ],
        "review_findings": [
            "Apply execution receipt template remains blank and does not prove execution.",
            "Execution authorization remains false in the current report.",
            "Archive permission remains false.",
            "The source report inherits the dirty worktree warning and stays yellow.",
        ],
        "archive_requirement": {
            "fresh_kurt_approval_required": True,
            "archive_gate": "Kurt review after apply evidence inspection",
            "archive_scope": "repo-local Titan review only",
        },
        "archive_preview": [
            "Consolidate the v0.7 receipt template into a review packet.",
            "Keep archive permission false until Kurt says 归档.",
            "Do not infer archive readiness from a blank receipt template.",
        ],
        "rollback_plan": [
            "Discard the review packet if the source report is rejected.",
            "Recompute from the source apply-execution report if inputs change.",
        ],
        "next_step": "Kurt review after apply evidence inspection",
    }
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



def git_line(args: list[str]) -> str:
    try:
        result = subprocess.run(
            args,
            cwd=REPO_ROOT,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
        )
        return result.stdout.strip()
    except Exception as exc:  # pragma: no cover - defensive metadata only
        return f"unavailable: {exc}"



def evidence_complete(evidence: dict[str, Any] | None) -> bool:
    if not isinstance(evidence, dict):
        return False
    for field in REQUIRED_EXECUTION_FIELDS:
        value = evidence.get(field)
        if value in (None, "") or value == []:
            return False
    return True



def receipt_errors(receipt: dict[str, Any]) -> list[str]:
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



def build_packet(
    receipt: dict[str, Any],
    source_report: dict[str, Any],
    source_path: Path,
    git_status_short: str,
    git_latest_commit: str,
) -> dict[str, Any]:
    approval_card_id = str(receipt.get("approval_card_id", "unknown"))
    candidate_id = approval_card_id.removeprefix("approval-") or approval_card_id
    domain_id = str(receipt.get("source_domain_id", "unknown"))
    defaults = REVIEW_DEFAULTS.get(domain_id, REVIEW_DEFAULTS["worktree_hygiene"])
    source_validation = source_report.get("validation", {}) if isinstance(source_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    evidence = receipt.get("execution_evidence") if isinstance(receipt.get("execution_evidence"), dict) else None
    errors = receipt_errors(receipt)
    evidence_ok = evidence_complete(evidence)
    git_dirty = bool(git_status_short)
    archive_ready = bool(
        not errors
        and source_report.get("status", "unknown") == "pass"
        and not source_errors
        and not source_warnings
        and not git_dirty
        and evidence_ok
        and receipt.get("execution_authorized") is True
        and receipt.get("execution_performed") is True
    )
    review_state = "ready_for_kurt_archive" if archive_ready else "review_only"
    source_observations = [str(item) for item in source_warnings]
    if git_dirty:
        source_observations.append(f"git status --short: {git_status_short}")
        source_observations.append("dirty worktree: treat as bounded in-progress slice")

    return {
        "packet_id": f"review-{candidate_id}",
        "source_receipt_id": str(receipt.get("receipt_id", "unknown")),
        "source_approval_card_id": approval_card_id,
        "source_candidate_id": candidate_id,
        "source_domain_id": domain_id,
        "source_domain_label": str(receipt.get("source_domain_label", domain_id)),
        "source_domain_color": str(receipt.get("source_domain_color", "unknown")),
        "source_domain_score": int(receipt.get("source_domain_score", 0) or 0),
        "packet_state": "draft_for_human_review",
        "review_state": review_state,
        "archive_ready": archive_ready,
        "archive_permission_granted": False,
        "requires_fresh_approval": True,
        "title": defaults.get("title", "Review the Titan apply-execution evidence and confirm archive readiness"),
        "review_checklist": [str(item) for item in defaults.get("review_checklist", [])],
        "review_findings": [str(item) for item in defaults.get("review_findings", [])],
        "archive_requirement": {
            "fresh_kurt_approval_required": True,
            "archive_gate": defaults.get("archive_requirement", {}).get("archive_gate", "Kurt review after apply evidence inspection"),
            "archive_scope": defaults.get("archive_requirement", {}).get("archive_scope", "repo-local Titan review only"),
        },
        "archive_preview": [str(item) for item in defaults.get("archive_preview", [])],
        "rollback_plan": [str(item) for item in defaults.get("rollback_plan", [])],
        "next_step": defaults.get("next_step", "Kurt review after apply evidence inspection"),
        "evidence_refs": sorted({
            relpath(source_path),
            relpath(PROTOCOL_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
            "scripts/titan_apply_execution.py",
            "scripts/titan_review_packet.py",
        }),
        "source_observations": source_observations,
    }



def build_report(source_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    source_report: dict[str, Any] | None = None

    if not source_path.is_file():
        errors.append(f"missing source apply-execution report: {relpath(source_path)}")
    else:
        try:
            source_report = load_json(source_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source apply-execution report: {type(exc).__name__}: {exc}")

    if source_report is None:
        source_report = {
            "protocol_id": "titan-apply-execution-v0.7",
            "status": "missing",
            "source_approval_summary": {
                "overall_color": "unknown",
                "overall_score": 0,
                "approval_card_count": 0,
                "pending_count": 0,
                "granted_count": 0,
            },
            "source_apply_execution_summary": {
                "overall_color": "unknown",
                "overall_score": 0,
                "receipt_count": 0,
                "template_count": 0,
                "execution_authorized_count": 0,
                "execution_performed_count": 0,
            },
            "apply_receipts": [],
            "validation": {"errors": [], "warnings": []},
        }

    source_validation = source_report.get("validation", {}) if isinstance(source_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    source_approval_summary = source_report.get("source_approval_summary", {}) if isinstance(source_report.get("source_approval_summary"), dict) else {}
    apply_summary = source_report.get("apply_summary", {}) if isinstance(source_report.get("apply_summary"), dict) else {}
    receipts = source_report.get("apply_receipts", []) if isinstance(source_report.get("apply_receipts"), list) else []

    git_status_short = git_line(["git", "status", "--short"])
    git_latest_commit = git_line(["git", "log", "--oneline", "-1"])

    review_packets = [
        build_packet(receipt, source_report, source_path, git_status_short, git_latest_commit)
        for receipt in receipts
        if isinstance(receipt, dict)
    ]

    if source_warnings:
        warnings.extend(f"source apply-execution warning: {item}" for item in source_warnings)
    if source_errors:
        errors.extend(f"source apply-execution error: {item}" for item in source_errors)

    overall_color = str(apply_summary.get("apply_color", source_report.get("source_apply_execution_summary", {}).get("overall_color", "unknown")))
    overall_score = source_approval_summary.get("overall_score", source_report.get("source_apply_execution_summary", {}).get("overall_score", 0))
    overall_score = float(overall_score or 0)
    source_status = str(source_report.get("status", "unknown"))
    status = "pass" if not errors and source_status != "blocked" else "blocked"

    packet_count = len(review_packets)
    ready_for_human_review_count = sum(1 for packet in review_packets if packet["packet_state"] == "draft_for_human_review")
    archive_ready_count = sum(1 for packet in review_packets if packet["archive_ready"])
    needs_evidence_count = sum(1 for packet in review_packets if not packet["archive_ready"])
    review_summary = {
        "review_packet_count": packet_count,
        "ready_for_human_review_count": ready_for_human_review_count,
        "archive_ready_count": archive_ready_count,
        "needs_evidence_count": needs_evidence_count,
        "recommended_next_step": REVIEW_DEFAULTS["worktree_hygiene"]["next_step"],
        "review_color": overall_color if overall_color in {"green", "yellow", "red"} else ("yellow" if packet_count else "green"),
    }

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-review-packet-v0.8",
        "generated_at": now_iso(),
        "status": status,
        "mode": "review_packet_draft",
        "source_apply_execution": {
            "path": relpath(source_path),
            "protocol_id": source_report.get("protocol_id", "unknown"),
            "generated_at": source_report.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": overall_score,
            "receipt_count": len(receipts),
            "template_count": int(apply_summary.get("template_count", len(receipts))),
            "execution_authorized_count": int(apply_summary.get("execution_authorized_count", 0)),
            "execution_performed_count": int(apply_summary.get("execution_performed_count", 0)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_approval_summary": {
            "overall_color": str(source_approval_summary.get("overall_color", "unknown")),
            "overall_score": float(source_approval_summary.get("overall_score", 0) or 0),
            "approval_card_count": int(source_approval_summary.get("approval_card_count", 0)),
            "pending_count": int(source_approval_summary.get("pending_count", 0)),
            "granted_count": int(source_approval_summary.get("granted_count", 0)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_apply_execution_summary": {
            "overall_color": overall_color,
            "overall_score": overall_score,
            "receipt_count": len(receipts),
            "template_count": int(apply_summary.get("template_count", len(receipts))),
            "execution_authorized_count": int(apply_summary.get("execution_authorized_count", 0)),
            "execution_performed_count": int(apply_summary.get("execution_performed_count", 0)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "review_summary": review_summary,
        "review_packets": review_packets,
        "git_metadata": {
            "latest_commit": git_latest_commit,
            "status_short": git_status_short,
            "dirty": bool(git_status_short),
        },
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
            "scripts/titan_apply_execution.py",
            "scripts/titan_review_packet.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload



def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_apply_execution"]
    summary = report["review_summary"]
    lines = [
        "# 合体泰坦系统 Review Packet Lane v0.8",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source apply execution: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Review packets: {summary['review_packet_count']}",
        f"- Recommended next step: {summary['recommended_next_step']}",
        f"- Git dirty: {str(report['git_metadata']['dirty']).lower()}",
        "",
        "## Review Packets",
    ]
    if not report["review_packets"]:
        lines.append("- No apply-execution receipts were available to convert into review packets.")
    for packet in report["review_packets"]:
        lines.extend(
            [
                f"- **{packet['source_domain_label']}** ({packet['source_domain_color']}): {packet['title']}",
                f"  - packet state: {packet['packet_state']}",
                f"  - review state: {packet['review_state']}",
                f"  - archive ready: {str(packet['archive_ready']).lower()}",
                f"  - archive permission granted: {str(packet['archive_permission_granted']).lower()}",
                f"  - archive gate: {packet['archive_requirement']['archive_gate']}",
                f"  - next step: {packet['next_step']}",
            ]
        )
    lines.extend(
        [
            "",
            "## Git Metadata",
            f"- latest commit: {report['git_metadata']['latest_commit']}",
            f"- status short: {report['git_metadata']['status_short']}",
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
            "- This lane consolidates evidence only. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve archive.",
        ]
    )
    return "\n".join(lines) + "\n"



def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")



def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Review Packet Lane v0.8")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--source-apply-execution", help="Optional source apply-execution JSON path.")
    args = parser.parse_args()

    source_path = source_report_path_from_cli(args.source_apply_execution)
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
                    "review_packet_count": report["review_summary"]["review_packet_count"],
                    "recommended_next_step": report["review_summary"]["recommended_next_step"],
                    "validation": report["validation"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
