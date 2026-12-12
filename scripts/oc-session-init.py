#!/usr/bin/env python3
"""Ensure the project-session contract files exist.

The base session workflow (see `instructions/project-sessions.md`) requires
four files in every project:

    AGENT_CONTEXT.md
    docs/ROADMAP.md
    docs/SESSION_INDEX.md
    docs/SESSION_PLAYBOOK.md

This script creates only the missing files from
`config/templates/project-sessions`. It never overwrites existing files unless
`--force` is given, so it is safe to run at every session start.

Usage:
    oc-session-init.py                 # apply in the current project
    oc-session-init.py --check         # report only; rc=1 if files are missing
    oc-session-init.py --root PATH     # explicit project root
    oc-session-init.py --force         # overwrite template files (dangerous)
    oc-session-init.py --quiet         # no normal output
    oc-session-init.py --json          # machine-readable report
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

MARKERS = (
    ".git",
    ".opencode",
    "AGENTS.md",
    "opencode.json",
    "opencode.jsonc",
    "docs",
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "composer.json",
    "Gemfile",
    "Makefile",
)

# template path -> project path
CONTRACT = {
    "AGENT_CONTEXT.md": "AGENT_CONTEXT.md",
    "docs/ROADMAP.md": "docs/ROADMAP.md",
    "docs/SESSION_INDEX.md": "docs/SESSION_INDEX.md",
    "SESSION_PLAYBOOK.md": "docs/SESSION_PLAYBOOK.md",
}


def git_root(start: Path) -> Path | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode == 0 and out.stdout.strip():
        return Path(out.stdout.strip()).resolve()
    return None


def find_templates(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("OC_SESSION_TEMPLATES"):
        candidates.append(Path(os.environ["OC_SESSION_TEMPLATES"]).expanduser())
    candidates.append(Path.home() / ".config" / "opencode" / "templates" / "project-sessions")
    here = Path(__file__).resolve()
    candidates.append(here.parent.parent / "config" / "templates" / "project-sessions")
    candidates.append(
        Path.home()
        / ".local"
        / "share"
        / "opencode"
        / "opencode-synced"
        / "repo"
        / "config"
        / "templates"
        / "project-sessions"
    )
    for candidate in candidates:
        if (candidate / "AGENT_CONTEXT.md").is_file():
            return candidate
    raise SystemExit(
        "templates not found; pass --templates or run setup.sh "
        "(looked in: " + ", ".join(str(c) for c in candidates) + ")"
    )


def is_project(root: Path, explicit: bool, force: bool) -> bool:
    if force or explicit:
        return True
    home = Path.home().resolve()
    if root in (Path("/").resolve(), home):
        return False
    return any((root / marker).exists() for marker in MARKERS)


def render(text: str, root: Path, name: str) -> str:
    return (
        text.replace("{{PROJECT}}", name)
        .replace("{{ROOT}}", str(root))
        .replace("{{DATE}}", date.today().isoformat())
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=None, help="project root (default: git root or cwd)")
    parser.add_argument("--templates", default=None, help="template directory")
    parser.add_argument("--project-name", default=None, help="project name for templates")
    parser.add_argument("--apply", action="store_true", help="create missing files (default)")
    parser.add_argument("--check", action="store_true", help="report only; rc=1 if files are missing")
    parser.add_argument("--force", action="store_true", help="overwrite existing files")
    parser.add_argument("--quiet", action="store_true", help="suppress normal output")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    args = parser.parse_args()

    cwd = Path.cwd()
    explicit_root = args.root is not None
    root = Path(args.root).expanduser().resolve() if args.root else (git_root(cwd) or cwd.resolve())
    name = args.project_name or root.name or "project"

    report: dict = {
        "root": str(root),
        "project": name,
        "created": [],
        "existing": [],
        "missing": [],
        "skipped": None,
    }

    if not is_project(root, explicit_root, args.force):
        report["skipped"] = "not a project directory (no git/docs/manifest; use --force)"
        if not args.quiet:
            print(f"skip: {root} — {report['skipped']}")
        return 0

    templates = find_templates(args.templates)
    report["templates"] = str(templates)

    for src_rel, dst_rel in CONTRACT.items():
        src = templates / src_rel
        dst = root / dst_rel
        if dst.exists() and not args.force:
            report["existing"].append(dst_rel)
            continue
        if not src.is_file():
            report["missing"].append(f"{src_rel} (template missing)")
            continue
        if args.check:
            report["missing"].append(dst_rel)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = render(src.read_text(encoding="utf-8"), root, name)
        dst.write_text(content, encoding="utf-8")
        report["created"].append(dst_rel)

    if args.check:
        report["ok"] = not report["missing"]
        rc = 0 if report["ok"] else 1
    else:
        report["ok"] = not report["missing"]
        rc = 0 if report["ok"] else 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif not args.quiet:
        if report["created"]:
            print("created: " + ", ".join(report["created"]))
        if report["existing"]:
            print("present: " + ", ".join(report["existing"]))
        if report["missing"]:
            print("missing: " + ", ".join(report["missing"]), file=sys.stderr)
        if not report["created"] and not report["missing"]:
            print(f"session contract ok: {root}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
