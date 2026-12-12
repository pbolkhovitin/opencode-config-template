#!/usr/bin/env python3
"""Build a durable handoff document for the current project session.

The script is deliberately read-only: it collects the project contract, git
state and the next step, then writes one Markdown file under docs/handoffs/.
Use --print to show the document without writing anything.

    oc-handoff.py
    oc-handoff.py --print
    oc-handoff.py --title "API · billing" --session-id ses_123
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

CONTRACT = [
    "AGENT_CONTEXT.md",
    "docs/ROADMAP.md",
    "docs/SESSION_INDEX.md",
    "docs/SESSION_PLAYBOOK.md",
]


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
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def git_root(start: Path) -> Path:
    value = run_git(start, "rev-parse", "--show-toplevel")
    return Path(value) if value else start.resolve()


def read_optional(path: Path, limit: int = 240) -> str:
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) > limit:
        lines = lines[:limit] + [f"… (обрезано, всего {len(lines)} строк)"]
    return "\n".join(lines).strip()


def section(text: str, heading: str) -> str:
    match = re.search(
        rf"^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def first_nonempty(text: str) -> str:
    for line in text.splitlines():
        value = line.strip().lstrip("-* ").strip()
        if value:
            return value
    return ""


def slugify(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9а-яё]+", "-", value)
    return value.strip("-")[:48] or "session"


def collect(root: Path, session_id: str | None, title: str | None) -> dict:
    context_path = root / "AGENT_CONTEXT.md"
    context = read_optional(context_path)
    roadmap = read_optional(root / "docs" / "ROADMAP.md")
    index = read_optional(root / "docs" / "SESSION_INDEX.md", limit=160)

    branch = run_git(root, "rev-parse", "--abbrev-ref", "HEAD") or "—"
    head = run_git(root, "log", "-1", "--format=%h %s") or "—"
    log = run_git(root, "log", "-8", "--oneline", "--decorate")
    status = run_git(root, "status", "--short")
    diff = run_git(root, "diff", "--stat")
    staged = run_git(root, "diff", "--cached", "--stat")

    next_step = first_nonempty(section(context, "Следующий шаг"))
    milestone = section(context, "Текущая веха")
    open_questions = section(context, "Открытые вопросы")

    project = section(context, "Проект")
    project_name = first_nonempty(project) or root.name
    goal = title or first_nonempty(milestone) or project_name

    return {
        "root": str(root),
        "project": project_name,
        "title": goal,
        "session_id": session_id or "—",
        "branch": branch,
        "head": head,
        "log": log,
        "status": status,
        "diff": diff,
        "staged": staged,
        "context": context,
        "roadmap": roadmap,
        "index": index,
        "next_step": next_step or "уточнить следующий шаг в AGENT_CONTEXT.md",
        "open_questions": open_questions,
        "created": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }


def render(data: dict) -> tuple[str, str]:
    prompt = "\n".join(
        [
            f"Продолжи работу над проектом «{data['project']}».",
            "",
            "Сначала прочитай:",
            "- AGENT_CONTEXT.md",
            "- docs/ROADMAP.md",
            "- docs/SESSION_INDEX.md",
            f"- {data['handoff_path']}",
            "",
            f"Текущая веха: {data['title']}",
            f"Следующий шаг: {data['next_step']}",
            "",
            "Не повторяй уже выполненную работу. Проверь git status и продолжи с указанного шага.",
        ]
    )

    fence = "```"
    lines = [
        f"# Handoff — {data['title']}",
        "",
        f"- Дата: {data['created']}",
        f"- Проект: {data['project']}",
        f"- Корень: {data['root']}",
        f"- Ветка: {data['branch']}",
        f"- HEAD: {data['head']}",
        f"- Сессия: {data['session_id']}",
        "",
        "## Как продолжить",
        "",
        "1. Открой проект в OpenCode.",
        "2. Прочитай `AGENT_CONTEXT.md`, `docs/ROADMAP.md`, `docs/SESSION_INDEX.md` и этот файл.",
        f"3. Первый шаг: {data['next_step']}",
        "4. Не повторяй уже сделанное; сверься с `git status` и журналом ниже.",
        "",
        "## Состояние git",
        "",
        fence + "text",
        f"branch: {data['branch']}",
        f"head:   {data['head']}",
        "",
        "log:",
        data["log"] or "—",
        fence,
        "",
        "Изменения:",
        "",
        fence + "text",
        data["status"] or "рабочее дерево чистое",
        fence,
        "",
        "Diff:",
        "",
        fence + "text",
        data["diff"] or "—",
        fence,
        "",
        "Staged:",
        "",
        fence + "text",
        data["staged"] or "—",
        fence,
        "",
        "## AGENT_CONTEXT.md",
        "",
        data["context"] or "_Файл отсутствует._",
        "",
        "## docs/ROADMAP.md",
        "",
        data["roadmap"] or "_Файл отсутствует._",
        "",
        "## docs/SESSION_INDEX.md",
        "",
        data["index"] or "_Файл отсутствует._",
    ]

    if data["open_questions"]:
        lines += ["", "## Открытые вопросы", "", data["open_questions"]]

    lines += [
        "",
        "## Промпт для новой сессии",
        "",
        fence + "text",
        prompt,
        fence,
        "",
    ]
    return "\n".join(lines), prompt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="project directory (default: current)")
    parser.add_argument("--session-id", default=None, help="OpenCode session id")
    parser.add_argument("--title", default=None, help="handoff title")
    parser.add_argument("--out", default=None, help="output path (default: docs/handoffs/<date>-<slug>.md)")
    parser.add_argument("--print", dest="print_only", action="store_true", help="print instead of writing")
    parser.add_argument("--json", action="store_true", help="print metadata as JSON")
    parser.add_argument("--force", action="store_true", help="overwrite an existing output file")
    args = parser.parse_args()

    root = git_root(Path(args.root).expanduser())
    data = collect(root, args.session_id, args.title)

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out = Path(args.out).expanduser() if args.out else root / "docs" / "handoffs" / f"{stamp}-{slugify(data['title'])}.md"
    if not out.is_absolute():
        out = root / out
    data["handoff_path"] = str(out.relative_to(root)) if out.is_relative_to(root) else str(out)

    body, prompt = render(data)
    data["prompt"] = prompt

    if args.print_only:
        print(body, end="")
        return 0

    if out.exists() and not args.force:
        print(f"{out} already exists; use --force", file=sys.stderr)
        return 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")

    if args.json:
        print(json.dumps({**data, "path": str(out)}, ensure_ascii=False, indent=2))
    else:
        print(f"handoff: {out}")
        print()
        print(prompt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
