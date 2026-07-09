#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS = {
    'openai_like_key': re.compile(r'sk-[A-Za-z0-9_-]{20,}'),
    'github_token': re.compile(r'(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}'),
    'slack_token': re.compile(r'xox[baprs]-[A-Za-z0-9-]{20,}'),
    'google_api_key': re.compile(r'AIza[0-9A-Za-z\-_]{20,}'),
    'private_key': re.compile(r'-----BEGIN (?:RSA |OPENSSH |EC |)PRIVATE KEY-----'),
}
FORBIDDEN_TEXT = [
    '/Users/' + 'kurticeberg',
    '797' + '7457423',
]
FORBIDDEN_NAMES = [
    '.env',
    'runner.pid',
    '.raw.png',
    '.prompt.txt',
]


def iter_text_files():
    for path in ROOT.rglob('*'):
        if not path.is_file():
            continue
        if any(part in {'.git', '__pycache__', '.pytest_cache'} for part in path.parts):
            continue
        if path.suffix.lower() in {'.md', '.py', '.json', '.txt', '.html', '.yml', '.yaml', '.toml'}:
            yield path


def main() -> int:
    errors: list[str] = []

    for path in ROOT.rglob('*'):
        rel = str(path.relative_to(ROOT))
        if any(marker in rel for marker in FORBIDDEN_NAMES):
            errors.append(f'forbidden file name included: {rel}')

    for path in iter_text_files():
        text = path.read_text(encoding='utf-8', errors='replace')
        rel = str(path.relative_to(ROOT))
        for forbidden in FORBIDDEN_TEXT:
            if forbidden in text:
                errors.append(f'{rel}: forbidden private marker {forbidden!r}')
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                errors.append(f'{rel}: matched secret pattern {name}')
        if path.suffix == '.json':
            try:
                json.loads(text)
            except Exception as exc:
                errors.append(f'{rel}: invalid json: {exc}')

    scripts = sorted((ROOT / 'scripts').glob('*.py'))
    if scripts:
        result = subprocess.run([sys.executable, '-m', 'py_compile', *map(str, scripts)], cwd=ROOT, text=True, capture_output=True)
        if result.returncode != 0:
            errors.append('py_compile failed:\n' + result.stdout + result.stderr)

    list_tools = subprocess.run([sys.executable, 'scripts/titan_control_mcp.py', '--list-tools'], cwd=ROOT, text=True, capture_output=True)
    if list_tools.returncode != 0:
        errors.append('titan_control_mcp --list-tools failed:\n' + list_tools.stdout + list_tools.stderr)

    if errors:
        print('\n'.join(errors))
        return 1
    print('TITAN public package checks passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
