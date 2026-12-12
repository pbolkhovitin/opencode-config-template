#!/usr/bin/env python3
"""Check the project session contract and optionally install a pre-commit hook.

Exit codes: 0 — no errors, 1 — errors found (or hook refused), 2 — bad usage.

    oc-session-check.py
    oc-session-check.py --strict
    oc-session-check.py --write-report
    oc-session-check.py --install-pre-commit
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CONTRACT = [
    "AGENT_CONTEXT.md",
    "docs/ROADMAP.md",
    "docs/SESSION_INDEX.md",
    "docs/SESSION_PLAYBOOK.md",
]
HEADER = "| ID | Тип | Область | Цель | Статус | Открыта | Закрыта | Заметки |"
HOOK_MARKER = "# oc-session-check"


def run_git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def git_root(start: Path) -> Path:
    value = run_git(start, "rev-parse", "--show-toplevel")
    return Path(value) if value else start.resolve()


def parse_index(markdown: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in markdown.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 8:
            continue
        if cells[0] in {"ID", "---"} or set(cells[0]) <= {"-", ":"}:
            continue
        if cells[0] in {"", "—"}:
            continue
        rows.append(
            {
                "id": cells[0],
                "type": cells[1],
                "area": cells[2],
                "goal": cells[3],
                "status": cells[4],
                "opened": cells[5],
                "closed": cells[6],
                "notes": cells[7],
            }
        )
    return rows


def check(root: Path, now: datetime | None = None) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    for name in CONTRACT:
        if not (root / name).is_file():
            add("error", "missing", f"нет {name}")

    context = root / "AGENT_CONTEXT.md"
    if context.is_file() and not context.read_text(encoding="utf-8", errors="replace").strip():
        add("error", "empty-context", "AGENT_CONTEXT.md пуст")

    index_path = root / "docs" / "SESSION_INDEX.md"
    if index_path.is_file():
        rows = parse_index(index_path.read_text(encoding="utf-8", errors="replace"))
        seen: set[str] = set()
        active_work = 0
        active_hub = 0
        for row in rows:
            if row["id"] in seen:
                add("error", "duplicate", f"дубликат сессии {row['id']} в SESSION_INDEX.md")
            seen.add(row["id"])
            if row["status"].lower() not in {"active", "open", "открыта", "в работе"}:
                continue
            if row["type"].upper() == "HUB":
                active_hub += 1
            elif row["type"].upper() == "WORK":
                active_work += 1
        if active_hub > 1:
            add("error", "hub-limit", f"активных HUB: {active_hub}, лимит 1")
        if active_work > 3:
            add("error", "work-limit", f"активных WORK: {active_work}, лимит 3")

    if context.is_file() and (root / ".git").is_dir():
        stamp = run_git(
            root,
            "log",
            "-1",
            "--format=%ct",
            "--",
            ".",
            ":(exclude)AGENT_CONTEXT.md",
            ":(exclude)docs/**",
        )
        if stamp.isdigit():
            latest = int(stamp)
            modified = int(context.stat().st_mtime)
            if latest > modified + 3600:
                age = (latest - modified) // 3600
                add(
                    "warning",
                    "stale-context",
                    f"AGENT_CONTEXT.md старше последнего коммита кода на ~{age} ч",
                )

    return findings


def render_report(root: Path, findings: list[dict[str, str]]) -> str:
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    lines = [
        "# Аудит сессий",
        "",
        f"- Дата: {stamp}",
        f"- Проект: {root}",
        f"- Ошибок: {sum(1 for item in findings if item['level'] == 'error')}",
        f"- Предупреждений: {sum(1 for item in findings if item['level'] == 'warning')}",
        "",
    ]
    if not findings:
        lines.append("Контракт сессий в порядке.")
    else:
        lines += ["| Уровень | Код | Сообщение |", "| --- | --- | --- |"]
        for item in findings:
            lines.append(f"| {item['level']} | {item['code']} | {item['message']} |")
    lines.append("")
    return "\n".join(lines)


def install_hook(root: Path, force: bool) -> int:
    git_dir = run_git(root, "rev-parse", "--git-dir")
    if not git_dir:
        print(f"{root}: не git-репозиторий", file=sys.stderr)
        return 1
    hook = (root / git_dir / "hooks" / "pre-commit").resolve()
    hook.parent.mkdir(parents=True, exist_ok=True)

    if hook.exists():
        text = hook.read_text(encoding="utf-8", errors="replace")
        if HOOK_MARKER not in text and not force:
            print(f"{hook} уже существует и создан не нами; используйте --force", file=sys.stderr)
            return 1

    script = Path(__file__).resolve()
    body = (
        "#!/bin/sh\n"
        f"{HOOK_MARKER}\n"
        "# Проверяет контракт сессий перед коммитом. Удалите этот файл или строку-маркер, чтобы отключить.\n"
        f'exec "{sys.executable}" "{script}" --root "$(git rev-parse --show-toplevel)" --strict --quiet\n'
    )
    hook.write_text(body, encoding="utf-8")
    hook.chmod(0o755)
    print(f"installed: {hook}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="project directory (default: current)")
    parser.add_argument("--strict", action="store_true", help="exit 1 when errors are found")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--write-report", action="store_true", help="write docs/SESSION_AUDIT.md")
    parser.add_argument("--install-pre-commit", action="store_true", help="install a git pre-commit hook")
    parser.add_argument("--force", action="store_true", help="overwrite a foreign pre-commit hook")
    parser.add_argument("--quiet", action="store_true", help="only print errors")
    args = parser.parse_args()

    root = git_root(Path(args.root).expanduser())

    if args.install_pre_commit:
        return install_hook(root, args.force)

    findings = check(root)

    if args.write_report:
        target = root / "docs" / "SESSION_AUDIT.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_report(root, findings), encoding="utf-8")
        if not args.quiet:
            print(f"report: {target}")

    if args.json:
        print(json.dumps({"root": str(root), "findings": findings}, ensure_ascii=False, indent=2))
    elif not args.quiet or any(item["level"] == "error" for item in findings):
        if not findings:
            print("session contract: ok")
        for item in findings:
            if args.quiet and item["level"] != "error":
                continue
            print(f"{item['level']}: {item['code']}: {item['message']}")

    if args.strict and any(item["level"] == "error" for item in findings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
