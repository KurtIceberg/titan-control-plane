#!/usr/bin/env python3
"""Titan L5.8 soak/runbook finalization.

Summarizes the completed manual-gated L5 baseline and emits a repo-local runbook.
It does not execute actions or open higher autonomy.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from titan_l5_dry_run_plan_queue import build_dry_run_queue  # noqa: E402
from titan_l5_health_digest import build_digest  # noqa: E402

PROTOCOL_ID = "titan-l5-soak-runbook-v0.1"
OUTPUT_JSON = REPO_ROOT / "outputs/reports/titan-l5-soak-runbook-v0.1.json"
OUTPUT_MD = REPO_ROOT / "outputs/reports/titan-l5-soak-runbook-v0.1.md"

L5_ARTIFACT_CHAIN = [
    "titan-l5-routine-evolution-autopilot-v0.1",
    "titan-l5-routine-evolution-runner-v0.1",
    "titan-l5-kill-switch-audit-ledger-v0.1",
    "titan-l5-health-digest-v0.1",
    "titan-l5-review-packet-draft-v0.1",
    "titan-l5-approval-envelope-v0.1",
    "titan-l5-dry-run-plan-queue-v0.1",
    "titan-l5-one-shot-routine-v0.1",
    "titan-l5-soak-runbook-v0.1",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_soak_runbook(limit: int) -> dict[str, Any]:
    digest = build_digest(limit)
    queue = build_dry_run_queue(limit)
    return {
        "schema_version": 1,
        "protocol_id": PROTOCOL_ID,
        "generated_at": now_iso(),
        "status": "l5_manual_gated_baseline_complete",
        "mode": "manual_soak_runbook",
        "trigger": "manual_cli",
        "completion_summary": {
            "l5_artifact_count": len(L5_ARTIFACT_CHAIN),
            "l5_manual_gated_baseline_complete": True,
            "higher_autonomy_open": False,
            "next_decision_requires_kurt": True,
            "soak_recommended_before_more_autonomy": True,
            "current_health_color": digest.get("digest_summary", {}).get("health_color"),
            "dry_run_plan_count": queue.get("queue_summary", {}).get("plan_count"),
        },
        "artifact_chain": L5_ARTIFACT_CHAIN,
        "runbook": [
            "Keep .harness/titan/kill-switch.json available and fail-closed.",
            "Use titan_l5_health_digest.py for manual status digest.",
            "Use titan_l5_review_packet_draft.py before any decision.",
            "Use titan_l5_approval_envelope.py to prepare approval payloads; generation alone is not approval.",
            "Use titan_l5_dry_run_plan_queue.py to inspect planned actions.",
            "Use titan_l5_one_shot_routine.py only with explicit Kurt approval flags and fixed allowlisted action ids.",
            "Do not add daemon/cron/scheduler/runtime hooks without a new design-only gate and fresh approval.",
        ],
        "soak_policy": {
            "minimum_successful_manual_runs_before_more_autonomy": 3,
            "requires_clean_audit_ledger": True,
            "requires_no_kill_switch_blocks": True,
            "requires_fresh_kurt_decision": True,
            "automatic_escalation_allowed": False,
        },
        "source_digest": {
            "protocol_id": digest.get("protocol_id"),
            "health_color": digest.get("digest_summary", {}).get("health_color"),
            "warning_count": digest.get("digest_summary", {}).get("warning_count"),
        },
        "source_dry_run_queue": {
            "protocol_id": queue.get("protocol_id"),
            "status": queue.get("status"),
            "execution_allowed_now": queue.get("queue_summary", {}).get("execution_allowed_now"),
        },
        "output_paths": {
            "json": str(OUTPUT_JSON.relative_to(REPO_ROOT)),
            "markdown": str(OUTPUT_MD.relative_to(REPO_ROOT)),
        },
        "execution_boundary": {
            "manual_trigger_only": True,
            "writes_repo_local_runbook": True,
            "executes_actions": False,
            "opens_higher_autonomy": False,
            "daemon_created": False,
            "cron_created": False,
            "scheduler_created": False,
            "runtime_hook_created": False,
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
            "self_approval_allowed": False,
            "widens_allowlist": False,
        },
    }


def render_markdown(runbook: dict[str, Any]) -> str:
    summary = runbook["completion_summary"]
    lines = [
        "# Titan L5.8 Soak Runbook v0.1",
        "",
        f"- Protocol: `{runbook['protocol_id']}`",
        f"- Status: `{runbook['status']}`",
        f"- L5 manual-gated baseline complete: `{str(summary['l5_manual_gated_baseline_complete']).lower()}`",
        f"- Higher autonomy open: `{str(summary['higher_autonomy_open']).lower()}`",
        f"- Next decision requires Kurt: `{str(summary['next_decision_requires_kurt']).lower()}`",
        "",
        "## Runbook",
        "",
    ]
    for item in runbook["runbook"]:
        lines.append(f"- {item}")
    lines.extend(["", "## Soak Policy", ""])
    for key, value in runbook["soak_policy"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Boundary", ""])
    for key, value in runbook["execution_boundary"].items():
        lines.append(f"- `{key}`: `{str(value).lower()}`")
    lines.append("")
    return "\n".join(lines)


def write_outputs(runbook: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(runbook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_MD.write_text(render_markdown(runbook), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Titan L5 final soak/runbook report.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--limit", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runbook = build_soak_runbook(max(0, args.limit))
    if not args.no_write:
        write_outputs(runbook)
    print(json.dumps(runbook, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(runbook))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
