import json
import os
from pathlib import Path


def test_ocp_script_is_executable_and_knows_profiles():
    script = Path("scripts/ocp")
    assert script.exists()
    assert os.access(script, os.X_OK)
    text = script.read_text()
    for profile in ("default", "dev", "infra", "net", "sec", "ot", "mgnt", "design"):
        assert profile in text
    for removed in ("devops", "fullstack", "sec-lm"):
        assert removed not in text


def test_ocp_uses_standalone_server():
    """v2: конфигом владеет фоновый сервис, профиль применяется только с --standalone."""
    script = Path("scripts/ocp").read_text()
    assert "OPENCODE_CONFIG" in script
    assert "opencode --standalone" in script


def test_ocp_has_server_modes():
    """Режимы серверов: явный профиль, мульти-серверы, статус и остановка."""
    script = Path("scripts/ocp").read_text()
    for subcommand in ("serve", "switch", "status", "stop"):
        assert subcommand in script
    assert "--multi" in script
    assert "-f|--foreground" in script
    assert "OPENCODE_PASSWORD" in script


def test_ocp_switches_profile_live():
    """Профиль сервера меняется без рестарта: симлинк + opencode reload --server."""
    script = Path("scripts/ocp").read_text()
    assert "active-%s.json" in script
    assert "reload --server" in script
    assert "OCP_SERVE_BIN" in script
    assert "ln -sfn" in script


def test_ocp_prints_pairing_link():
    """При запуске сервера печатается одноразовая ссылка сопряжения."""
    script = Path("scripts/ocp").read_text()
    assert "/auth/connect/" in script
    assert "POST /api/pair" in script
    assert "pairing:" in script
    assert "pair_link" in script


def test_ocp_has_access_command():
    """ocp access: готовый список URL/паролей/pairing для web/Desktop."""
    script = Path("scripts/ocp").read_text()
    assert "access_cmd" in script
    assert "access.txt" in script
    assert "ocp access" in script
    assert "access|pair" in script


def test_ocp_multi_picker_marks_several_profiles():
    script = Path("scripts/ocp").read_text()
    assert "--multi" in script
    assert "отметить несколько" in script
    assert "ctrl-a:select-all" in script


def test_ocp_server_state_is_private():
    script = Path("scripts/ocp").read_text()
    assert 'XDG_STATE_HOME' in script
    assert "chmod 700" in script
    assert "chmod 600" in script
    assert "OCP_PASSWORD" in script


def test_ocp_menu_lists_server_modes():
    script = Path("scripts/ocp").read_text()
    assert "opencode mode> " in script
    for marker in ("сервер одного профиля", "несколько серверов", "сменить профиль"):
        assert marker in script


def test_ocp_server_ports_are_distinct():
    import re

    script = Path("scripts/ocp").read_text()
    block = re.search(r"profile_port\(\) \{(.*?)\n\}", script, re.S)
    assert block, "profile_port not found"
    ports = re.findall(r"echo (\d+)", block.group(1))
    assert len(ports) == 8
    assert len(set(ports)) == 8


def test_ocp_continues_last_session_by_default():
    """Запуск не должен создавать новую сессию каждый раз."""
    script = Path("scripts/ocp").read_text()
    assert "resume=(--continue)" in script
    assert "exec opencode --standalone \"${resume[@]}\"" in script
    # явный выбор сессии отключает автоматический --continue
    for flag in ("-c", "--continue", "-s", "--session", "--session=*"):
        assert flag in script


def test_tui_exports_profile_for_window_title():
    """TUI получает имя профиля для заголовка окна."""
    script = Path("scripts/ocp").read_text()
    assert 'export OPENCODE_PROFILE="$choice"' in script


def test_profile_aliases_use_standalone_server_and_continue():
    setup_sh = Path("setup.sh").read_text()
    assert 'opencode --standalone --continue"' in setup_sh
    assert (
        "OPENCODE_CONFIG=~/.config/opencode-net/opencode.json "
        "opencode --standalone --continue" in setup_sh
    )
    setup_ps1 = Path("setup.ps1").read_text()
    assert "& opencode --standalone --continue @ForwardArgs" in setup_ps1


def test_default_alias_continues_but_keeps_subcommands():
    """oc продолжает сессию, но session/models/mcp и др. работают как раньше."""
    setup_sh = Path("setup.sh").read_text()
    assert "command opencode --continue" in setup_sh
    for sub in ("session", "models", "mcp", "plugin", "debug", "serve", "run"):
        assert sub in setup_sh


def test_delegation_docs_exist():
    assert Path("docs/profiles-agents-matrix.md").is_file()
    assert Path("docs/project-config-template.json").is_file()
    agents = Path("config/AGENTS.md").read_text()
    assert "Субагенты: когда параллельно, когда inline" in agents


def test_project_config_template_is_valid_json():
    cfg = json.loads(Path("docs/project-config-template.json").read_text())
    assert "servers" in cfg["mcp"]
    assert cfg["agent"]["project-reviewer"]["mode"] == "subagent"
