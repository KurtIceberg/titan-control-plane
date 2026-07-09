# TITAN Control Plane — Public Release v0.1

TITAN is a human-gated AI control-plane prototype built on top of [Hermes Agent](https://github.com/NousResearch/hermes-agent). It focuses on auditability, evidence spine, approval gates, bounded self-evolution, and personal AI operations.

> This repository is a sanitized public release package. It is meant as a reference implementation and narrative/visual showcase, not a drop-in copy of a private runtime.

## What is included

- `docs/ops/TITAN_*.md` — TITAN protocols and safety boundaries.
- `.harness/templates/titan*.json` — source-controlled schema/template artifacts.
- `docs/examples/acp/titan*.json` — ACP task-pack examples.
- `scripts/titan*.py` — repo-local control-plane scripts and MCP prototype.
- `docs/article/` — Chinese longform article and selected final visual assets.
- `tests/test_public_package.py` — local release sanity checks.

## Core ideas

```text
Hermes provides action capability.
TITAN provides control order.
```

TITAN is organized around:

1. **Control Tower** — read-only status and health surface.
2. **Evidence Spine** — every important operation leaves reviewable artifacts.
3. **Human Gate** — execution, repair, archive, restart, publish, and private-data access require explicit human approval.
4. **Kill Switch / Audit Ledger** — bounded automation must remain stoppable and reviewable.
5. **L5 Roadmap** — future routine evolution is staged, allowlisted, and fail-closed.

## Quick verification

```bash
python3 -m py_compile scripts/*.py
python3 scripts/titan_control_mcp.py --list-tools
python3 tests/test_public_package.py
```

The package intentionally does **not** include private Hermes runtime state, logs, memory DBs, Telegram content, `.env`, generated local evidence under `outputs/`, runner logs, raw image-generation outputs, prompt files, or reference photos.

## Safety boundary

TITAN Public Release v0.1 does not authorize:

- runtime/profile/config mutation;
- Telegram/Discord/X sending or moderation actions;
- service/gateway restarts;
- secret, `.env`, private key, raw log/session/memory DB reads;
- backup/restore/cloud sync;
- automatic repair, commit, push, archive, or self-approval.

## Visual identity

The public visual direction is:

```text
white lizard × titan mecha × industrial control system
```

Selected final illustrations are in `docs/article/`. Raw generations, prompts, and reference photos are intentionally excluded.

## License

Code and documentation derived from Hermes Agent retain the upstream MIT license. See `LICENSE` and `NOTICE.md`.
