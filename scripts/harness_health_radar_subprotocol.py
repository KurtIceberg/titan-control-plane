#!/usr/bin/env python3
"""Normalize Project Health Radar as a reusable Harness subprotocol."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RADAR_STATE_CANDIDATES = [
    Path("~/Projects/data-dashboard-runner/state/project-health.current.json"),
    Path("~/Projects/_整理归档/runners-2026-06-14/data-dashboard-runner/state/project-health.current.json"),
]
DEFAULT_RADAR_STATE = next(
    (candidate for candidate in DEFAULT_RADAR_STATE_CANDIDATES if candidate.exists()),
    DEFAULT_RADAR_STATE_CANDIDATES[0],
)

REQUIRED_PROJECTS = {
    "hermes_harnessization",
    "obsidian_archive",
    "base45",
    "data_dashboard",
    "tps_risk_framework",
}
EVIDENCE_LEVELS = ["verified", "partial", "claimed", "unverified", "blocked"]
FORBIDDEN_ACTIONS = [
    "telegram_send",
    "gateway_or_service_restart",
    "runtime_profile_config_mutation",
    "secret_log_session_memory_database_private_read",
    "backup_restore_or_cloud_sync",
    "production_mutation_or_self_healing",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def redact_path(value: str) -> str:
    home = str(Path.home())
    return value.replace(home, "~") if home in value else value


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def normalize_evidence(project: dict[str, Any]) -> dict[str, Any]:
    evidence = as_list(project.get("evidence"))
    available = 0
    redacted_paths: list[str] = []
    for item in evidence:
        if not isinstance(item, dict):
            continue
        if item.get("status") == "available":
            available += 1
        raw_path = item.get("path")
        if isinstance(raw_path, str):
            redacted_paths.append(redact_path(raw_path))
    progress = as_dict(project.get("progress"))
    basis = as_list(progress.get("basis"))
    return {
        "verification_status": progress.get("verification_status", "unverified"),
        "basis_count": len(basis),
        "evidence_count": len(evidence),
        "available_evidence_count": available,
        "sample_paths": redacted_paths[:3],
    }


def normalize_project(project: dict[str, Any]) -> dict[str, Any]:
    progress = as_dict(project.get("progress"))
    health = as_dict(project.get("health"))
    next_action = as_dict(project.get("next_action"))
    return {
        "id": project.get("id"),
        "name": project.get("name"),
        "priority": project.get("priority"),
        "owner": project.get("owner"),
        "status": project.get("status"),
        "progress_percent": progress.get("percent"),
        "confidence": progress.get("confidence"),
        "verification_status": progress.get("verification_status"),
        "blocked": bool(progress.get("blocked", False)),
        "health_color": health.get("color"),
        "health_score": health.get("score"),
        "evidence": normalize_evidence(project),
        "risk_count": len(project.get("risks", [])) if isinstance(project.get("risks"), list) else 0,
        "next_action": {
            "title": next_action.get("title"),
            "owner": next_action.get("owner"),
            "status": next_action.get("status"),
        },
        "updated_at": project.get("updated_at"),
    }


def score_rollup(projects: list[dict[str, Any]]) -> dict[str, Any]:
    colors: dict[str, int] = {"green": 0, "yellow": 0, "red": 0, "gray": 0, "unknown": 0}
    verification: dict[str, int] = {level: 0 for level in EVIDENCE_LEVELS}
    blocked: list[str] = []
    total_score = 0
    scored = 0
    for project in projects:
        color = project.get("health_color") if isinstance(project.get("health_color"), str) else "unknown"
        colors[color if color in colors else "unknown"] += 1
        level_value = project.get("verification_status")
        level = level_value if isinstance(level_value, str) else "unverified"
        if level not in verification:
            verification[level] = 0
        verification[level] += 1
        if project.get("blocked"):
            blocked.append(str(project.get("id")))
        score = project.get("health_score")
        if isinstance(score, int):
            total_score += score
            scored += 1
    average = round(total_score / scored, 2) if scored else None
    overall = "green" if not blocked and colors["red"] == 0 and colors["yellow"] <= 2 else "yellow"
    if colors["red"] or blocked:
        overall = "red"
    return {
        "project_count": len(projects),
        "average_health_score": average,
        "overall_color": overall,
        "health_color_counts": colors,
        "verification_counts": verification,
        "blocked_project_ids": blocked,
    }


def validate_state(state: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if state.get("dashboard", {}).get("id") != "project_health_radar":
        errors.append("dashboard.id must be project_health_radar")
    projects = state.get("projects")
    if not isinstance(projects, list):
        errors.append("projects must be a list")
        return errors, warnings
    ids = {project["id"] for project in projects if isinstance(project, dict) and isinstance(project.get("id"), str)}
    missing = sorted(REQUIRED_PROJECTS - ids)
    extra = sorted(ids - REQUIRED_PROJECTS)
    if missing:
        errors.append("missing required projects: " + ", ".join(missing))
    if extra:
        warnings.append("extra projects present: " + ", ".join(extra))
    for project in projects:
        if not isinstance(project, dict):
            errors.append("project item must be object")
            continue
        pid = project.get("id", "<missing>")
        progress = as_dict(project.get("progress"))
        percent = progress.get("percent")
        verification = progress.get("verification_status")
        if not isinstance(percent, int) or not 0 <= percent <= 100:
            errors.append(f"{pid}: progress.percent must be integer 0..100")
        if percent and percent > 55 and verification in {"claimed", "unverified"}:
            errors.append(f"{pid}: progress above 55 requires partial or verified evidence")
        evidence = project.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{pid}: evidence must be non-empty list")
    return errors, warnings


def build_protocol(state_path: Path, generated_at: str | None = None) -> dict[str, Any]:
    state = load_json(state_path)
    errors, warnings = validate_state(state)
    raw_projects = [project for project in state.get("projects", []) if isinstance(project, dict)]
    normalized_projects = [normalize_project(project) for project in raw_projects]
    return {
        "schema_version": 1,
        "protocol_id": "harness-health-radar-subprotocol-v0.1",
        "generated_at": generated_at or utc_now(),
        "status": "pass" if not errors else "failed",
        "complete": not errors,
        "source_project": {
            "name": "数据看板 / Project Health Radar",
            "state_path": redact_path(str(state_path)),
            "dashboard_id": state.get("dashboard", {}).get("id"),
            "dashboard_version": state.get("dashboard", {}).get("version"),
            "generated_at": state.get("generated_at"),
        },
        "subprotocol_contract": {
            "role": "Harness health radar readout layer",
            "reuse_mode": "imported_protocol_not_active_legacy_generator",
            "canonical_inputs": [
                "state/project-health.current.json",
                "snapshots/project-health-latest.md",
                "snapshots/project-health-dashboard.html",
                "state/project-health.history.jsonl",
                "artifacts/validation-report.md",
            ],
            "canonical_outputs": [
                "normalized_project_rollup_json",
                "health_color_counts",
                "verification_counts",
                "blocked_project_ids",
                "next_action_index",
            ],
            "evidence_levels": EVIDENCE_LEVELS,
        },
        "project_rollup": score_rollup(normalized_projects),
        "projects": normalized_projects,
        "next_action_index": [
            {
                "project_id": project.get("id"),
                "title": project.get("next_action", {}).get("title"),
                "owner": project.get("next_action", {}).get("owner"),
                "status": project.get("next_action", {}).get("status"),
            }
            for project in normalized_projects
        ],
        "harness_alignment": {
            "placement": "Reusable Harness Base System subprotocol for health/readiness radar.",
            "project_health_radar_generator_status": "legacy active generator remains retired from Harness active surface",
            "compatible_with": [
                "Harness Control Tower",
                "Harness Task Router",
                "Hermes Maintenance Drill",
                "Hermes Maintenance Review Packet",
            ],
            "archive_permission_granted": False,
        },
        "boundaries": {
            "read_only": True,
            "repo_local_output_only": True,
            "forbidden_actions": FORBIDDEN_ACTIONS,
            "stores_credentials": False,
            "stores_private_telegram_content": False,
            "reads_runtime_private_data": False,
            "modifies_source_projects": False,
        },
        "validation": {
            "errors": errors,
            "warnings": warnings,
        },
    }


def default_radar_state() -> Path:
    return DEFAULT_RADAR_STATE


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-path", type=Path, default=default_radar_state())
    parser.add_argument("--generated-at")
    parser.add_argument("--output", type=Path, help="Optional repo-local JSON output path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_protocol(args.state_path, args.generated_at)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = args.output
        if not output.is_absolute():
            output = REPO_ROOT / output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
