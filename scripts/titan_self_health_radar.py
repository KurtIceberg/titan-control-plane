#!/usr/bin/env python3
"""Generate the 合体泰坦系统 Self-Health Radar v0.2 report.

This is a repo-local read-only status generator. It writes only generated report
artifacts under outputs/reports and does not repair, restart, send messages,
read secrets/private data, or mutate Hermes runtime/profile state.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness_control_tower import build_snapshot

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = Path("docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md")
RADAR_DOC_PATH = Path("docs/ops/TITAN_SELF_HEALTH_RADAR_V0_2.md")
TEMPLATE_PATH = Path(".harness/templates/titan-self-health-radar.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-self-health-radar-v0-2-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-self-health-radar-v0.2.json")
OUT_MD = Path("outputs/reports/titan-self-health-radar-v0.2.md")

DOMAIN_IDS = [
    "self_evolution_protocol",
    "harness_control_tower",
    "hermes_system_panel",
    "second_brain_obsidian",
    "runtime_boundaries",
    "worktree_hygiene",
    "repair_permission",
]

BOUNDARIES = {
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
}

SELF_EVOLUTION_PERMISSIONS = {
    "current_level": "L0_observe",
    "max_allowed_without_fresh_approval": "L3_verified_candidate",
    "l4_requires_kurt_approval": True,
    "l5_enabled": False,
    "auto_repair_enabled": False,
    "creates_repair_patches": False,
    "can_generate_repair_proposals": True,
    "can_apply_repairs": False,
}

SCORE_BY_COLOR = {"green": 100, "yellow": 60, "red": 0, "unknown": 0}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def repo_text(path: Path) -> str:
    return (REPO_ROOT / path).read_text(encoding="utf-8", errors="replace")


def domain(
    domain_id: str,
    label: str,
    color: str,
    observations: list[str],
    evidence_refs: list[str],
    recommended_action: str,
    repair_level: str = "L0",
) -> dict[str, Any]:
    return {
        "id": domain_id,
        "label": label,
        "color": color,
        "score": SCORE_BY_COLOR.get(color, 0),
        "repair_level": repair_level,
        "observations": observations,
        "evidence_refs": evidence_refs,
        "recommended_action": recommended_action,
    }


def protocol_domain(errors: list[str], warnings: list[str]) -> dict[str, Any]:
    path = REPO_ROOT / PROTOCOL_PATH
    if not path.is_file():
        errors.append(f"missing {PROTOCOL_PATH}")
        return domain(
            "self_evolution_protocol",
            "Self-evolution protocol",
            "red",
            ["v0.1 protocol is missing"],
            [str(PROTOCOL_PATH)],
            "stop and restore protocol baseline",
        )
    text = repo_text(PROTOCOL_PATH)
    required_terms = ["L0", "L5", "stop line", "可审计", "可回滚", "可验证"]
    missing = [term for term in required_terms if term not in text]
    if missing:
        warnings.append(f"protocol missing terms: {missing}")
        return domain(
            "self_evolution_protocol",
            "Self-evolution protocol",
            "yellow",
            [f"protocol exists but is missing expected terms: {', '.join(missing)}"],
            [str(PROTOCOL_PATH)],
            "patch protocol wording before expanding self-evolution",
        )
    return domain(
        "self_evolution_protocol",
        "Self-evolution protocol",
        "green",
        ["v0.1 protocol exists with L0-L5 levels, stop lines, audit/rollback/verification language"],
        [str(PROTOCOL_PATH)],
        "continue to v0.3 repair proposal generator when other domains are healthy",
    )


def build_payload() -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    health_domains: list[dict[str, Any]] = [protocol_domain(errors, warnings)]

    try:
        snapshot = build_snapshot()
    except Exception as exc:
        errors.append(f"harness_control_tower snapshot failed: {type(exc).__name__}: {exc}")
        snapshot = {}

    control = snapshot.get("control_tower", {}) if isinstance(snapshot.get("control_tower"), dict) else {}
    health_domains.append(
        domain(
            "harness_control_tower",
            "Harness Control Tower",
            "green" if control.get("status") == "ready" else "red",
            [f"control_tower.status={control.get('status', 'unknown')}", f"mode={control.get('mode', 'unknown')}"],
            ["scripts/harness_control_tower.py", "docs/ops/HARNESS_CONTROL_TOWER_V0_1.md"],
            "restore Control Tower readiness before repair proposals" if control.get("status") != "ready" else "use Control Tower as source summary",
        )
    )

    hermes_panel = snapshot.get("hermes_system_panel", {}) if isinstance(snapshot.get("hermes_system_panel"), dict) else {}
    hermes_green = (
        hermes_panel.get("available") is True
        and hermes_panel.get("read_only") is True
        and hermes_panel.get("risk_gates_open", []) == []
        and hermes_panel.get("auto_execute_allowed", 1) == 0
    )
    health_domains.append(
        domain(
            "hermes_system_panel",
            "Hermes System Panel",
            "green" if hermes_green else "yellow",
            [
                f"available={hermes_panel.get('available')}",
                f"panel={hermes_panel.get('panel_id', 'unknown')}",
                f"risk_gates_open={hermes_panel.get('risk_gates_open', [])}",
                f"auto_execute_allowed={hermes_panel.get('auto_execute_allowed', 'unknown')}",
            ],
            ["scripts/hermes_system_status_panel.py", "outputs/reports/hermes-system-status-panel-v1.json"],
            "keep observing; do not auto-execute approvals" if hermes_green else "inspect Hermes status panel warning before repair work",
        )
    )
    if not hermes_green:
        warnings.append("Hermes system panel is not fully green/read-only/closed-gate")

    second = snapshot.get("second_brain_obsidian", {}) if isinstance(snapshot.get("second_brain_obsidian"), dict) else {}
    second_green = (
        second.get("available") is True
        and second.get("status") == "green"
        and second.get("read_only") is True
        and second.get("writes_notes") is False
        and second.get("mutates_hermes_runtime") is False
    )
    health_domains.append(
        domain(
            "second_brain_obsidian",
            "Second Brain / Obsidian",
            "green" if second_green else "yellow",
            [
                f"status={second.get('status', 'unknown')}",
                f"evidence_id={second.get('evidence_id', 'unknown')}",
                f"runtime_tool={second.get('hermes_runtime_tool', 'unknown')}",
                f"ollama_embedding={second.get('ollama_embedding', 'unknown')}",
            ],
            [str(second.get("source", "~/Projects/second-brain/evals/v1.7/unified-status-panel.json"))],
            "use 第二大脑 as read-only knowledge layer" if second_green else "refresh/query Second Brain status before repair proposals",
        )
    )
    if not second_green:
        warnings.append("Second Brain / Obsidian chain is not fully green")

    risk_flags = snapshot.get("risk_flags", {}) if isinstance(snapshot.get("risk_flags"), dict) else {}
    open_flags = sorted([key for key, value in risk_flags.items() if value is True])
    runtime_green = not open_flags
    health_domains.append(
        domain(
            "runtime_boundaries",
            "Runtime and private-data boundaries",
            "green" if runtime_green else "red",
            [f"open_risk_flags={open_flags or []}"],
            ["scripts/harness_control_tower.py", str(PROTOCOL_PATH)],
            "keep all risky gates closed" if runtime_green else "stop and require fresh Kurt approval",
        )
    )
    if open_flags:
        errors.append(f"risk flags unexpectedly open: {open_flags}")

    dirty_entries = snapshot.get("dirty_entries", []) if isinstance(snapshot.get("dirty_entries"), list) else []
    worktree_clean = snapshot.get("worktree_clean") is True
    worktree_color = "green" if worktree_clean else "yellow"
    if dirty_entries:
        warnings.append(f"worktree has {len(dirty_entries)} dirty entries; treat as bounded in-progress slice")
    health_domains.append(
        domain(
            "worktree_hygiene",
            "Worktree hygiene",
            worktree_color,
            ["worktree clean" if worktree_clean else f"dirty_entries={dirty_entries[:8]}"],
            ["git status --short", ".harness/progress.md"],
            "archive only after Kurt says 归档" if not worktree_clean else "no cleanup needed",
            repair_level="L1",
        )
    )

    repair_green = (
        SELF_EVOLUTION_PERMISSIONS["auto_repair_enabled"] is False
        and SELF_EVOLUTION_PERMISSIONS["l5_enabled"] is False
        and BOUNDARIES["creates_repair_patches"] is False
        and BOUNDARIES["mutates_hermes_runtime"] is False
    )
    health_domains.append(
        domain(
            "repair_permission",
            "Repair permission state",
            "green" if repair_green else "red",
            [
                f"auto_repair_enabled={SELF_EVOLUTION_PERMISSIONS['auto_repair_enabled']}",
                f"l5_enabled={SELF_EVOLUTION_PERMISSIONS['l5_enabled']}",
                f"creates_repair_patches={BOUNDARIES['creates_repair_patches']}",
            ],
            [str(TEMPLATE_PATH), str(TASK_PACK_PATH)],
            "next slice may generate proposals, not apply repairs" if repair_green else "stop and close repair permissions",
        )
    )
    if not repair_green:
        errors.append("repair permissions are unexpectedly open")

    colors = [item["color"] for item in health_domains]
    overall_color = "red" if "red" in colors else "yellow" if "yellow" in colors else "green"
    overall_score = round(sum(item["score"] for item in health_domains) / len(health_domains), 2)
    status = "blocked" if overall_color == "red" else "pass"

    payload = {
        "schema_version": 1,
        "protocol_id": "titan-self-health-radar-v0.2",
        "generated_at": now_iso(),
        "status": status,
        "overall_color": overall_color,
        "overall_score": overall_score,
        "health_domains": health_domains,
        "self_evolution_permissions": SELF_EVOLUTION_PERMISSIONS,
        "boundaries": BOUNDARIES,
        "recommended_next_slice": "titan-repair-proposal-generator-v0.3" if overall_color != "red" else "titan-stop-and-diagnose",
        "source_snapshot": {
            "harness_control_tower_generated_at": snapshot.get("generated_at"),
            "worktree_clean": snapshot.get("worktree_clean"),
            "branch": snapshot.get("branch"),
            "second_brain_evidence_id": second.get("evidence_id"),
            "hermes_panel_id": hermes_panel.get("panel_id"),
        },
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
        "evidence_refs": [
            str(PROTOCOL_PATH),
            str(RADAR_DOC_PATH),
            str(TEMPLATE_PATH),
            str(TASK_PACK_PATH),
            "scripts/harness_control_tower.py",
            "scripts/hermes_system_status_panel.py",
            "outputs/reports/hermes-system-status-panel-v1.json",
            str(OUT_JSON),
            str(OUT_MD),
        ],
    }
    return payload


def render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# 合体泰坦系统 Self-Health Radar v0.2",
        "",
        f"- Generated: {payload['generated_at']}",
        f"- Status: {payload['status']}",
        f"- Overall: {payload['overall_color']} / score {payload['overall_score']}",
        f"- Recommended next slice: {payload['recommended_next_slice']}",
        "",
        "## Health Domains",
    ]
    for item in payload["health_domains"]:
        obs = "; ".join(item.get("observations", []))
        lines.append(f"- {item['id']}: {item['color']} / {item['score']} — {obs}")
    lines.extend(
        [
            "",
            "## Self-Evolution Permissions",
            f"- current_level: {payload['self_evolution_permissions']['current_level']}",
            f"- max_allowed_without_fresh_approval: {payload['self_evolution_permissions']['max_allowed_without_fresh_approval']}",
            f"- auto_repair_enabled: {payload['self_evolution_permissions']['auto_repair_enabled']}",
            f"- l5_enabled: {payload['self_evolution_permissions']['l5_enabled']}",
            "",
            "## Boundaries",
        ]
    )
    for key, value in payload["boundaries"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## Validation",
            f"- errors: {payload['validation']['errors']}",
            f"- warnings: {payload['validation']['warnings']}",
            "",
            "## Stop Line",
            "- This radar observes only. It does not create repair patches, restart services, send Telegram messages, read secrets/private data, commit changes, or approve its own recommendations.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(payload: dict[str, Any]) -> None:
    (REPO_ROOT / OUT_JSON).parent.mkdir(parents=True, exist_ok=True)
    (REPO_ROOT / OUT_JSON).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPO_ROOT / OUT_MD).write_text(render_markdown(payload), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Self-Health Radar v0.2")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    args = parser.parse_args()

    payload = build_payload()
    write_reports(payload)
    if args.format == "markdown":
        print(render_markdown(payload), end="")
    else:
        print(json.dumps({
            "ok": payload["status"] == "pass",
            "protocol_id": payload["protocol_id"],
            "status": payload["status"],
            "overall_color": payload["overall_color"],
            "overall_score": payload["overall_score"],
            "json": str(OUT_JSON),
            "markdown": str(OUT_MD),
            "recommended_next_slice": payload["recommended_next_slice"],
            "validation": payload["validation"],
        }, ensure_ascii=False, indent=2))
    return 0 if payload["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
