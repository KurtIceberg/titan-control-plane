#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Repair Proposal Generator v0.3 report.

This is a repo-local, non-executing draft generator. It reads the approved
Self-Health Radar v0.2 report and turns every non-green domain into a draft
repair proposal without applying repairs, mutating runtime state, sending
messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RADAR_PATH = Path("outputs/reports/titan-self-health-radar-v0.2.json")
PROTOCOL_PATH = Path("docs/ops/TITAN_REPAIR_PROPOSAL_GENERATOR_V0_3.md")
TEMPLATE_PATH = Path(".harness/templates/titan-repair-proposal-generator.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-repair-proposal-generator-v0-3-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-repair-proposal-generator-v0.3.json")
OUT_MD = Path("outputs/reports/titan-repair-proposal-generator-v0.3.md")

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
    "creates_repair_patches": False,
    "applies_repairs": False,
    "executes_repair_actions": False,
}

DOMAIN_DEFAULTS: dict[str, dict[str, Any]] = {
    "worktree_hygiene": {
        "title": "Review the bounded Titan slice and make the worktree archive-ready",
        "proposal_mode": "review_only",
        "priority": "medium",
        "risk_level": "low",
        "approval_gate": "Kurt review after diff inspection",
        "problem_statement": (
            "The Titan slice currently has dirty entries from the self-health and "
            "repair-proposal work, so the repository state is intentionally in-progress "
            "but not yet archive-ready."
        ),
        "target_outcome": (
            "Every dirty entry is explained, the approved Titan slice is separated from "
            "unrelated dirt, and the worktree stays explicitly in-progress or becomes "
            "archive-ready only after Kurt says 归档."
        ),
        "scope": [
            "Inspect the dirty set and source the changes.",
            "Verify the Titan docs/script/template/test edits stay internally consistent.",
            "Prepare an archive-ready summary only if Kurt later approves archive.",
        ],
        "non_goals": [
            "Do not commit or archive without Kurt saying 归档.",
            "Do not touch Hermes runtime, Telegram, secrets, backups, or cloud state.",
            "Do not widen permissions or auto-apply repairs.",
        ],
        "verification_plan": [
            "Run git diff --check.",
            "Run python3 scripts/check_harness.py.",
            "Run focused Titan contract tests.",
            "Rerun titan_self_health_radar.py after any source file change.",
        ],
        "rollback_plan": [
            "Revert only the approved Titan slice files if a candidate patch is rejected.",
            "Keep generated reports as evidence until Kurt decides otherwise.",
        ],
        "stop_conditions": [
            "If any command fails twice, stop and preserve evidence instead of broad retrying.",
            "If a command would mutate runtime, Telegram, secrets, or backups, stop immediately.",
            "If archive is requested but not approved, stop before commit or 归档.",
        ],
        "evidence_refs": [
            "outputs/reports/titan-self-health-radar-v0.2.json",
            "docs/ops/TITAN_SELF_HEALTH_RADAR_V0_2.md",
            "docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md",
            "scripts/titan_self_health_radar.py",
        ],
    },
    "runtime_boundaries": {
        "title": "Re-close any runtime boundary gap before repair work",
        "proposal_mode": "approval_required",
        "priority": "high",
        "risk_level": "high",
        "approval_gate": "Fresh Kurt approval plus Harness review packet",
        "problem_statement": (
            "One or more runtime or private-data risk flags are open, so repair drafting must "
            "stop until the stop lines are re-closed."
        ),
        "target_outcome": (
            "All risky gates remain closed, the boundary state is explicit, and any future "
            "repair path stays inside the approved repo-local control plane."
        ),
        "scope": [
            "Summarize the exact open risk flags.",
            "Identify the smallest safe closure or review action.",
            "Record the approval requirement before any later execution slice.",
        ],
        "non_goals": [
            "Do not mutate runtime, profile, provider, or gateway state.",
            "Do not touch private data, backups, or production rows.",
            "Do not attempt auto-repair or gate expansion.",
        ],
        "verification_plan": [
            "Re-read the control-plane status snapshot.",
            "Confirm all risky boundary flags are false.",
            "Run the relevant read-only status check again if needed.",
        ],
        "rollback_plan": [
            "Discard any candidate change that would touch runtime or private-data paths.",
            "Return to L0 observe mode until approval is renewed.",
        ],
        "stop_conditions": [
            "Stop if any runtime mutation would be required.",
            "Stop if the repair would need secrets, private Telegram content, or backups.",
            "Stop if approval scope is not explicit.",
        ],
        "evidence_refs": [
            "outputs/reports/titan-self-health-radar-v0.2.json",
            "docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md",
        ],
    },
    "harness_control_tower": {
        "title": "Restore Harness Control Tower readiness before repair drafting",
        "proposal_mode": "approval_required",
        "priority": "high",
        "risk_level": "medium",
        "approval_gate": "Harness review packet and Kurt approval",
        "problem_statement": "Harness Control Tower is not fully ready, so repair proposals should not advance until the control plane summary is healthy.",
        "target_outcome": "The control tower is green, read-only, and suitable as the source summary for downstream Titan repair drafting.",
        "scope": [
            "Refresh the control tower status summary.",
            "Locate the exact readiness gap.",
            "Prepare a low-risk follow-up slice only if Kurt approves it.",
        ],
        "non_goals": [
            "Do not restart Hermes services.",
            "Do not mutate profiles, providers, or memory.",
            "Do not execute or approve a repair.",
        ],
        "verification_plan": [
            "Run the control tower status script.",
            "Confirm the readiness field is green.",
            "Keep the output read-only and repo-local.",
        ],
        "rollback_plan": [
            "Back out any candidate text change that weakens the boundary.",
            "Keep the control tower as a status source, not a runtime supervisor.",
        ],
        "stop_conditions": [
            "Stop if the fix would require a restart or runtime mutation.",
            "Stop if any approval gate is still open.",
        ],
        "evidence_refs": [
            "scripts/harness_control_tower.py",
            "docs/ops/HARNESS_CONTROL_TOWER_V0_1.md",
            "outputs/reports/harness-control-tower-v0-1.json",
        ],
    },
    "hermes_system_panel": {
        "title": "Refresh Hermes system panel readiness before any repair drafting",
        "proposal_mode": "approval_required",
        "priority": "high",
        "risk_level": "medium",
        "approval_gate": "Fresh Kurt approval after read-only status review",
        "problem_statement": "Hermes system visibility is not fully green, so downstream repair drafting should wait for a clean, read-only system panel.",
        "target_outcome": "The Hermes panel is visible, read-only, and free of open risk gates so it can safely feed Titan repair proposals.",
        "scope": [
            "Inspect the status panel output.",
            "Identify the missing readiness signal.",
            "Prepare a follow-up slice only if the panel itself needs maintenance.",
        ],
        "non_goals": [
            "Do not modify Hermes runtime or gateway behavior.",
            "Do not enable auto-execution or widen tool permissions.",
            "Do not send Telegram messages.",
        ],
        "verification_plan": [
            "Run the Hermes system status panel generator.",
            "Confirm the panel id and read-only fields remain stable.",
            "Re-check risk gates are closed.",
        ],
        "rollback_plan": [
            "Revert any candidate text patch that changes runtime semantics.",
            "Preserve the panel as a snapshot source, not an executor.",
        ],
        "stop_conditions": [
            "Stop if the repair would require runtime mutation or restart.",
            "Stop if the work would need private data or secrets.",
        ],
        "evidence_refs": [
            "scripts/hermes_system_status_panel.py",
            "outputs/reports/hermes-system-status-panel-v1.json",
        ],
    },
    "second_brain_obsidian": {
        "title": "Refresh the Second Brain / Obsidian read-only chain before drafting repairs",
        "proposal_mode": "approval_required",
        "priority": "high",
        "risk_level": "medium",
        "approval_gate": "Fresh Kurt approval after read-only status review",
        "problem_statement": "The Second Brain / Obsidian chain is not fully green, so repair proposals should wait until the read-only knowledge layer is healthy.",
        "target_outcome": "The retrieval layer is green, read-only, and safe to reference for Titan repair drafting.",
        "scope": [
            "Check the latest unified status panel.",
            "Identify the exact retrieval or archive gap.",
            "Keep all knowledge access read-only.",
        ],
        "non_goals": [
            "Do not write formal archives or mutate the vault.",
            "Do not ingest secrets, raw logs, or private Telegram content.",
            "Do not change Hermes runtime state.",
        ],
        "verification_plan": [
            "Re-read the unified Second Brain status panel.",
            "Confirm the read-only retrieval chain is green.",
            "Keep Ollama/embedding checks read-only.",
        ],
        "rollback_plan": [
            "Discard any candidate step that writes to the vault.",
            "Return to read-only status inspection if the chain is unclear.",
        ],
        "stop_conditions": [
            "Stop if a write to Obsidian would be required.",
            "Stop if the repair would need private data or secrets.",
        ],
        "evidence_refs": [
            "~/Projects/second-brain/evals/v1.7/unified-status-panel.json",
            "docs/ops/SECOND_BRAIN_READ_ONLY_SUPPORT_FOR_HERMES_V1.md",
        ],
    },
    "repair_permission": {
        "title": "Keep repair permissions closed until a higher slice is approved",
        "proposal_mode": "approval_required",
        "priority": "high",
        "risk_level": "high",
        "approval_gate": "Fresh Kurt approval and explicit scope",
        "problem_statement": "Repair permissions are open or ambiguous, so the system must remain in observe mode until a higher slice is explicitly authorized.",
        "target_outcome": "The repair lane stays closed by default, and any future repair slice is narrowly scoped, reviewed, and auditable.",
        "scope": [
            "Restate the current repair permission state.",
            "Keep auto-repair disabled.",
            "Document the next safe slice instead of executing it.",
        ],
        "non_goals": [
            "Do not create repair patches.",
            "Do not apply any repair automatically.",
            "Do not increase permissions without fresh approval.",
        ],
        "verification_plan": [
            "Confirm auto-repair remains disabled.",
            "Confirm L5 remains off.",
            "Confirm creates_repair_patches stays false.",
        ],
        "rollback_plan": [
            "Close the repair lane back to L0 observe mode.",
            "Keep the draft proposal as reference only.",
        ],
        "stop_conditions": [
            "Stop if any repair patch would be generated.",
            "Stop if the proposal would grant itself permission.",
        ],
        "evidence_refs": [
            ".harness/templates/titan-self-health-radar.json",
            "docs/examples/acp/titan-self-health-radar-v0-2-task-pack.json",
            "docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md",
        ],
    },
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def relpath(path: Path) -> str:
    if path.is_absolute() and path.is_relative_to(REPO_ROOT):
        return str(path.relative_to(REPO_ROOT))
    return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def radar_path_from_cli(raw: str | None) -> Path:
    if raw is None:
        return REPO_ROOT / RADAR_PATH
    path = Path(raw)
    return path if path.is_absolute() else REPO_ROOT / path


def blueprint_for_domain(domain: dict[str, Any], radar: dict[str, Any]) -> dict[str, Any]:
    domain_id = str(domain.get("id", "unknown"))
    defaults = DOMAIN_DEFAULTS.get(domain_id, {})
    color = str(domain.get("color", "unknown"))
    score = int(domain.get("score", 0) or 0)
    observations = domain.get("observations", []) if isinstance(domain.get("observations"), list) else []
    evidence_refs = domain.get("evidence_refs", []) if isinstance(domain.get("evidence_refs"), list) else []

    if color == "red":
        proposal_mode = "approval_required"
        priority = "high"
        risk_level = defaults.get("risk_level", "high")
    elif color == "yellow":
        proposal_mode = defaults.get("proposal_mode", "review_only")
        priority = defaults.get("priority", "medium")
        risk_level = defaults.get("risk_level", "low")
    else:
        proposal_mode = "review_only"
        priority = defaults.get("priority", "medium")
        risk_level = defaults.get("risk_level", "low")

    title = defaults.get("title", f"Draft repair proposal for {domain.get('label', domain_id)}")
    problem_statement = defaults.get(
        "problem_statement",
        f"Radar observation for {domain.get('label', domain_id)}: {', '.join(str(item) for item in observations) or 'no specific observation provided' }.",
    )
    target_outcome = defaults.get(
        "target_outcome",
        f"Restore {domain.get('label', domain_id)} to a stable green state without crossing any stop lines.",
    )

    return {
        "proposal_id": f"repair-{domain_id.replace('_', '-')}",
        "source_domain_id": domain_id,
        "source_domain_label": str(domain.get("label", domain_id)),
        "source_domain_color": color,
        "source_domain_score": score,
        "source_repair_level": str(domain.get("repair_level", "L0")),
        "proposal_state": "draft_requires_approval",
        "proposal_mode": proposal_mode,
        "priority": priority,
        "risk_level": risk_level,
        "requires_fresh_approval": True,
        "execution_allowed_now": False,
        "title": title,
        "problem_statement": problem_statement,
        "target_outcome": target_outcome,
        "scope": defaults.get("scope", ["Describe the smallest safe repair slice."]),
        "non_goals": defaults.get(
            "non_goals",
            ["Do not execute the repair in v0.3.", "Do not cross any stop lines."],
        ),
        "approval_requirement": {
            "fresh_kurt_approval_required": True,
            "approval_gate": defaults.get("approval_gate", "Fresh Kurt approval required"),
            "approval_scope": f"repo-local repair proposal for {domain.get('label', domain_id)}",
        },
        "verification_plan": defaults.get(
            "verification_plan",
            ["Run the smallest deterministic check.", "Capture evidence before any later execution slice."],
        ),
        "rollback_plan": defaults.get(
            "rollback_plan",
            ["Revert the candidate repair slice if approved work is rejected."],
        ),
        "stop_conditions": defaults.get(
            "stop_conditions",
            ["Stop if the repair would mutate runtime, secrets, or private data."],
        ),
        "evidence_refs": sorted({rel for rel in [*defaults.get("evidence_refs", []), *evidence_refs] if rel}),
        "source_observations": [str(item) for item in observations],
    }


def build_report(radar_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    radar: dict[str, Any] | None = None

    if not radar_path.is_file():
        errors.append(f"missing source radar: {relpath(radar_path)}")
    else:
        try:
            radar = load_json(radar_path)
        except Exception as exc:  # pragma: no cover - defensive guard for malformed source files
            errors.append(f"failed to parse source radar: {type(exc).__name__}: {exc}")

    if radar is None:
        radar = {
            "protocol_id": "titan-self-health-radar-v0.2",
            "generated_at": None,
            "status": "missing",
            "overall_color": "unknown",
            "overall_score": 0,
            "health_domains": [],
            "validation": {"errors": [], "warnings": []},
        }

    validation = radar.get("validation", {}) if isinstance(radar.get("validation"), dict) else {}
    radar_errors = validation.get("errors", []) if isinstance(validation.get("errors"), list) else []
    radar_warnings = validation.get("warnings", []) if isinstance(validation.get("warnings"), list) else []

    domains = radar.get("health_domains", []) if isinstance(radar.get("health_domains"), list) else []
    non_green_domains = [item for item in domains if isinstance(item, dict) and str(item.get("color", "unknown")) != "green"]
    proposals = [blueprint_for_domain(domain, radar) for domain in non_green_domains]

    if radar_warnings:
        warnings.extend(f"source radar warning: {item}" for item in radar_warnings)
    if radar_errors:
        errors.extend(f"source radar error: {item}" for item in radar_errors)

    overall_color = str(radar.get("overall_color", "unknown"))
    source_status = str(radar.get("status", "unknown"))
    source_ok = not errors and source_status != "blocked"
    status = "pass" if source_ok else "blocked"

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-repair-proposal-generator-v0.3",
        "generated_at": now_iso(),
        "status": status,
        "mode": "non_executing_draft",
        "source_radar": {
            "path": relpath(radar_path),
            "protocol_id": radar.get("protocol_id", "unknown"),
            "generated_at": radar.get("generated_at"),
            "status": source_status,
            "overall_color": overall_color,
            "overall_score": radar.get("overall_score", 0),
            "warning_count": len(radar_warnings),
            "error_count": len(radar_errors),
        },
        "source_health": {
            "overall_color": overall_color,
            "overall_score": radar.get("overall_score", 0),
            "domain_count": len(domains),
            "non_green_domain_count": len(non_green_domains),
            "warning_count": len(radar_warnings),
            "error_count": len(radar_errors),
        },
        "proposal_summary": {
            "proposal_count": len(proposals),
            "yellow_domain_count": sum(1 for item in non_green_domains if str(item.get("color", "unknown")) == "yellow"),
            "red_domain_count": sum(1 for item in non_green_domains if str(item.get("color", "unknown")) == "red"),
            "approval_required_count": len(proposals),
            "recommended_next_slice": "titan-sandbox-patch-lane-v0.4",
        },
        "repair_proposals": proposals,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
        "evidence_refs": [
            relpath(PROTOCOL_PATH),
            relpath(RADAR_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
            "scripts/titan_repair_proposal_generator.py",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_radar"]
    summary = report["proposal_summary"]
    lines = [
        "# 合体泰坦系统 Repair Proposal Generator v0.3",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source radar: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Proposal count: {summary['proposal_count']}",
        f"- Recommended next slice: {summary['recommended_next_slice']}",
        "",
        "## Proposals",
    ]
    if not report["repair_proposals"]:
        lines.append("- No non-green radar domains; no repair proposals generated.")
    for proposal in report["repair_proposals"]:
        lines.extend(
            [
                f"- **{proposal['source_domain_label']}** ({proposal['source_domain_color']}): {proposal['title']}",
                f"  - mode: {proposal['proposal_mode']}",
                f"  - approval: {proposal['approval_requirement']['approval_gate']}",
                f"  - scope: {'; '.join(proposal['scope'])}",
                f"  - non-goals: {'; '.join(proposal['non_goals'])}",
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
            "- This generator drafts repair proposals only. It does not create repair patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or approve itself.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any]) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_markdown(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Repair Proposal Generator v0.3")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--radar", help="Optional source radar JSON path.")
    args = parser.parse_args()

    radar_path = radar_path_from_cli(args.radar)
    report = build_report(radar_path)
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
                    "proposal_count": report["proposal_summary"]["proposal_count"],
                    "recommended_next_slice": report["proposal_summary"]["recommended_next_slice"],
                    "validation": report["validation"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
