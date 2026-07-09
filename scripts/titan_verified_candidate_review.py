#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Verified Candidate Review Lane v0.5 report.

This is a repo-local, non-executing review-packet generator. It reads the
approved Titan Sandbox Patch Lane v0.4 report and turns each sandbox candidate
into a human-reviewable verified-candidate packet without applying repairs,
mutating runtime state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = Path("outputs/reports/titan-sandbox-patch-lane-v0.4.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_VERIFIED_CANDIDATE_REVIEW_LANE_V0_5.md")
TEMPLATE_PATH = Path(".harness/templates/titan-verified-candidate-review.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-verified-candidate-review-v0-5-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-verified-candidate-review-v0.5.json")
OUT_MD = Path("outputs/reports/titan-verified-candidate-review-v0.5.md")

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
        "title": "Review the sandbox candidate and confirm it is ready for human review",
        "human_review_focus": [
            "bounded Titan slice scope",
            "verification plan completeness",
            "rollback plan completeness",
            "approval gate clarity",
        ],
        "review_findings": [
            "Candidate remains sandbox-only and no patch is applied.",
            "Rollback plan is present and bounded.",
            "Fresh Kurt approval is still required before any apply lane.",
            "Verification commands stay repo-local and non-destructive.",
        ],
        "review_checklist": [
            "Confirm the sandbox candidate outline exists and is non-empty.",
            "Confirm the verification plan exists.",
            "Confirm the rollback plan exists.",
            "Confirm the approval requirement is explicit.",
            "Confirm the next slice is human-gated apply, not automatic execution.",
        ],
        "approval_gate": "Kurt review after sandbox evidence inspection",
        "rollback_plan": [
            "Discard the sandbox worktree if the candidate is rejected.",
            "Revert only the approved Titan slice if a later execution slice fails.",
        ],
        "next_step": "titan-human-gated-apply-v0.6",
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


def build_packet(candidate: dict[str, Any]) -> dict[str, Any]:
    domain_id = str(candidate.get("source_domain_id", "unknown"))
    defaults = REVIEW_DEFAULTS.get(domain_id, {})
    evidence_refs = candidate.get("evidence_refs", []) if isinstance(candidate.get("evidence_refs"), list) else []
    source_observations = candidate.get("source_observations", []) if isinstance(candidate.get("source_observations"), list) else []
    combined_evidence = sorted({rel for rel in [*evidence_refs, relpath(PROTOCOL_PATH), relpath(TEMPLATE_PATH), relpath(TASK_PACK_PATH)] if rel})

    return {
        "packet_id": f"review-{str(candidate.get('candidate_id', domain_id)).replace('_', '-')}",
        "source_candidate_id": str(candidate.get("candidate_id", "unknown")),
        "source_proposal_id": str(candidate.get("source_proposal_id", "unknown")),
        "source_domain_id": domain_id,
        "source_domain_label": str(candidate.get("source_domain_label", domain_id)),
        "source_domain_color": str(candidate.get("source_domain_color", "unknown")),
        "source_domain_score": int(candidate.get("source_domain_score", 0) or 0),
        "packet_state": "draft_for_human_review",
        "review_state": "review_only",
        "verification_state": "evidence_consolidated",
        "priority": str(candidate.get("priority", "medium")),
        "risk_level": str(candidate.get("risk_level", "low")),
        "execution_allowed_now": False,
        "requires_fresh_approval": True,
        "title": defaults.get("title", f"Review packet for {candidate.get('source_domain_label', domain_id)}"),
        "human_review_focus": defaults.get("human_review_focus", []),
        "review_findings": defaults.get("review_findings", []),
        "review_checklist": defaults.get("review_checklist", []),
        "approval_requirement": {
            "fresh_kurt_approval_required": True,
            "approval_gate": defaults.get("approval_gate", "Kurt review required"),
            "approval_scope": "repo-local Titan review only",
        },
        "rollback_plan": defaults.get("rollback_plan", []),
        "next_step": defaults.get("next_step", "titan-human-gated-apply-v0.6"),
        "candidate_patch_outline": [str(item) for item in candidate.get("candidate_patch_outline", []) if item],
        "planned_commands": [str(item) for item in candidate.get("planned_commands", []) if item],
        "planned_files": [str(item) for item in candidate.get("planned_files", []) if item],
        "verification_plan": [str(item) for item in candidate.get("verification_plan", []) if item],
        "evidence_refs": combined_evidence,
        "source_observations": [str(item) for item in source_observations],
    }


def build_report(source_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    source_report: dict[str, Any] | None = None

    if not source_path.is_file():
        errors.append(f"missing source sandbox report: {relpath(source_path)}")
    else:
        try:
            source_report = load_json(source_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source sandbox report: {type(exc).__name__}: {exc}")

    if source_report is None:
        source_report = {
            "protocol_id": "titan-sandbox-patch-lane-v0.4",
            "status": "missing",
            "overall_color": "unknown",
            "overall_score": 0,
            "sandbox_patch_candidates": [],
            "validation": {"errors": [], "warnings": []},
        }

    source_validation = source_report.get("validation", {}) if isinstance(source_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    candidates = source_report.get("sandbox_patch_candidates", []) if isinstance(source_report.get("sandbox_patch_candidates"), list) else []
    review_packets = [build_packet(candidate) for candidate in candidates if isinstance(candidate, dict)]

    if source_warnings:
        warnings.extend(f"source sandbox warning: {item}" for item in source_warnings)
    if source_errors:
        errors.extend(f"source sandbox error: {item}" for item in source_errors)

    overall_color = str(source_report.get("lane_summary", {}).get("lane_color", source_report.get("overall_color", "unknown")))
    overall_score = source_report.get("source_repair_report", {}).get("overall_score", source_report.get("overall_score", 0))
    overall_score = float(overall_score or 0)
    source_status = str(source_report.get("status", "unknown"))
    status = "pass" if not errors and source_status != "blocked" else "blocked"

    candidate_count = len(review_packets)
    packet_ready_count = sum(1 for packet in review_packets if packet["packet_state"] == "draft_for_human_review" and packet["verification_state"] == "evidence_consolidated")
    review_summary = {
        "packet_count": candidate_count,
        "ready_for_human_review_count": packet_ready_count,
        "evidence_consolidated_count": candidate_count,
        "approval_required_count": candidate_count,
        "recommended_next_slice": "titan-human-gated-apply-v0.6",
        "review_color": overall_color if overall_color in {"green", "yellow", "red"} else ("yellow" if candidate_count else "green"),
    }

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-verified-candidate-review-v0.5",
        "generated_at": now_iso(),
        "status": status,
        "mode": "review_packet_draft",
        "source_sandbox_lane": {
            "path": relpath(source_path),
            "protocol_id": source_report.get("protocol_id", "unknown"),
            "generated_at": source_report.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": overall_score,
            "candidate_count": len(candidates),
            "sandbox_only": bool(source_report.get("lane_summary", {}).get("sandbox_only", True)),
            "execution_allowed_now": bool(source_report.get("lane_summary", {}).get("execution_allowed_now", False)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_sandbox_summary": {
            "overall_color": overall_color,
            "overall_score": overall_score,
            "candidate_count": len(candidates),
            "sandbox_only": bool(source_report.get("lane_summary", {}).get("sandbox_only", True)),
            "execution_allowed_now": bool(source_report.get("lane_summary", {}).get("execution_allowed_now", False)),
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "review_summary": review_summary,
        "review_packets": review_packets,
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
            "scripts/titan_sandbox_patch_lane.py",
            "scripts/titan_verified_candidate_review.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_sandbox_lane"]
    summary = report["review_summary"]
    lines = [
        "# 合体泰坦系统 Verified Candidate Review Lane v0.5",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source sandbox report: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Packet count: {summary['packet_count']}",
        f"- Recommended next slice: {summary['recommended_next_slice']}",
        "",
        "## Review Packets",
    ]
    if not report["review_packets"]:
        lines.append("- No sandbox candidates were available to convert into review packets.")
    for packet in report["review_packets"]:
        lines.extend(
            [
                f"- **{packet['source_domain_label']}** ({packet['source_domain_color']}): {packet['title']}",
                f"  - packet state: {packet['packet_state']}",
                f"  - review state: {packet['review_state']}",
                f"  - verification state: {packet['verification_state']}",
                f"  - human review focus: {'; '.join(packet['human_review_focus'])}",
                f"  - findings: {'; '.join(packet['review_findings'])}",
                f"  - next step: {packet['next_step']}",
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
            "- This lane consolidates evidence only. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve a patch.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Verified Candidate Review Lane v0.5")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--source-sandbox", help="Optional source sandbox patch lane JSON path.")
    args = parser.parse_args()

    source_path = source_report_path_from_cli(args.source_sandbox)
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
                    "packet_count": report["review_summary"]["packet_count"],
                    "recommended_next_slice": report["review_summary"]["recommended_next_slice"],
                    "validation": report["validation"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
