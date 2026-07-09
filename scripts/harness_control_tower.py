#!/usr/bin/env python3
"""Emit a repo-local Harness Control Tower status snapshot."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness_health_radar_subprotocol import DEFAULT_RADAR_STATE, build_protocol

REPO_ROOT = Path(__file__).resolve().parents[1]
PROGRESS_PATH = Path(".harness/progress.md")
FEATURES_PATH = Path(".harness/feature_list.json")
CURRENT_STATE_PATH = Path("docs/ops/HARNESS_BASE_SYSTEM_CURRENT_STATE.md")
LOW_TOKEN_CONTRACT_PATH = Path("docs/ops/HARNESS_LOW_TOKEN_LOOP_CONTRACT_V0_1.md")
HEALTH_RADAR_DOC_PATH = Path("docs/ops/HARNESS_HEALTH_RADAR_SUBPROTOCOL_V0_1.md")
HERMES_STATUS_PANEL_SCRIPT = Path("scripts/hermes_system_status_panel.py")
HERMES_STATUS_PANEL_JSON = Path("outputs/reports/hermes-system-status-panel-v1.json")
SECOND_BRAIN_PANEL_JSON = Path.home() / "Projects" / "second-brain" / "evals" / "v1.7" / "unified-status-panel.json"
SECOND_BRAIN_PANEL_MD = Path.home() / "Documents" / "Obsidian Vault" / "Projects" / "第二大脑" / "统一状态面板.md"

SAFE_BOUNDARIES = [
    "repo-local evidence and source-controlled artifacts only",
    "no runtime Hermes mutation",
    "no Telegram send, DM fallback, or specialist @mention",
    "no service restart",
    "no profile/config/provider/memory/cron/webhook mutation",
    "no backup, restore, cloud/offsite sync, cleanup, migration, or production mutation",
    "no secrets, .env, raw logs, sessions, memory records, TencentDB, production SQLite rows, or private Telegram content",
]

DEFAULT_BUDGET = {
    "context_policy": {
        "default_history": "current_state_only",
        "long_docs": "link_only_until_needed",
        "evidence": "store_paths_and_summaries",
        "specialist_context": "self_contained_one_page",
        "chat_history": "do_not_include",
    },
    "token_budget": {
        "main_context_max_tokens": 3000,
        "specialist_context_max_tokens": 1800,
        "review_context_max_tokens": 2200,
        "history_policy": "off_by_default",
        "overflow_action": "summarize_then_continue",
    },
    "loop_budget": {
        "loop_type": "maintenance",
        "max_rounds": 5,
        "max_tool_calls": 20,
        "max_wall_minutes": 20,
        "state_write_policy": "write_short_round_summary",
        "stop_on_repeated_failure": True,
    },
}


def run_git(args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout.strip()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))


def first_matching_line(path: Path, prefix: str) -> str:
    for line in (REPO_ROOT / path).read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            return line.removeprefix(prefix).strip()
    return "unknown"


def latest_done_features(limit: int = 5) -> list[dict[str, str]]:
    data = load_json(FEATURES_PATH)
    features = data.get("features", [])
    if not isinstance(features, list):
        return []
    done: list[dict[str, str]] = []
    for item in reversed(features):
        if not isinstance(item, dict) or item.get("status") != "done":
            continue
        done.append(
            {
                "id": str(item.get("id", "unknown")),
                "name": str(item.get("name") or item.get("title") or item.get("id", "unknown")),
                "review_owner": str(item.get("review_owner", "unknown")),
            }
        )
        if len(done) >= limit:
            break
    return done



def build_health_radar_summary() -> dict[str, Any]:
    if not DEFAULT_RADAR_STATE.is_file():
        return {
            "available": False,
            "status": "missing_source_state",
            "source": str(DEFAULT_RADAR_STATE),
            "read_only": True,
            "modifies_source_projects": False,
            "archive_permission_granted": False,
        }

    protocol = build_protocol(DEFAULT_RADAR_STATE)
    rollup = protocol.get("project_rollup", {}) if isinstance(protocol.get("project_rollup"), dict) else {}
    validation = protocol.get("validation", {}) if isinstance(protocol.get("validation"), dict) else {}
    alignment = protocol.get("harness_alignment", {}) if isinstance(protocol.get("harness_alignment"), dict) else {}
    boundaries = protocol.get("boundaries", {}) if isinstance(protocol.get("boundaries"), dict) else {}
    return {
        "available": True,
        "protocol_id": protocol.get("protocol_id"),
        "status": protocol.get("status"),
        "complete": protocol.get("complete"),
        "source": str(DEFAULT_RADAR_STATE),
        "project_count": rollup.get("project_count"),
        "average_health_score": rollup.get("average_health_score"),
        "overall_color": rollup.get("overall_color"),
        "verification_counts": rollup.get("verification_counts", {}),
        "blocked_project_ids": rollup.get("blocked_project_ids", []),
        "validation_errors": validation.get("errors", []),
        "validation_warnings": validation.get("warnings", []),
        "read_only": boundaries.get("read_only") is True,
        "modifies_source_projects": boundaries.get("modifies_source_projects") is True,
        "archive_permission_granted": alignment.get("archive_permission_granted") is True,
    }


def build_hermes_system_panel_summary() -> dict[str, Any]:
    script = REPO_ROOT / HERMES_STATUS_PANEL_SCRIPT
    if not script.is_file():
        return {
            "available": False,
            "status": "missing_status_panel_script",
            "script": str(HERMES_STATUS_PANEL_SCRIPT),
            "read_only": True,
            "archive_permission_granted": False,
        }
    result = subprocess.run(
        ["python3", str(script)],
        cwd=REPO_ROOT,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        return {
            "available": False,
            "status": "panel_generation_failed",
            "script": str(HERMES_STATUS_PANEL_SCRIPT),
            "returncode": result.returncode,
            "stderr": result.stderr.strip(),
            "read_only": True,
            "archive_permission_granted": False,
        }
    panel_path = REPO_ROOT / HERMES_STATUS_PANEL_JSON
    if not panel_path.is_file():
        return {
            "available": False,
            "status": "missing_generated_panel",
            "script": str(HERMES_STATUS_PANEL_SCRIPT),
            "json": str(HERMES_STATUS_PANEL_JSON),
            "read_only": True,
            "archive_permission_granted": False,
        }
    panel = json.loads(panel_path.read_text(encoding="utf-8"))
    queue = panel.get("operations_queue", {}) if isinstance(panel.get("operations_queue"), dict) else {}
    pending = queue.get("pending_approvals", {}) if isinstance(queue.get("pending_approvals"), dict) else {}
    git_state = panel.get("harness_state", {}).get("git", {}) if isinstance(panel.get("harness_state"), dict) else {}
    return {
        "available": True,
        "status": panel.get("status", "unknown"),
        "panel_id": panel.get("panel_id"),
        "schema_version": panel.get("schema_version"),
        "script": str(HERMES_STATUS_PANEL_SCRIPT),
        "json": str(HERMES_STATUS_PANEL_JSON),
        "dirty_count": git_state.get("dirty_count", "unknown"),
        "agent_count": panel.get("agent_roster", {}).get("count"),
        "pending_approvals": pending.get("pending_count", 0),
        "fresh_approval_required": pending.get("fresh_approval_required_count", 0),
        "auto_execute_allowed": pending.get("auto_execute_allowed_count", 0),
        "recommended_actions": pending.get("by_recommended_action", {}),
        "risk_gates_open": [key for key, value in panel.get("risk_gates", {}).items() if value is True],
        "read_only": panel.get("runtime_boundary", {}).get("read_only_by_default") is True,
        "archive_permission_granted": False,
    }


def build_second_brain_obsidian_summary() -> dict[str, Any]:
    if not SECOND_BRAIN_PANEL_JSON.is_file():
        return {
            "available": False,
            "status": "missing_unified_status_panel",
            "source": str(SECOND_BRAIN_PANEL_JSON),
            "read_only": True,
            "writes_notes": False,
            "mutates_hermes_runtime": False,
            "archive_permission_granted": False,
        }
    try:
        panel = json.loads(SECOND_BRAIN_PANEL_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "available": False,
            "status": "invalid_unified_status_panel",
            "source": str(SECOND_BRAIN_PANEL_JSON),
            "error": f"{type(exc).__name__}: {exc}",
            "read_only": True,
            "writes_notes": False,
            "mutates_hermes_runtime": False,
            "archive_permission_granted": False,
        }
    health = panel.get("health", {}) if isinstance(panel.get("health"), dict) else {}
    second_brain = panel.get("second_brain", {}) if isinstance(panel.get("second_brain"), dict) else {}
    link_smoke = panel.get("link_smoke", {}) if isinstance(panel.get("link_smoke"), dict) else {}
    evidence_chain = panel.get("evidence_chain", {}) if isinstance(panel.get("evidence_chain"), dict) else {}
    runtime = panel.get("hermes_runtime_tool", {}) if isinstance(panel.get("hermes_runtime_tool"), dict) else {}
    ollama = panel.get("ollama_health", {}) if isinstance(panel.get("ollama_health"), dict) else {}
    boundaries = panel.get("boundaries", {}) if isinstance(panel.get("boundaries"), dict) else {}
    return {
        "available": True,
        "status": health.get("overall", "unknown"),
        "evidence_id": panel.get("evidence_id"),
        "evidence_chain": evidence_chain,
        "source": str(SECOND_BRAIN_PANEL_JSON),
        "vault_panel": str(SECOND_BRAIN_PANEL_MD),
        "obsidian_archive": health.get("obsidian_archive"),
        "second_brain_retrieval": health.get("second_brain_retrieval"),
        "integration": health.get("integration"),
        "hermes_runtime_tool": health.get("hermes_runtime_tool"),
        "ollama_embedding": health.get("ollama_embedding"),
        "doc_count": second_brain.get("doc_count"),
        "eval_version": second_brain.get("eval_version"),
        "link_smoke_ok": link_smoke.get("ok") is True,
        "runtime_tool_registered": runtime.get("ok") is True,
        "ollama_ready": ollama.get("ok") is True,
        "read_only": boundaries.get("read_only_retrieval") is True,
        "writes_notes": boundaries.get("writes_notes") is True,
        "mutates_hermes_runtime": boundaries.get("hermes_runtime_mutation") is True,
        "archive_permission_granted": False,
    }


def build_snapshot() -> dict[str, Any]:
    status_short = run_git(["status", "--short"])
    branch = run_git(["branch", "--show-current"])
    latest_commit = run_git(["log", "--oneline", "-1"])
    feature_data = load_json(FEATURES_PATH)
    features = feature_data.get("features", [])

    health_radar = build_health_radar_summary()
    hermes_system_panel = build_hermes_system_panel_summary()
    second_brain_obsidian = build_second_brain_obsidian_summary()

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "project": "Harness Base System / Harness 底座系统",
        "repo": str(REPO_ROOT),
        "branch": branch,
        "latest_commit": latest_commit,
        "worktree_clean": status_short == "",
        "dirty_entries": [] if status_short == "" else status_short.splitlines(),
        "active_feature": first_matching_line(PROGRESS_PATH, "- Active feature:"),
        "baseline_status": first_matching_line(CURRENT_STATE_PATH, "Status:"),
        "features_total": len(features) if isinstance(features, list) else 0,
        "latest_done_slices": latest_done_features(),
        "control_tower": {
            "status": "ready",
            "mode": "repo-local short status panel",
            "default_action": "read short state, select one bounded task, verify, then archive only on approval",
            "next_recommended_slice": "health-radar-evidence-store-v0.1 after Kurt approval",
        },
        "health_radar": health_radar,
        "hermes_system_panel": hermes_system_panel,
        "second_brain_obsidian": second_brain_obsidian,
        "budget_defaults": DEFAULT_BUDGET,
        "safe_boundaries": SAFE_BOUNDARIES,
        "risk_flags": {
            "runtime_mutation_approved": False,
            "telegram_send_approved": False,
            "service_restart_approved": False,
            "backup_restore_approved": False,
            "gate_g_approved": False,
            "secret_or_private_content_read_approved": False,
        },
        "evidence_refs": [
            str(CURRENT_STATE_PATH),
            str(PROGRESS_PATH),
            str(FEATURES_PATH),
            str(LOW_TOKEN_CONTRACT_PATH),
            str(HEALTH_RADAR_DOC_PATH),
            str(HERMES_STATUS_PANEL_SCRIPT),
            str(HERMES_STATUS_PANEL_JSON),
            str(SECOND_BRAIN_PANEL_JSON),
            str(SECOND_BRAIN_PANEL_MD),
        ],
    }


def render_markdown(snapshot: dict[str, Any]) -> str:
    dirty = "clean" if snapshot["worktree_clean"] else "dirty"
    latest = snapshot["latest_done_slices"][:3]
    latest_lines = "\n".join(f"- {item['id']}" for item in latest)
    radar = snapshot.get("health_radar", {})
    hermes_panel = snapshot.get("hermes_system_panel", {})
    second_brain = snapshot.get("second_brain_obsidian", {})
    radar_lines = [
        f"- Status: {radar.get('status', 'unknown')}",
        f"- Overall: {radar.get('overall_color', 'unknown')} / score {radar.get('average_health_score', 'unknown')}",
        f"- Projects: {radar.get('project_count', 'unknown')}",
        f"- Read-only: {radar.get('read_only') is True}",
    ]
    hermes_panel_lines = [
        f"- Status: {hermes_panel.get('status', 'unknown')}",
        f"- Panel: {hermes_panel.get('panel_id', 'unknown')}",
        f"- Agents: {hermes_panel.get('agent_count', 'unknown')}",
        f"- Pending approvals: {hermes_panel.get('pending_approvals', 'unknown')}",
        f"- Fresh approval required: {hermes_panel.get('fresh_approval_required', 'unknown')}",
        f"- Auto-execute allowed: {hermes_panel.get('auto_execute_allowed', 'unknown')}",
        f"- Recommended actions: {hermes_panel.get('recommended_actions', {})}",
        f"- Risk gates open: {hermes_panel.get('risk_gates_open', [])}",
        f"- Read-only: {hermes_panel.get('read_only') is True}",
    ]
    second_brain_lines = [
        f"- Status: {second_brain.get('status', 'unknown')}",
        f"- Evidence ID: {second_brain.get('evidence_id', 'unknown')}",
        f"- Obsidian archive: {second_brain.get('obsidian_archive', 'unknown')}",
        f"- Second Brain retrieval: {second_brain.get('second_brain_retrieval', 'unknown')}",
        f"- Hermes runtime tool: {second_brain.get('hermes_runtime_tool', 'unknown')}",
        f"- Ollama embedding: {second_brain.get('ollama_embedding', 'unknown')}",
        f"- Read-only: {second_brain.get('read_only') is True}",
    ]
    return "\n".join(
        [
            "# Harness Control Tower v0.1 Snapshot",
            "",
            f"- Project: {snapshot['project']}",
            f"- Branch: {snapshot['branch']}",
            f"- Latest commit: {snapshot['latest_commit']}",
            f"- Worktree: {dirty}",
            f"- Features tracked: {snapshot['features_total']}",
            f"- Control tower: {snapshot['control_tower']['status']}",
            "",
            "## Latest Done Slices",
            latest_lines or "- none",
            "",
            "## Health Radar",
            *radar_lines,
            "",
            "## Hermes System Panel",
            *hermes_panel_lines,
            "",
            "## Second Brain / Obsidian",
            *second_brain_lines,
            "",
            "## Stop Lines",
            "- Runtime mutation, Telegram send, restart, backup/restore, Gate G, and secret/private-content reads all remain unapproved by default.",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit Harness Control Tower v0.1 status.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    args = parser.parse_args()

    snapshot = build_snapshot()
    if args.format == "markdown":
        print(render_markdown(snapshot))
    else:
        print(json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
