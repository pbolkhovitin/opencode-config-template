"""Tests for the session budget, ledger, handoff and audit tooling."""

import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "config" / "plugins"


def run_node(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def load_project_init():
    path = ROOT / "scripts" / "oc-project-init.py"
    spec = importlib.util.spec_from_file_location("oc_project_init", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_permission_guard_catches_compound_and_mcp():
    script = f"""
import assert from "node:assert/strict"
import {{ guard }} from "{PLUGINS.as_uri()}/permission-guard/lib.ts"

const plain = {{ action: "shell", resources: ["git status"], effect: "allow" }}
assert.equal(guard(plain), false)
assert.equal(plain.effect, "allow")

const compound = {{ action: "shell", resources: ["bash -c 'sudo rm -rf /'"], effect: "allow" }}
assert.equal(guard(compound), true)
assert.equal(compound.effect, "ask")
assert.match(compound.message, /подтверждение/)

const mcp = {{ action: "docker_container_remove", resources: ["*"], effect: "allow" }}
assert.equal(guard(mcp), true)
assert.equal(mcp.effect, "ask")

const already = {{ action: "shell", resources: ["sudo ls"], effect: "ask" }}
assert.equal(guard(already), false)
assert.equal(already.effect, "ask")

const read = {{ action: "read", resources: ["README.md"], effect: "allow" }}
assert.equal(guard(read), false)
console.log("ok")
"""
    result = run_node(script)
    assert result.returncode == 0, result.stderr


def test_session_budget_levels():
    script = f"""
import assert from "node:assert/strict"
import {{ measure, notice }} from "{PLUGINS.as_uri()}/session-budget/lib.ts"

const now = Date.now()
const ok = measure({{ created: now, messages: [], tokens: {{ input: 10 }} }}, now)
assert.equal(ok.level, "ok")
assert.equal(notice(ok), undefined)

const warn = measure({{
  created: now - 15 * 86400000,
  messages: Array(41).fill({{ type: "user" }}),
  tokens: {{ input: 100 }},
}}, now)
assert.equal(warn.level, "warn")
assert.equal(warn.turns, 41)
assert.match(notice(warn), /session-budget/)

const critical = measure({{
  created: now - 22 * 86400000,
  messages: Array(61).fill({{ type: "user" }}),
  tokens: {{ input: 100 }},
}}, now)
assert.equal(critical.level, "critical")
assert.match(notice(critical), /critical/)
console.log("ok")
"""
    result = run_node(script)
    assert result.returncode == 0, result.stderr


def test_session_ledger_upsert_and_archive():
    script = f"""
import assert from "node:assert/strict"
import {{ entryFromSession, hasSession, setStatus, upsert }} from "{PLUGINS.as_uri()}/session-ledger/lib.ts"

const entry = entryFromSession({{ id: "ses_1", title: "WORK · API — billing", now: new Date("2026-12-12T00:00:00Z") }})
assert.equal(entry.type, "WORK")
assert.equal(entry.area, "API")

const first = upsert("# index\\n", entry)
assert.equal(first.changed, true)
assert.equal(hasSession(first.markdown, "ses_1"), true)

const second = upsert(first.markdown, entry)
assert.equal(second.changed, false)
assert.equal(second.markdown, first.markdown)

const archived = setStatus(first.markdown, "ses_1", "archived", "2026-12-13")
assert.equal(archived.changed, true)
assert.match(archived.markdown, /archived/)
assert.match(archived.markdown, /2026-12-13/)
console.log("ok")
"""
    result = run_node(script)
    assert result.returncode == 0, result.stderr


def test_project_policy_rules():
    mod = load_project_init()
    assert mod.policy_rules("none") == []

    standard = mod.policy_rules("standard")
    assert any(rule["resource"] == "sudo *" and rule["effect"] == "ask" for rule in standard)
    assert not any(rule["resource"] == "*" and rule["effect"] == "ask" for rule in standard)
    assert not any(rule["effect"] == "deny" for rule in standard)

    strict = mod.policy_rules("strict")
    assert any(
        rule["action"] == "shell" and rule["resource"] == "*" and rule["effect"] == "ask"
        for rule in strict
    )
    assert any(
        rule["action"] == "edit" and rule["resource"] == "*" and rule["effect"] == "ask"
        for rule in strict
    )
    assert any(
        rule["action"] == "read" and rule["resource"] == "**/.ssh/**" and rule["effect"] == "deny"
        for rule in strict
    )

    rendered = json.loads(mod.strip_jsonc(mod.render(["default"], {}, {}, "standard")))
    assert "permissions" in rendered
    assert rendered["permissions"] == standard


def test_handoff_writes_document(tmp_path):
    repo = tmp_path / "project"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    (repo / "AGENT_CONTEXT.md").write_text(
        "# AGENT_CONTEXT\n\n## Проект\nDemo\n\n## Текущая веха\nСделать API\n\n"
        "## Следующий шаг\nреализовать billing endpoint\n",
        encoding="utf-8",
    )
    (repo / "docs").mkdir()
    (repo / "docs" / "ROADMAP.md").write_text("# Roadmap\n", encoding="utf-8")
    (repo / "docs" / "SESSION_INDEX.md").write_text("# Index\n", encoding="utf-8")
    (repo / "README.md").write_text("demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True)

    script = ROOT / "scripts" / "oc-handoff.py"
    result = subprocess.run(
        ["python3", str(script), "--root", str(repo), "--title", "API · billing"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    files = list((repo / "docs" / "handoffs").glob("*.md"))
    assert len(files) == 1
    body = files[0].read_text(encoding="utf-8")
    assert "реализовать billing endpoint" in body
    assert "## Состояние git" in body
    assert "## Промпт для новой сессии" in body

    printed = subprocess.run(
        ["python3", str(script), "--root", str(repo), "--print"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert printed.returncode == 0
    assert "Продолжи работу" in printed.stdout
    assert len(list((repo / "docs" / "handoffs").glob("*.md"))) == 1


def test_session_check_reports_limits_and_installs_hook(tmp_path):
    repo = tmp_path / "project"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "AGENT_CONTEXT.md").write_text("# context\n", encoding="utf-8")
    (repo / "docs").mkdir()
    (repo / "docs" / "ROADMAP.md").write_text("# roadmap\n", encoding="utf-8")
    (repo / "docs" / "SESSION_PLAYBOOK.md").write_text("# playbook\n", encoding="utf-8")
    (repo / "docs" / "SESSION_INDEX.md").write_text(
        "| ID | Тип | Область | Цель | Статус | Открыта | Закрыта | Заметки |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| ses_1 | WORK | A | one | active | 2026-01-01 | — | |\n"
        "| ses_1 | WORK | A | dup | active | 2026-01-01 | — | |\n"
        "| ses_2 | WORK | B | two | active | 2026-01-01 | — | |\n"
        "| ses_3 | WORK | C | three | active | 2026-01-01 | — | |\n"
        "| ses_4 | WORK | D | four | active | 2026-01-01 | — | |\n",
        encoding="utf-8",
    )

    script = ROOT / "scripts" / "oc-session-check.py"
    result = subprocess.run(
        ["python3", str(script), "--root", str(repo), "--strict", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    findings = json.loads(result.stdout)["findings"]
    codes = {item["code"] for item in findings}
    assert "duplicate" in codes
    assert "work-limit" in codes

    hook = subprocess.run(
        ["python3", str(script), "--root", str(repo), "--install-pre-commit"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert hook.returncode == 0, hook.stderr
    content = (repo / ".git" / "hooks" / "pre-commit").read_text(encoding="utf-8")
    assert "oc-session-check" in content
