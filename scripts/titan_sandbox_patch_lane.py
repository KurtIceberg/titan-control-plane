#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Sandbox Patch Lane v0.4 report.

This is a repo-local, non-executing sandbox-candidate generator. It reads the
approved Titan Repair Proposal Generator v0.3 report and turns each repair
proposal into a sandbox-only patch outline without applying repairs, mutating
runtime state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PROPOSAL_PATH = Path("outputs/reports/titan-repair-proposal-generator-v0.3.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_SANDBOX_PATCH_LANE_V0_4.md")
TEMPLATE_PATH = Path(".harness/templates/titan-sandbox-patch-lane.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-sandbox-patch-lane-v0-4-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-sandbox-patch-lane-v0.4.json")
OUT_MD = Path("outputs/reports/titan-sandbox-patch-lane-v0.4.md")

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
    "creates_candidate_patches": False,
    "applies_repairs": False,
    "executes_patch_actions": False,
}

CANDIDATE_DEFAULTS: dict[str, dict[str, Any]] = {
    "worktree_hygiene": {
        "title": "Sandbox the bounded Titan slice and prepare a verified candidate",
        "candidate_patch_outline": [
            "Open an isolated worktree for the approved Titan slice.",
            "Keep the candidate patch bounded to the approved low-risk surface.",
            "Run focused contract checks and diff review inside the sandbox.",
            "Convert the sandbox result into a verified-candidate review bundle.",
        ],
        "planned_files": [],
        "planned_commands": [
            "git diff --check",
            "python3 scripts/check_harness.py",
            "./scripts/run_tests.sh tests/test_harness_contract.py -q -k 'titan_'",
        ],
        "verification_plan": [
            "Re-run the Titan contract checks inside the sandbox.",
            "Re-run git diff --check after any file mutation.",
            "Capture a review packet before any future approval gate.",
        ],
        "rollback_plan": [
            "Discard the sandbox worktree if the candidate is rejected.",
            "Revert only the approved Titan slice if a later execution slice fails.",
        ],
        "stop_conditions": [
            "Stop if any command would touch runtime, secrets, private data, or Telegram.",
            "Stop if archive or commit is requested without Kurt saying 归档.",
            "Stop if the candidate requires a broader scope than the approved proposal.",
        ],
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


def proposal_report_path_from_cli(raw: str | None) -> Path:
    if raw is None:
        return REPO_ROOT / PROPOSAL_PATH
    path = Path(raw)
    return path if path.is_absolute() else REPO_ROOT / path


def build_candidate(proposal: dict[str, Any]) -> dict[str, Any]:
    domain_id = str(proposal.get("source_domain_id", "unknown"))
    defaults = CANDIDATE_DEFAULTS.get(domain_id, {})
    source_observations = proposal.get("source_observations", []) if isinstance(proposal.get("source_observations"), list) else []
    evidence_refs = proposal.get("evidence_refs", []) if isinstance(proposal.get("evidence_refs"), list) else []
    combined_evidence = sorted({rel for rel in [*evidence_refs] if rel})

    return {
        "candidate_id": f"sandbox-{domain_id.replace('_', '-')}",
        "source_proposal_id": str(proposal.get("proposal_id", "unknown")),
        "source_domain_id": domain_id,
        "source_domain_label": str(proposal.get("source_domain_label", domain_id)),
        "source_domain_color": str(proposal.get("source_domain_color", "unknown")),
        "source_domain_score": int(proposal.get("source_domain_score", 0) or 0),
        "candidate_state": "sandbox_outline_requires_approval",
        "patch_state": "outline_only",
        "sandbox_mode": "isolated_repo_worktree",
        "priority": str(proposal.get("priority", "medium")),
        "risk_level": str(proposal.get("risk_level", "low")),
        "execution_allowed_now": False,
        "requires_fresh_approval": True,
        "title": defaults.get("title", f"Sandbox candidate for {proposal.get('source_domain_label', domain_id)}"),
        "candidate_patch_outline": defaults.get(
            "candidate_patch_outline",
            ["Describe the smallest sandbox-only patch shape."]
        ),
        "planned_files": defaults.get("planned_files", []),
        "planned_commands": defaults.get("planned_commands", []),
        "verification_plan": defaults.get(
            "verification_plan",
            ["Run the smallest deterministic checks inside the sandbox."]
        ),
        "rollback_plan": defaults.get(
            "rollback_plan",
            ["Discard the sandbox worktree if the candidate is rejected."]
        ),
        "stop_conditions": defaults.get(
            "stop_conditions",
            ["Stop if the candidate would cross any stop line."]
        ),
        "evidence_refs": combined_evidence,
        "source_observations": [str(item) for item in source_observations],
    }


def build_report(proposal_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    proposal_report: dict[str, Any] | None = None

    if not proposal_path.is_file():
        errors.append(f"missing source proposal report: {relpath(proposal_path)}")
    else:
        try:
            proposal_report = load_json(proposal_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source proposal report: {type(exc).__name__}: {exc}")

    if proposal_report is None:
        proposal_report = {
            "protocol_id": "titan-repair-proposal-generator-v0.3",
            "status": "missing",
            "overall_color": "unknown",
            "overall_score": 0,
            "proposal_summary": {
                "proposal_count": 0,
                "approval_required_count": 0,
            },
            "repair_proposals": [],
            "validation": {"errors": [], "warnings": []},
        }

    source_validation = proposal_report.get("validation", {}) if isinstance(proposal_report.get("validation"), dict) else {}
    source_errors = source_validation.get("errors", []) if isinstance(source_validation.get("errors"), list) else []
    source_warnings = source_validation.get("warnings", []) if isinstance(source_validation.get("warnings"), list) else []
    proposals = proposal_report.get("repair_proposals", []) if isinstance(proposal_report.get("repair_proposals"), list) else []
    sandbox_candidates = [build_candidate(proposal) for proposal in proposals if isinstance(proposal, dict)]

    if source_warnings:
        warnings.extend(f"source proposal warning: {item}" for item in source_warnings)
    if source_errors:
        errors.extend(f"source proposal error: {item}" for item in source_errors)

    overall_color = str(proposal_report.get("overall_color", proposal_report.get("source_health", {}).get("overall_color", "unknown")))
    overall_score = proposal_report.get("overall_score", proposal_report.get("source_health", {}).get("overall_score", 0))
    overall_score = float(overall_score or 0)
    source_status = str(proposal_report.get("status", "unknown"))
    status = "pass" if not errors and source_status != "blocked" else "blocked"

    proposal_summary = proposal_report.get("proposal_summary", {}) if isinstance(proposal_report.get("proposal_summary"), dict) else {}
    approval_required_count = int(proposal_summary.get("approval_required_count", len(sandbox_candidates)) or 0)
    candidate_count = len(sandbox_candidates)
    overall_lane_color = overall_color if overall_color in {"green", "yellow", "red"} else ("yellow" if candidate_count else "green")

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-sandbox-patch-lane-v0.4",
        "generated_at": now_iso(),
        "status": status,
        "mode": "sandbox_candidate_outline",
        "source_repair_report": {
            "path": relpath(proposal_path),
            "protocol_id": proposal_report.get("protocol_id", "unknown"),
            "generated_at": proposal_report.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": overall_score,
            "proposal_count": proposal_summary.get("proposal_count", candidate_count),
            "approval_required_count": approval_required_count,
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "source_repair_summary": {
            "overall_color": overall_color,
            "overall_score": overall_score,
            "proposal_count": proposal_summary.get("proposal_count", candidate_count),
            "approval_required_count": approval_required_count,
            "warning_count": len(source_warnings),
            "error_count": len(source_errors),
        },
        "lane_summary": {
            "candidate_count": candidate_count,
            "sandbox_only": True,
            "execution_allowed_now": False,
            "requires_fresh_approval_count": candidate_count,
            "recommended_next_slice": "titan-verified-candidate-review-v0.5",
            "lane_color": overall_lane_color,
        },
        "sandbox_patch_candidates": sandbox_candidates,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
        "evidence_refs": [
            relpath(PROTOCOL_PATH),
            relpath(PROPOSAL_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
            "scripts/titan_repair_proposal_generator.py",
            "scripts/titan_sandbox_patch_lane.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_repair_report"]
    summary = report["lane_summary"]
    lines = [
        "# 合体泰坦系统 Sandbox Patch Lane v0.4",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source proposal report: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Candidate count: {summary['candidate_count']}",
        f"- Recommended next slice: {summary['recommended_next_slice']}",
        "",
        "## Sandbox Candidates",
    ]
    if not report["sandbox_patch_candidates"]:
        lines.append("- No repair proposals were available to convert into sandbox candidates.")
    for candidate in report["sandbox_patch_candidates"]:
        lines.extend(
            [
                f"- **{candidate['source_domain_label']}** ({candidate['source_domain_color']}): {candidate['title']}",
                f"  - sandbox mode: {candidate['sandbox_mode']}",
                f"  - approval: required",
                f"  - outline: {'; '.join(candidate['candidate_patch_outline'])}",
                f"  - commands: {'; '.join(candidate['planned_commands'])}",
                f"  - non-executing: {str(candidate['execution_allowed_now']).lower()}",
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
            "- This lane drafts sandbox-only patch outlines. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or approve itself.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Sandbox Patch Lane v0.4")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--proposal-report", help="Optional source proposal report JSON path.")
    args = parser.parse_args()

    proposal_path = proposal_report_path_from_cli(args.proposal_report)
    report = build_report(proposal_path)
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
                    "candidate_count": report["lane_summary"]["candidate_count"],
                    "recommended_next_slice": report["lane_summary"]["recommended_next_slice"],
                    "validation": report["validation"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
