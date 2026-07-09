#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Human-Gated Apply Lane v0.6 report.

This is a repo-local, non-executing approval-card generator. It reads the
approved Titan Verified Candidate Review Lane v0.5 report and turns each review
packet into a human-gated apply card without applying repairs, mutating runtime
state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = Path("outputs/reports/titan-verified-candidate-review-v0.5.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_HUMAN_GATED_APPLY_LANE_V0_6.md")
TEMPLATE_PATH = Path(".harness/templates/titan-human-gated-apply.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-human-gated-apply-v0-6-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-human-gated-apply-v0.6.json")
OUT_MD = Path("outputs/reports/titan-human-gated-apply-v0.6.md")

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
    "creates_approval_cards": False,
    "creates_review_packets": False,
    "creates_candidate_patches": False,
    "applies_repairs": False,
    "executes_patch_actions": False,
}

APPROVAL_DEFAULTS: dict[str, dict[str, Any]] = {
    "worktree_hygiene": {
        "title": "Request Kurt approval for the verified Titan candidate",
        "decision_required": "Kurt explicit approval",
        "decision_options": ["approve", "hold", "revise"],
        "requested_action": "Apply the reviewed Titan candidate only after approval.",
        "apply_preview": [
            "Apply the bounded worktree hygiene Titan candidate after approval.",
            "Keep rollback available until the apply execution slice completes.",
            "Do not execute until Kurt explicitly approves this exact candidate.",
        ],
        "approval_notes": [
            "Approval card is non-executing.",
            "The candidate remains gated until Kurt approves the exact action.",
            "No runtime, Telegram, or service side effects are permitted here.",
        ],
        "next_step": "titan-apply-execution-v0.7",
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


def build_card(packet: dict[str, Any]) -> dict[str, Any]:
    domain_id = str(packet.get("source_domain_id", "unknown"))
    defaults = APPROVAL_DEFAULTS.get(domain_id, {})
    evidence_refs = packet.get("evidence_refs", []) if isinstance(packet.get("evidence_refs"), list) else []
    source_observations = packet.get("source_observations", []) if isinstance(packet.get("source_observations"), list) else []
    combined_evidence = sorted({rel for rel in [*evidence_refs, relpath(PROTOCOL_PATH), relpath(TEMPLATE_PATH), relpath(TASK_PACK_PATH)] if rel})

    return {
        "approval_id": f"approval-{str(packet.get('source_candidate_id', domain_id)).replace('_', '-')}",
        "source_packet_id": str(packet.get("packet_id", "unknown")),
        "source_candidate_id": str(packet.get("source_candidate_id", "unknown")),
        "source_proposal_id": str(packet.get("source_proposal_id", "unknown")),
        "source_domain_id": domain_id,
        "source_domain_label": str(packet.get("source_domain_label", domain_id)),
        "source_domain_color": str(packet.get("source_domain_color", "unknown")),
        "source_domain_score": int(packet.get("source_domain_score", 0) or 0),
        "approval_state": "pending_human_decision",
        "apply_state": "apply_gate_pending",
        "approval_required": True,
        "approval_granted": False,
        "execution_allowed_now": False,
        "title": defaults.get("title", f"Request approval for {packet.get('source_domain_label', domain_id)}"),
        "decision_required": defaults.get("decision_required", "Kurt explicit approval"),
        "decision_options": defaults.get("decision_options", ["approve", "hold", "revise"]),
        "requested_action": defaults.get("requested_action", "Apply the reviewed Titan candidate only after approval."),
        "apply_scope": "repo-local Titan apply gate only",
        "apply_preview": defaults.get("apply_preview", []),
        "approval_notes": defaults.get("approval_notes", []),
        "rollback_plan": [str(item) for item in packet.get("rollback_plan", []) if item],
        "next_step": defaults.get("next_step", "titan-apply-execution-v0.7"),
        "risk_level": str(packet.get("risk_level", "low")),
        "evidence_refs": combined_evidence,
        "source_observations": [str(item) for item in source_observations],
    }


def build_report(source_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    source_report: dict[str, Any] | None = None

    if not source_path.is_file():
        errors.append(f"missing source verified review report: {relpath(source_path)}")
    else:
        try:
            source_report = load_json(source_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source verified review report: {type(exc).__name__}: {exc}")

    if source_report is None:
        source_report = {
            "protocol_id": "titan-verified-candidate-review-v0.5",
            "status": "missing",
            "source_sandbox_summary": {"overall_color": "unknown", "overall_score": 0, "candidate_count": 0},
            "review_packets": [],
            "validation": {"errors": [], "warnings": []},
        }

    source_validation = source_report.get("validation", {}) if isinstance(source_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    packets = source_report.get("review_packets", []) if isinstance(source_report.get("review_packets"), list) else []
    approval_cards = [build_card(packet) for packet in packets if isinstance(packet, dict)]

    if source_warnings:
        warnings.extend(f"source verified-review warning: {item}" for item in source_warnings)
    if source_errors:
        errors.extend(f"source verified-review error: {item}" for item in source_errors)

    overall_color = str(source_report.get("review_summary", {}).get("review_color", source_report.get("source_sandbox_summary", {}).get("overall_color", "unknown")))
    overall_score = source_report.get("source_sandbox_summary", {}).get("overall_score", source_report.get("overall_score", 0))
    overall_score = float(overall_score or 0)
    source_status = str(source_report.get("status", "unknown"))
    status = "pass" if not errors and source_status != "blocked" else "blocked"

    card_count = len(approval_cards)
    pending_count = sum(1 for card in approval_cards if card["approval_state"] == "pending_human_decision")
    granted_count = sum(1 for card in approval_cards if card["approval_granted"])
    apply_summary = {
        "approval_card_count": card_count,
        "pending_count": pending_count,
        "granted_count": granted_count,
        "execution_allowed_now": False,
        "approval_granted": False,
        "recommended_next_slice": "titan-apply-execution-v0.7",
        "apply_color": overall_color if overall_color in {"green", "yellow", "red"} else ("yellow" if card_count else "green"),
    }

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-human-gated-apply-v0.6",
        "generated_at": now_iso(),
        "status": status,
        "mode": "approval_card_draft",
        "source_verified_review": {
            "path": relpath(source_path),
            "protocol_id": source_report.get("protocol_id", "unknown"),
            "generated_at": source_report.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": overall_score,
            "packet_count": len(packets),
            "ready_for_human_review_count": int(source_report.get("review_summary", {}).get("ready_for_human_review_count", len(packets))),
            "approval_required_count": int(source_report.get("review_summary", {}).get("approval_required_count", len(packets))),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_verified_review_summary": {
            "overall_color": overall_color,
            "overall_score": overall_score,
            "packet_count": len(packets),
            "ready_for_human_review_count": int(source_report.get("review_summary", {}).get("ready_for_human_review_count", len(packets))),
            "approval_required_count": int(source_report.get("review_summary", {}).get("approval_required_count", len(packets))),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "apply_summary": apply_summary,
        "approval_cards": approval_cards,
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
            "scripts/titan_verified_candidate_review.py",
            "scripts/titan_human_gated_apply.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_verified_review"]
    summary = report["apply_summary"]
    lines = [
        "# 合体泰坦系统 Human-Gated Apply Lane v0.6",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source verified review: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Approval cards: {summary['approval_card_count']}",
        f"- Recommended next slice: {summary['recommended_next_slice']}",
        "",
        "## Approval Cards",
    ]
    if not report["approval_cards"]:
        lines.append("- No verified review packets were available to convert into approval cards.")
    for card in report["approval_cards"]:
        lines.extend(
            [
                f"- **{card['source_domain_label']}** ({card['source_domain_color']}): {card['title']}",
                f"  - approval state: {card['approval_state']}",
                f"  - apply state: {card['apply_state']}",
                f"  - decision required: {card['decision_required']}",
                f"  - requested action: {card['requested_action']}",
                f"  - next step: {card['next_step']}",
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
            "- This lane requests permission only. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Human-Gated Apply Lane v0.6")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--source-review", help="Optional source verified review JSON path.")
    args = parser.parse_args()

    source_path = source_report_path_from_cli(args.source_review)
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
                    "approval_card_count": report["apply_summary"]["approval_card_count"],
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
