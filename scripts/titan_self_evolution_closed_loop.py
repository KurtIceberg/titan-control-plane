#!/usr/bin/env python3
"""Generate the Titan Self-Evolution Closed Loop v1.0 report.

This is a repo-local, non-executing closed-loop verifier. It reads the archived
Titan v0.1-v0.8 chain, summarizes whether the finite self-evolution loop is
complete, and writes read-only JSON/Markdown evidence without mutating runtime
state, sending messages, or reading secrets/private data.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = Path("docs/ops/TITAN_SELF_EVOLUTION_CLOSED_LOOP_V1_0.md")
TEMPLATE_PATH = Path(".harness/templates/titan-self-evolution-closed-loop.json")
TASK_PACK_PATH = Path("docs/examples/acp/titan-self-evolution-closed-loop-v1-0-task-pack.json")
OUT_JSON = Path("outputs/reports/titan-self-evolution-closed-loop-v1.0.json")
OUT_MD = Path("outputs/reports/titan-self-evolution-closed-loop-v1.0.md")

STAGES: list[dict[str, Any]] = [
    {
        "stage_id": "titan-v0.1",
        "protocol_id": "titan-self-evolution-protocol-v0.1",
        "kind": "doc",
        "path": Path("docs/ops/TITAN_SELF_EVOLUTION_PROTOCOL_V0_1.md"),
        "expected_marker": "自我进化协议",
        "note": "Protocol baseline",
    },
    {
        "stage_id": "titan-v0.2",
        "protocol_id": "titan-self-health-radar-v0.2",
        "kind": "report",
        "path": Path("outputs/reports/titan-self-health-radar-v0.2.json"),
        "note": "Read-only health radar",
    },
    {
        "stage_id": "titan-v0.3",
        "protocol_id": "titan-repair-proposal-generator-v0.3",
        "kind": "report",
        "path": Path("outputs/reports/titan-repair-proposal-generator-v0.3.json"),
        "note": "Repair proposal generator",
    },
    {
        "stage_id": "titan-v0.4",
        "protocol_id": "titan-sandbox-patch-lane-v0.4",
        "kind": "report",
        "path": Path("outputs/reports/titan-sandbox-patch-lane-v0.4.json"),
        "note": "Sandbox patch lane",
    },
    {
        "stage_id": "titan-v0.5",
        "protocol_id": "titan-verified-candidate-review-v0.5",
        "kind": "report",
        "path": Path("outputs/reports/titan-verified-candidate-review-v0.5.json"),
        "note": "Verified-candidate review",
    },
    {
        "stage_id": "titan-v0.6",
        "protocol_id": "titan-human-gated-apply-v0.6",
        "kind": "report",
        "path": Path("outputs/reports/titan-human-gated-apply-v0.6.json"),
        "note": "Human-gated apply draft",
    },
    {
        "stage_id": "titan-v0.7",
        "protocol_id": "titan-apply-execution-v0.7",
        "kind": "report",
        "path": Path("outputs/reports/titan-apply-execution-v0.7.json"),
        "note": "Apply execution receipt",
    },
    {
        "stage_id": "titan-v0.8",
        "protocol_id": "titan-review-packet-v0.8",
        "kind": "report",
        "path": Path("outputs/reports/titan-review-packet-v0.8.json"),
        "note": "Review packet and archive readiness",
    },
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
    "creates_candidate_patches": False,
    "creates_review_packets": False,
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


def first_str(value: Any, keys: list[str]) -> str:
    if not isinstance(value, dict):
        return "unknown"
    for key in keys:
        item = value.get(key)
        if isinstance(item, str) and item:
            return item
    return "unknown"


def first_num(value: Any, keys: list[str]) -> float:
    if not isinstance(value, dict):
        return 0.0
    for key in keys:
        item = value.get(key)
        if isinstance(item, (int, float)):
            return float(item)
    return 0.0


def report_color(report: dict[str, Any]) -> str:
    for key in ("overall_color", "review_color", "apply_color", "proposal_color", "candidate_color", "closed_loop_color"):
        value = report.get(key)
        if isinstance(value, str) and value:
            return value
    for nested_key in (
        "source_health",
        "source_repair_summary",
        "source_sandbox_summary",
        "source_verified_review",
        "source_verified_review_summary",
        "source_approval_summary",
        "source_apply_execution_summary",
        "review_summary",
        "apply_summary",
        "proposal_summary",
        "candidate_summary",
        "source_chain_summary",
        "loop_summary",
    ):
        nested = report.get(nested_key)
        if isinstance(nested, dict):
            for key in ("overall_color", "review_color", "apply_color", "proposal_color", "candidate_color", "closed_loop_color"):
                value = nested.get(key)
                if isinstance(value, str) and value:
                    return value
    return "unknown"


def report_score(report: dict[str, Any]) -> float:
    for key in ("overall_score", "review_score", "apply_score", "proposal_score", "candidate_score", "closed_loop_score"):
        value = report.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    for nested_key in (
        "source_health",
        "source_repair_summary",
        "source_sandbox_summary",
        "source_verified_review",
        "source_verified_review_summary",
        "source_approval_summary",
        "source_apply_execution_summary",
        "review_summary",
        "apply_summary",
        "proposal_summary",
        "candidate_summary",
        "source_chain_summary",
        "loop_summary",
    ):
        nested = report.get(nested_key)
        if isinstance(nested, dict):
            for key in ("overall_score", "review_score", "apply_score", "proposal_score", "candidate_score", "closed_loop_score"):
                value = nested.get(key)
                if isinstance(value, (int, float)):
                    return float(value)
    return 0.0


def load_stage(stage: dict[str, Any]) -> dict[str, Any]:
    path = REPO_ROOT / stage["path"]
    result: dict[str, Any] = {
        "stage_id": stage["stage_id"],
        "protocol_id": stage["protocol_id"],
        "kind": stage["kind"],
        "path": relpath(path),
        "exists": path.exists(),
        "status": "missing",
        "color": "red",
        "score": 0.0,
        "warning_count": 0,
        "error_count": 0,
        "note": stage.get("note", ""),
        "notes": [stage.get("note", "")],
        "evidence_refs": [relpath(path)],
    }

    if not path.exists():
        result["notes"] = [f"missing required path: {relpath(path)}"]
        return result

    if stage["kind"] == "doc":
        text = path.read_text(encoding="utf-8")
        marker = stage.get("expected_marker", "")
        ok = bool(marker and marker in text)
        result["status"] = "pass" if ok else "fail"
        result["color"] = "green" if ok else "red"
        result["score"] = 100.0 if ok else 0.0
        if ok:
            result["notes"] = ["protocol baseline present"]
        else:
            result["notes"] = [f"missing marker: {marker}"]
        return result

    report = load_json(path)
    warnings = report.get("validation", {}).get("warnings", []) if isinstance(report.get("validation"), dict) else []
    errors = report.get("validation", {}).get("errors", []) if isinstance(report.get("validation"), dict) else []
    summary_source = report.get("source_chain_summary")
    if not isinstance(summary_source, dict):
        summary_source = report.get("source_apply_execution_summary") if isinstance(report.get("source_apply_execution_summary"), dict) else {}
    next_step = first_str(report, [
        "recommended_next_step",
        "recommended_next_slice",
        "next_step",
    ])
    if not next_step and isinstance(report.get("loop_summary"), dict):
        next_step = first_str(report["loop_summary"], ["recommended_next_step", "next_step"])

    result.update({
        "status": report.get("status", "unknown"),
        "color": report_color(report),
        "score": report_score(report),
        "warning_count": len(warnings) if isinstance(warnings, list) else 0,
        "error_count": len(errors) if isinstance(errors, list) else 0,
        "notes": [n for n in [next_step, f"warnings={len(warnings) if isinstance(warnings, list) else 0}"] if n],
        "evidence_refs": sorted({
            relpath(path),
            relpath(PROTOCOL_PATH),
        }),
    })
    return result


def build_report() -> dict[str, Any]:
    stages = [load_stage(stage) for stage in STAGES]
    stage_count = len(stages)
    verified_stage_count = sum(1 for stage in stages if stage["status"] == "pass")
    warning_count = sum(stage.get("warning_count", 0) for stage in stages)
    error_count = sum(stage.get("error_count", 0) for stage in stages)
    scores = [stage.get("score", 0.0) for stage in stages if isinstance(stage.get("score", 0.0), (int, float))]
    overall_score = round(sum(scores) / len(scores), 2) if scores else 0.0
    chain_complete = verified_stage_count == stage_count and error_count == 0
    overall_color = "red" if error_count else ("yellow" if warning_count else "green")

    source_titan_chain_path = REPO_ROOT / "outputs/reports/titan-review-packet-v0.8.json"
    source_titan_chain = load_json(source_titan_chain_path)
    source_titan_validation = source_titan_chain.get("validation", {}) if isinstance(source_titan_chain.get("validation"), dict) else {}
    source_titan_warnings = source_titan_validation.get("warnings", []) if isinstance(source_titan_validation.get("warnings"), list) else []
    source_titan_errors = source_titan_validation.get("errors", []) if isinstance(source_titan_validation.get("errors"), list) else []

    loop_complete = chain_complete
    repo_status_short = git_line(["git", "status", "--short"])
    latest_commit = git_line(["git", "rev-parse", "--short", "HEAD"])
    git_dirty = bool(repo_status_short)
    git_metadata = {
        "latest_commit": latest_commit,
        "status_short": repo_status_short,
        "dirty": git_dirty,
    }
    loop_summary = {
        "self_evolution_loop_complete": loop_complete,
        "human_gate_required": True,
        "archive_permission_granted": False,
        "stop_after_first_successful_loop": True,
        "recommended_next_step": "Manual review of the archived Titan closed loop",
        "closed_loop_color": overall_color,
        "current_repo_clean": not git_dirty,
    }

    source_chain_summary = {
        "overall_color": overall_color,
        "overall_score": overall_score,
        "stage_count": stage_count,
        "verified_stage_count": verified_stage_count,
        "historical_warning_count": warning_count,
        "error_count": error_count,
        "chain_complete": chain_complete,
        "current_repo_clean": not git_dirty,
    }
    source_titan_color = first_str(source_titan_chain, ["overall_color"])
    if source_titan_color == "unknown":
        source_titan_color = first_str(source_titan_chain.get("review_summary"), ["review_color"])
    if source_titan_color == "unknown":
        source_titan_color = first_str(source_titan_chain.get("source_apply_execution_summary"), ["overall_color"])
    source_titan_score = first_num(source_titan_chain, ["overall_score"])
    if source_titan_score == 0.0:
        source_titan_score = first_num(source_titan_chain.get("source_apply_execution_summary"), ["overall_score"])
    if source_titan_score == 0.0:
        source_titan_score = first_num(source_titan_chain.get("review_summary"), ["overall_score"])

    source_titan_chain_summary = {
        "path": relpath(source_titan_chain_path),
        "protocol_id": source_titan_chain.get("protocol_id", "unknown"),
        "status": source_titan_chain.get("status", "unknown"),
        "overall_color": source_titan_color,
        "overall_score": source_titan_score,
        "warning_count": len(source_titan_warnings),
        "error_count": len(source_titan_errors),
        "source_chain_stage_count": stage_count,
        "source_chain_complete": chain_complete,
    }

    validation_errors: list[str] = []
    validation_warnings: list[str] = []
    for stage in stages:
        if stage["status"] != "pass":
            validation_errors.append(f"stage not pass: {stage['stage_id']} ({stage['path']})")
    if source_titan_chain.get("status") != "pass":
        validation_errors.append("source Titan review packet report is not pass")
    if git_dirty:
        validation_warnings.append(f"worktree dirty: {repo_status_short}")
    if source_titan_warnings:
        validation_warnings.append(f"source Titan warnings: {len(source_titan_warnings)}")

    report = {
        "schema_version": 1,
        "protocol_id": "titan-self-evolution-closed-loop-v1.0",
        "generated_at": now_iso(),
        "status": "pass" if not validation_errors else "fail",
        "mode": "closed_loop_summary",
        "source_titan_chain": source_titan_chain_summary,
        "source_chain_summary": source_chain_summary,
        "loop_summary": loop_summary,
        "loop_stages": stages,
        "git_metadata": git_metadata,
        "execution_boundary": EXECUTION_BOUNDARY,
        "validation": {
            "errors": validation_errors,
            "warnings": validation_warnings,
        },
        "evidence_refs": sorted({
            relpath(PROTOCOL_PATH),
            relpath(TEMPLATE_PATH),
            relpath(TASK_PACK_PATH),
            "outputs/reports/titan-review-packet-v0.8.json",
            "outputs/reports/titan-self-health-radar-v0.2.json",
            "outputs/reports/titan-repair-proposal-generator-v0.3.json",
            "outputs/reports/titan-sandbox-patch-lane-v0.4.json",
            "outputs/reports/titan-verified-candidate-review-v0.5.json",
            "outputs/reports/titan-human-gated-apply-v0.6.json",
            "outputs/reports/titan-apply-execution-v0.7.json",
            "outputs/reports/titan-review-packet-v0.8.json",
            "scripts/titan_review_packet.py",
            "scripts/titan_self_evolution_closed_loop.py",
        }),
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    source = report["source_titan_chain"]
    source_summary = report["source_chain_summary"]
    loop = report["loop_summary"]
    lines = [
        "# Titan Self-Evolution Closed Loop v1.0",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Status: {report['status']}",
        f"- Source Titan chain: {source['protocol_id']} ({source['overall_color']} / {source['overall_score']})",
        f"- Closed loop complete: {str(loop['self_evolution_loop_complete']).lower()}",
        f"- Human gate required: {str(loop['human_gate_required']).lower()}",
        f"- Git dirty: {str(report['git_metadata']['dirty']).lower()}",
        "",
        "## Closed Loop Summary",
        f"- self-evolution loop complete: {str(loop['self_evolution_loop_complete']).lower()}",
        f"- human gate required: {str(loop['human_gate_required']).lower()}",
        f"- archive permission granted: {str(loop['archive_permission_granted']).lower()}",
        f"- recommended next step: {loop['recommended_next_step']}",
        "",
        "## Source Chain Summary",
        f"- stage count: {source_summary['stage_count']}",
        f"- verified stage count: {source_summary['verified_stage_count']}",
        f"- historical warning count: {source_summary['historical_warning_count']}",
        f"- error count: {source_summary['error_count']}",
        f"- overall color: {source_summary['overall_color']}",
        f"- overall score: {source_summary['overall_score']}",
        "",
        "## Loop Stages",
    ]
    for stage in report["loop_stages"]:
        lines.extend([
            f"- **{stage['stage_id']}** ({stage['color']}) — {stage['note']}",
            f"  - status: {stage['status']}",
            f"  - path: {stage['path']}",
        ])
        if stage.get("notes"):
            lines.append(f"  - note: {', '.join(stage['notes'])}")
    lines.extend([
        "",
        "## Git Metadata",
        f"- latest commit: {report['git_metadata']['latest_commit']}",
        f"- status short: {report['git_metadata']['status_short'] or '(clean)'}",
        "",
        "## Execution Boundary",
    ])
    for key, value in report["execution_boundary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend([
        "",
        "## Stop Line",
        "- This slice summarizes the Titan closed loop only. It does not create executable patches, apply repairs, restart services, send Telegram messages, read secrets/private data, commit changes, or self-approve archive.",
        f"- Recommended next step: {loop['recommended_next_step']}",
    ])
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any]) -> tuple[Path, Path]:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown = render_markdown(report)
    OUT_MD.write_text(markdown, encoding="utf-8")
    return OUT_JSON, OUT_MD


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Titan Self-Evolution Closed Loop v1.0")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    args = parser.parse_args()

    report = build_report()
    json_path, md_path = write_outputs(report)

    if args.format == "markdown":
        print(md_path.read_text(encoding="utf-8"), end="")
        return 0

    summary = {
        "ok": report["status"] == "pass",
        "protocol_id": report["protocol_id"],
        "status": report["status"],
        "json": relpath(json_path),
        "markdown": relpath(md_path),
        "loop_stage_count": len(report["loop_stages"]),
        "recommended_next_step": report["loop_summary"]["recommended_next_step"],
        "validation": report["validation"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
