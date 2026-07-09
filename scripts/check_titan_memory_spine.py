#!/usr/bin/env python3
"""Validate the Titan Memory Spine v0.1 design contract.

This checker is read-only: it parses repo-local docs/schema/example files and
verifies boundary flags. It does not write reports, start services, read
private Hermes data, send Telegram, restart, commit, or grant approval.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DOC_PATH = REPO_ROOT / "docs/ops/TITAN_MEMORY_SPINE_V0_1.md"
SCHEMA_PATH = REPO_ROOT / ".harness/templates/titan-memory-spine-event.schema.json"
DEFAULT_EXAMPLE_PATH = REPO_ROOT / "docs/examples/acp/titan-memory-spine-event.example.json"
PROTOCOL_ID = "titan-memory-spine-v0.1"

FALSE_PRIVACY_FLAGS = [
    "contains_private_data",
    "reads_sessions",
    "reads_logs",
    "reads_memory_db",
    "stores_credentials",
    "stores_private_telegram_content",
]
FALSE_EXECUTION_FLAGS = [
    "runtime_mutation",
    "writes_notes",
    "sends_telegram",
    "restarts_services",
    "backup_or_restore",
    "cloud_or_offsite_sync",
    "commits_changes",
    "creates_candidate_patches",
    "applies_repairs",
    "grants_approval",
]
REQUIRED_DOC_ANCHORS = [
    "Markdown is the human-readable truth",
    "SQLite is the queue/audit state",
    "every search index is rebuildable",
    "No replacement of Hermes hot memory or TencentDB memory",
    "No reading raw Hermes sessions, logs, memory DBs",
    "Checker",
    "Boundary",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.is_file():
        errors.append(f"missing file: {path.relative_to(REPO_ROOT)}")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"invalid JSON in {path.relative_to(REPO_ROOT)}: {exc}")
        return {}
    if not isinstance(data, dict):
        errors.append(f"JSON root must be object: {path.relative_to(REPO_ROOT)}")
        return {}
    return data


def rel(path: Path) -> str:
    return str(path.relative_to(REPO_ROOT))


def validate_doc(errors: list[str], warnings: list[str]) -> None:
    if not DOC_PATH.is_file():
        errors.append(f"missing file: {rel(DOC_PATH)}")
        return
    text = DOC_PATH.read_text(encoding="utf-8")
    for anchor in REQUIRED_DOC_ANCHORS:
        if anchor not in text:
            errors.append(f"missing doc anchor: {anchor}")
    if "EverOS service import" not in text:
        warnings.append("doc should explicitly say EverOS runtime is not imported")


def schema_required_keys(schema: dict[str, Any]) -> set[str]:
    required = schema.get("required", [])
    if not isinstance(required, list):
        return set()
    return {str(item) for item in required}


def validate_event_shape(event: dict[str, Any], schema: dict[str, Any], errors: list[str]) -> None:
    required = schema_required_keys(schema)
    missing = sorted(required - set(event))
    if missing:
        errors.append(f"example missing required keys: {missing}")

    if event.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if event.get("spine_protocol_id") != PROTOCOL_ID:
        errors.append(f"spine_protocol_id must be {PROTOCOL_ID}")
    if not str(event.get("event_id", "")).startswith("tms_"):
        errors.append("event_id must start with tms_")

    source = event.get("source", {})
    if not isinstance(source, dict):
        errors.append("source must be object")
    elif source.get("content_included") is not False:
        errors.append("source.content_included must be false")

    truth = event.get("truth", {})
    if not isinstance(truth, dict):
        errors.append("truth must be object")
    else:
        if truth.get("source_of_truth") is not True:
            errors.append("truth.source_of_truth must be true")
        if truth.get("git_versionable") is not True:
            errors.append("truth.git_versionable must be true")

    state = event.get("state", {})
    if not isinstance(state, dict) or state.get("sqlite_table") != "spine_events":
        errors.append("state.sqlite_table must be spine_events")

    index = event.get("index", {})
    if not isinstance(index, dict):
        errors.append("index must be object")
    else:
        if index.get("rebuildable") is not True:
            errors.append("index.rebuildable must be true")
        if index.get("semantic_index_enabled") is not False:
            errors.append("index.semantic_index_enabled must be false in v0.1")

    evidence_chain = event.get("evidence_chain", {})
    if not isinstance(evidence_chain, dict):
        errors.append("evidence_chain must be object")
    else:
        if evidence_chain.get("summaries_only") is not True:
            errors.append("evidence_chain.summaries_only must be true")
        if evidence_chain.get("source_content_copied") is not False:
            errors.append("evidence_chain.source_content_copied must be false")

    privacy = event.get("privacy", {})
    if not isinstance(privacy, dict):
        errors.append("privacy must be object")
    else:
        for flag in FALSE_PRIVACY_FLAGS:
            if privacy.get(flag) is not False:
                errors.append(f"privacy.{flag} must be false")

    boundary = event.get("execution_boundary", {})
    if not isinstance(boundary, dict):
        errors.append("execution_boundary must be object")
    else:
        if boundary.get("repo_local_only") is not True:
            errors.append("execution_boundary.repo_local_only must be true")
        for flag in FALSE_EXECUTION_FLAGS:
            if boundary.get(flag) is not False:
                errors.append(f"execution_boundary.{flag} must be false")

    approval = event.get("approval", {})
    if not isinstance(approval, dict) or approval.get("archive_permission_granted") is not False:
        errors.append("approval.archive_permission_granted must be false")


def build_report(example_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    validate_doc(errors, warnings)
    schema = load_json(SCHEMA_PATH, errors)
    event = load_json(example_path, errors)
    if schema:
        if schema.get("title") != "Titan Memory Spine Event v0.1":
            errors.append("schema title mismatch")
        if schema.get("properties", {}).get("spine_protocol_id", {}).get("const") != PROTOCOL_ID:
            errors.append("schema protocol const mismatch")
    if schema and event:
        validate_event_shape(event, schema, errors)
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "pass" if not errors else "fail",
        "ok": not errors,
        "checked_paths": {
            "doc": rel(DOC_PATH),
            "schema": rel(SCHEMA_PATH),
            "example": rel(example_path),
        },
        "summary": {
            "markdown_truth_layer": True,
            "sqlite_state_layer": True,
            "rebuildable_index_layer": True,
            "runtime_integration_enabled": False,
            "everos_runtime_imported": False,
            "private_data_allowed": False,
            "archive_permission_granted": False,
        },
        "execution_boundary": {
            "read_only_checker": True,
            "writes_reports": False,
            "runtime_mutation": False,
            "writes_notes": False,
            "sends_telegram": False,
            "restarts_services": False,
            "reads_private_data": False,
            "backup_or_restore": False,
            "cloud_or_offsite_sync": False,
            "commits_changes": False,
            "creates_candidate_patches": False,
            "applies_repairs": False,
            "grants_approval": False,
        },
        "validation": {"errors": errors, "warnings": warnings},
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Titan Memory Spine v0.1 Check",
        "",
        f"- Protocol: `{report['protocol_id']}`",
        f"- Status: `{report['status']}`",
        f"- OK: `{str(report['ok']).lower()}`",
        "",
        "## Checked Paths",
        "",
    ]
    for key, value in report["checked_paths"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Boundary", ""])
    for key, value in report["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    if report["validation"]["errors"]:
        lines.extend(["", "## Errors", ""])
        for item in report["validation"]["errors"]:
            lines.append(f"- {item}")
    if report["validation"]["warnings"]:
        lines.extend(["", "## Warnings", ""])
        for item in report["validation"]["warnings"]:
            lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate Titan Memory Spine v0.1 repo-local design artifacts.")
    parser.add_argument("--example", default=str(DEFAULT_EXAMPLE_PATH), help="Event example JSON path to validate.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    example_path = Path(args.example)
    if not example_path.is_absolute():
        example_path = REPO_ROOT / example_path
    report = build_report(example_path)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
