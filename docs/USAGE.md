# opencode Multi-Profile Setup — Usage Guide

## Overview

Multi-profile конфигурация для opencode CLI. Каждый профиль — изолированный набор MCP
инструментов, плагинов, кастомных агентов, скиллов и разрешений под конкретную задачу.

**Платформа**: Linux (native или WSL), macOS (Apple Silicon/Intel). Windows native — через `setup.ps1` (рекомендуется WSL2).

Синхронизация с GitHub — через opencode-synced (автоматический push локальных изменений
в репозиторий `YOUR_ORG/opencode-config-template`).

Пошаговые сценарии — новый проект, подключение уже начатого, перенос на другую
машину, передача людям — см. [usage-scenarios.md](usage-scenarios.md). Этот файл
остаётся справочником по установке, профилям и возможностям.

---

## Installation

### Требования
- Git, curl
- **Node.js >= 18** — опционально: нужен части MCP-серверов, плагинов и `npx` (OpenCode v2 работает без Node)
- Python 3, pip3
- `gh` (GitHub CLI) — аутентифицирован

**Установка Node.js:**
```bash
# Через NodeSource (рекомендуется)
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo bash
sudo apt install -y nodejs

# Или через nvm
curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.4/install.sh | bash
source ~/.bashrc
nvm install 22
```

### Linux / WSL
```bash
# Способ 1 — через clone
gh repo clone YOUR_ORG/opencode-config-template ~/.local/share/opencode/opencode-synced/repo
bash ~/.local/share/opencode/opencode-synced/repo/setup.sh

# Способ 2 — curl с токеном
curl -fsSL -H "Authorization: token $(gh auth token)" \
  https://raw.githubusercontent.com/YOUR_ORG/opencode-config-template/main/setup.sh | bash

# Способ 3 — из уже склонированного репозитория
cd /path/to/opencode-config-template && bash setup.sh
```

### macOS (Apple Silicon)

```bash
xcode-select --install
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install git gh jq fzf ripgrep
gh auth login
gh repo clone YOUR_ORG/opencode-config-template ~/opencode-config-template
cd ~/opencode-config-template
bash setup.sh --dry-run
bash setup.sh
```

`setup.sh` определяет `Darwin`/`arm64`, ставит кроссплатформенные пакеты,
OpenTofu через brew и `kubectl` для `darwin/arm64`; Linux-only пакеты
пропускаются. Desktop ставится отдельно: `brew install --cask opencode-desktop`.
Подробности, ограничения и диагностика — [macos.md](macos.md).

После установки:
```bash
source ~/.zshrc  # или ~/.bashrc — setup.sh выбирает rc по текущему shell
opencode_sync pull
```

**WSL**: скрипт определяет WSL и его версию автоматически. Env-переменные,
PATH, SSH-agent и алиасы прописываются в rc-файл текущего shell
(`~/.zshrc` для zsh, `~/.bashrc` для bash).

OpenCode Desktop на Windows может подключаться к WSL напрямую:
**Settings → Servers → Add WSL server**. Desktop запускает сервер
неинтерактивно и не читает shell-rc, поэтому профили `ocp` в нём не
применяются — используйте проектный `opencode.jsonc`. Подробности, требования
и диагностика — [wsl-desktop.md](wsl-desktop.md).

---

## Directory Structure

```
~/.config/opencode/                       # Runtime default profile
├── opencode.json                         # Main config (плагины, MCP, агенты)
├── AGENTS.md                             # Profile inventory + rules
├── instructions/                         # Модульные инструкции
└── skills/                               # Канонические скиллы (общие для профилей)

~/.config/opencode-<profile>/             # Runtime именного профиля
├── opencode.json
├── AGENTS.md
├── prompts/personas/
└── instructions/

~/.local/share/opencode/opencode-synced/repo/   # Git sync repo
├── config/
├── profiles/{dev,infra,net,sec,ot,mgnt}/
├── docs/
```

---

## Profiles

Канонический набор: `default`, `dev`, `infra`, `net`, `sec`, `ot`, `mgnt`, `design`.
Все профили работают на `anthropic/claude-sonnet-4-5` (main и small).

### 1. default (`oc`) — Базовый

| Аспект | Детали |
|--------|--------|
| MCP | — (MCP живут в именных профилях) |
| Плагины | synced, dcp, gemini-auth, handoff, usage-monitor, supermemory |
| Default agent | build |
| Permissions | bash=ask, edit=ask |
| Назначение | общие задачи, текст, планирование, быстрые правки без MCP |

### 2. dev (`oc-dev`) — Мультиязычная разработка

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | feature-planner, code-architect, senior-{python,js-ts,php,cpp,java,go,rust,nextjs}, appsec-auditor, security-tool-developer, code-reviewer, platform-engineer |
| Default agent | build |
| Инструкции | 12 модульных файлов по языкам/доменам |
| Назначение | архитектура → TDD → реализация → ревью на любом стеке |

### 3. infra (`oc-infra`) — Инфраструктура и эксплуатация

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | infra-engineer, sre, mlops-engineer, gitops-engineer, security-auditor, devops-reviewer |
| Default agent | infra-engineer |
| Правило | перед любыми изменениями — dry-run / --check |
| Назначение | IaC, Proxmox, Kubernetes, GitOps, MLOps, инциденты |

### 4. net (`oc-net`) — Сети

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | network-engineer, network-security, bgp-ospf-analyst, packet-analyst |
| Default agent | network-engineer |
| Правило | read-only first; изменения — только после backup и подтверждения |
| Назначение | MikroTik/pfSense/OpenWrt/UniFi, VLAN, маршрутизация, firewall, VPN, pcap |

### 5. sec (`oc-sec`) — Безопасность

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | ctf-reverse-engineer, ctf-pwner, ctf-web-hacker, pentester, appsec-auditor, threat-intel |
| Default agent | pentester |
| Назначение | CTF, pentest, forensics, reverse engineering |

### 6. ot (`oc-ot`) — АСУ ТП / ICS

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | ot-protocol-analyst, ot-incident-responder, ot-network-designer, ot-recon, ot-segmentation-reviewer, ot-vuln-researcher |
| Default agent | ot-protocol-analyst |
| Правило | активные действия — только через `scripts/ot-guard.sh` |
| Назначение | пассивный аудит, сегментация, pcap, КИИ/ФСТЭК |

### 7. mgnt (`oc-mgnt`) — Management

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | prd-writer, incident-commander, data-analyst |
| Default agent | prd-writer |
| Назначение | PRD, инциденты, аналитика |

### 8. design (`oc-design`) — UI/UX

| Аспект | Детали |
|--------|--------|
| MCP | см. [матрицу](profiles-agents-matrix.md) |
| Агенты | ui-designer, visual-qa |
| Default agent | ui-designer |
| Правило | визуальная приёмка — только `@visual-qa`, read-only |
| Назначение | арт-дирекшн, дизайн-система, вёрстка, скриншот-приёмка |

## Серверы по профилям (web/Desktop)

`ocp` умеет поднимать `opencode serve` в выбранном профиле. Сервер сам читает
`OPENCODE_CONFIG`, поэтому профиль применяется без `--standalone`:

```bash
ocp serve infra              # один сервер, в фоне
ocp serve -f infra           # на переднем плане (Ctrl+C — стоп)
ocp serve --multi dev,infra  # несколько профилей одновременно
ocp status                   # URL, пароль, PID, лог
ocp access                   # ссылки сопряжения + пароли для всех серверов
ocp stop all
```

Без аргументов `ocp` открывает fzf-меню режимов:

| Режим | Что делает |
|-------|-----------|
| `tui` | TUI в профиле (`opencode --standalone`) |
| `serve` | один сервер профиля для web/Desktop |
| `multi` | несколько серверов с разными профилями сразу (TAB — отметить, Enter — запустить) |
| `switch` | сменить профиль работающего сервера на лету |
| `status` | запущенные серверы, URL и пароли |
| `access` | ссылки сопряжения и пароли для всех серверов (web/Desktop) |
| `stop` | остановить сервер(ы) |

Порты по умолчанию (занятый сдвигается вверх):

| default | dev | infra | net | sec | ot | mgnt | design |
|---------|-----|-------|-----|-----|----|------|--------|
| 4100 | 4101 | 4102 | 4103 | 4104 | 4105 | 4106 | 4107 |

Подключение:

- **web** — открыть `http://127.0.0.1:<port>`, пользователь `opencode` + пароль
  из `ocp status`;
- **Desktop** — Settings → Servers → Add server → URL и пароль;
- **CLI** — `OPENCODE_PASSWORD=<пароль> opencode --server http://127.0.0.1:<port>`.

**Ссылка сопряжения.** При запуске сервера (и в `ocp access`) печатается
одноразовая ссылка вида
`http://127.0.0.1:<port>/auth/connect/<code>` — действует 5 минут. Она
предназначена для Desktop/приложения: GET возвращает JSON-токен, а не
HTML-страницу, поэтому в браузере выглядит как JSON или 401 (если ссылка уже
использована/просрочена). Для web открывайте URL сервера и входите по паролю.
Новая ссылка: `ocp access <profile|port>`, пароль для API — из `ocp status`.

**Преднастройка web/Desktop на несколько серверов.** Порты и пароли стабильны:
порт профиля фиксирован (таблица выше), пароль генерируется один раз и
переиспользуется после рестарта. Поэтому каждый сервер достаточно добавить в
Desktop один раз (Settings → Servers → Add server → URL + пароль), а в web —
сохранить закладки. `ocp access` собирает готовый список всех запущенных
серверов (URL, пользователь, пароль, pairing-ссылка) и сохраняет его в
`${XDG_STATE_HOME:-~/.local/state}/opencode/serve/access.txt` (права 600).

**Смена профиля на лету.** `ocp switch <profile>` (или режим `switch` в меню)
не перезапускает сервер: `OPENCODE_CONFIG` указывает на симлинк
`$XDG_STATE_HOME/opencode/serve/active-<port>.json`, скрипт переключает симлинк
и вызывает `opencode reload --server`. Сессии сохраняются, MCP и агенты
догружаются несколько секунд.

**Сборка без web UI.** В dev-сборках OpenCode (например,
`v0.0.0-dev-*`) web UI может отсутствовать: `/` отдаёт 404, а `/api/*`
работает. В этом случае серверы для браузера запускайте стабильной сборкой,
не меняя CLI/Desktop:

```bash
OCP_SERVE_BIN=~/.opencode/bin/opencode-2.3.2.bak ocp serve dev
ocp status
```

`OCP_SERVE_BIN` также используется для `ocp switch` (reload) и pairing-запросов.
Если переменная не задана, берётся `opencode` из `PATH`. Чтобы не указывать её
каждый раз, создайте локальный `~/.config/opencode/ocp.conf`:

```bash
OCP_SERVE_BIN="$HOME/.opencode/bin/opencode-2.3.2.bak"
```

Файл читается при каждом запуске `ocp` и не синкается.

Состояние (`<port>.state`, `<port>.log`) хранится в
`${XDG_STATE_HOME:-~/.local/state}/opencode/serve` с правами 700/600. Пароль
генерируется один раз на порт и переиспользуется, чтобы Desktop/web
переподключались после рестарта; `OPENCODE_PASSWORD` в окружении имеет
приоритет.

Сессии по умолчанию общие для всех серверов (одна БД). Это удобно для
последовательной работы, но при одновременном выполнении задач в разных
профилях возможны гонки: OpenCode не рассчитан на несколько независимых
серверов-писателей на одной SQLite. Для параллельной работы задайте отдельную
БД на профиль:

```bash
OPENCODE_DB=~/.local/share/opencode/profiles/infra.db ocp serve infra
```

Архитектура оркестратора с маршрутизацией задач, изоляцией профилей и
вариантами общей/раздельных БД — [architecture-profile-server-orchestration.md](architecture-profile-server-orchestration.md).

## Проект с несколькими профилями

Если проекту нужны роли из двух профилей (например, `dev` и `infra`), не
переключайтесь между ними посреди задачи: выберите базовый профиль и добавьте
недостающие MCP-серверы и агентов в `<project>/opencode.jsonc`.

```bash
oc-project-init.py --profiles dev,infra
ocp dev
```

Слияние, ограничения и схемы переключения — [multi-profile-projects.md](multi-profile-projects.md).

---

## Environment Variables

### Платформенные (устанавливаются автоматически)

| Переменная | Назначение |
|-----------|-----------|
| `OPENCODE_CONFIG` | путь к конфигу профиля; выставляется `ocp` и алиасами `oc-*` |
| `OPENCODE_PROFILE` | имя профиля для заголовка окна TUI (профиль, затем `OC` и сессия); выставляется `ocp`; нужна сборка OpenCode с поддержкой профиля в заголовке |
| `OPENCODE_PASSWORD` | фиксированный пароль для `opencode serve` (опционально) |
| `OPENCODE_CLIENT` | тип клиента; Desktop выставляет `desktop` для WSL-сервера |

Переменные v1 `OPENCODE_PLATFORM`, `OPENCODE_HOME`, `OPENCODE_ALLOWED_DIRS`
устарели: OpenCode v2 определяет платформу сам, а каталоги задаются профилем
или проектом. `setup.sh` их больше не пишет.

### API-ключи (указать свои значения)

| Variable | Profiles | Purpose |
|----------|----------|---------|
| `GITLAB_WORK_API_URL` | dev, infra | Рабочий GitLab; по умолчанию `https://gitlab.example.com/api/v4`, в локальной сети — `https://gitlab.internal.example.com/api/v4` |
| `GITLAB_OFFICIAL_YANDEX_API_URL` | dev, infra | GitLab.com, аккаунт Yandex (опционально, по умолчанию `https://gitlab.com/api/v4`) |
| `DATABASE_URL` | dev, infra, mgnt | Postgres MCP connection string |
| `PROXMOX_TOKEN_VALUE` | infra, ot | Proxmox API token |
| `BRAVE_API_KEY` | dev, ot | brave-search (по умолчанию `disabled: true`) |

Shodan MCP в конфигурации не подключён — `SHODAN_API_KEY` не требуется.

GitLab MCP работает с двумя активными инстансами (`gitlab-work`, `gitlab-official-yandex`) плюс `gitlab-personal` (disabled).
Токены **не задаются через env** — они лежат в Vault
(`instance central`, `http://127.0.0.1:8204`, проект `YOUR_PROJECT`) и подставляются лаунчером
`gitlab-mcp-vault` только в окружение MCP-процесса:

| Сервер | Vault-секрет | Состояние |
|---|---|---|
| `gitlab-work` | `gitlab.example.com PAT` | включён, API 200 |
| `gitlab-official-yandex` | `gitlab official yandex pat` | включён, API 200 |
| `gitlab-personal` | `gitlab personal pat` | `disabled: true` (локальный GitLab в podman, позже) |

Для gitlab.com достаточно одного аккаунта (`yandex`), у которого есть доступ к нужным
проектам; `gitlab-work` остаётся отдельно для `gitlab.example.com`. Итог — два сервера:
`gitlab-official-yandex` + `gitlab-work`; `gitlab-personal` зарезервирован под локальный GitLab в podman и выключен.

GitHub MCP (только профиль `dev`) использует `github-mcp-vault`; PAT
(`github YOUR_ORG pat`) лежит в Vault `central`. Проверка:
`github-mcp-vault --check` и `github-mcp-vault --check-api` (HTTP 200).

Если в логе `MCP server process exited with code 2 ... 8201 ... connection refused`,
значит wrapper взял Vault instance `personal` (8201) вместо `central` (8204).
Проверить: `agent-vault status central`, `ss -ltn | rg 8204`; wrappers должны
использовать `central` (`GITLAB_VAULT_INSTANCE`/`GITHUB_MCP_INSTANCE`).

Права ограничиваются scope PAT (`api`, либо `read_api` + `read_repository`).
Проверка наличия токена без его вывода: `gitlab-mcp-vault work --check`;
проверка валидности: `gitlab-mcp-vault work --check-api` (HTTP 200; 401 —
токен отозван или просрочен).
Для работы из локальной сети организации:

```bash
export GITLAB_WORK_API_URL="https://gitlab.internal.example.com/api/v4"
```

Лаунчер — bash-скрипт с `agent-vault` (Linux/WSL). На Windows native
используйте WSL: нативный контур не поддерживает Vault-обёртку.

GitHub MCP (`dev`) использует официальный сервер
`ghcr.io/github/github-mcp-server` через `github-mcp-vault`: PAT лежит в Vault
(`github YOUR_ORG pat`) и передаётся только в env MCP-процесса. Нужен
Docker/podman; проверка — `github-mcp-vault --check` и `--check-api`.

Добавить в `~/.zshrc`:
```bash
export GITLAB_WORK_API_URL="https://gitlab.internal.example.com/api/v4"  # опционально
export DATABASE_URL="postgresql://user:pass@host/db"
export PROXMOX_TOKEN_VALUE="xxx"
```

---

## Aliases

Все алиасы в `~/.zshrc` / `~/.bashrc`:

```zsh
oc                   # default profile
oc-dev               # dev profile
oc-infra             # infra profile
oc-net               # net profile
oc-sec               # sec profile
oc-ot                # ot profile
oc-mgnt              # mgnt profile
```

Алиасы запускают `opencode --standalone --continue`: в v2 конфигом владеет
фоновый сервис, и без приватного сервера профиль не применяется (подробнее —
`docs/config-migration.md`, раздел «Профили в v2»). `ocp` делает то же самое.

`--continue` продолжает последнюю сессию текущего проекта — при обычном запуске
новая сессия не создаётся. Так же ведёт себя `oc` (default); его подкоманды
(`oc session list`, `oc models`, `oc mcp` и т.п.) работают без изменений.
Новая сессия: `leader+n` в TUI. Продолжить конкретную: `oc-net -s <session-id>`.
Чистый `opencode` без алиаса по-прежнему начинает новую сессию.

---

## Custom Agents (Persona-based)

Каждый профиль имеет набор кастомных агентов. **Primary** — переключение через Tab
в начале сессии. **Subagent** — вызов через `@mention` в любом сообщении.

```zsh
# Примеры вызова subagent
@code-reviewer проверь последние изменения
@data-analyst покажи метрики за неделю
@security-auditor проверь Dockerfile на уязвимости
```

Полный список агентов — в `AGENTS.md` каждого профиля или в `docs/custom-agents.md`.

---

## MCP Servers

| MCP | Профили | Команда | Зависимости |
|-----|---------|---------|-------------|
| proxmox | infra, ot | `uvx proxmox-mcp-server` | PROXMOX_TOKEN_VALUE |
| ansible | infra | `ansible-mcp serve` | ansible-mcp (pip) |
| opentofu | infra | `npx @opentofu/opentofu-mcp-server` | Node.js |
| docker | dev, infra, net, sec, ot, mgnt | `npx mcp-docker-server` | Docker, Node.js |
| ssh | dev, infra, net, sec, ot, mgnt | `uvx --from slepp-ssh-mcp ssh-mcp` | Python/uv |
| postgres | dev, infra, mgnt | `npx @yawlabs/postgres-mcp` | DATABASE_URL |
| playwright | dev, mgnt, ot | `npx @playwright/mcp@latest --browser=firefox` | Firefox |
| filesystem | dev, net, ot | `npx @modelcontextprotocol/server-filesystem` | Node.js |
| duckduckgo | net, ot | `npx ddg-mcp-search` | — |
| github | dev | `github-mcp-vault` | Vault: `github YOUR_ORG pat`, Docker image |
| gitlab-work | dev, infra | `gitlab-mcp-vault work` | Vault: `gitlab.example.com PAT` |
| gitlab-official-yandex | dev, infra | `gitlab-mcp-vault yandex` | Vault: `gitlab official yandex pat` |
| brave-search | dev, ot (off) | `npx @modelcontextprotocol/server-brave-search` | BRAVE_API_KEY |

В `default` MCP нет.

---

## Plugins (v2-совместимые)

| Plugin | Функция | Профили |
|--------|---------|---------|
| opencode-synced | Синхронизация конфига с GitHub | default |
| @tarquinen/opencode-dcp | Dynamic Context Pruning (экономия токенов) | все |
| opencode-supermemory (`/server`) | Persistent memory между сессиями | все |
| opencode-handoff | Передача контекста в новую сессию | все |
| opencode-usage-monitor | Квоты и балансы провайдеров (OpenAI, Z.AI, DeepSeek, OpenCode Go) | все |
| opencode-gemini-auth | OAuth для Google/Gemini | default, dev, infra, net, mgnt |
| opencode-tui-usage | TUI-sidebar: cache, context, токены, стоимость, скорость | все (cli.json) |
| @opencode-cockpit/status | Нижняя строка TUI: git.diff, todo, diagnostics, статус сессии | все (cli.json) |
| profile-badge (local) | Бейдж `профиль·агент·N/M` (MCP connected/active) в футере | все (plugins/) |
| opencode-mcp-sets (local) | Per-session видимость MCP: `/mcp list/off/on/only/reset` | все (plugins/) |

> **Убрано (v1-only, в v2 не работают):** opencode-swarm, opencode-websearch-cited,
> opencode-vibeguard, @lyculs/opencode-firecrawl, opencode-notify (retired),
> opencode-worktree, opencode-antigravity-auth, opencode-pty (v2-энтрипоинт
> не загружается загрузчиком 2.1.4), opencode-morph-plugin, @plannotator/opencode,
> opencode-goal-plugin.
> Уведомления в v2 — нативные (`cli.json` → `attention.*`).

Правила установки, встроенные плагины, каталог экосистемы и API V2 — в
[docs/plugins-ecosystem.md](plugins-ecosystem.md).

---

## TUI

Настройки TUI — глобальный `~/.config/opencode/cli.json` (синхронизируется через
`extraConfigPaths`). Он не зависит от профиля: профиль меняет агента и MCP, но не TUI.

- **Sidebar**: `opencode-tui-usage` — Cache, Session, Model, Speed, Agents;
  панель снизу, без рамки и без оценочного context breakdown. Секция `Context`
  у плагина отключена (`display.sections.context: false`): Context рисует нативная
  секция v2.3.0, чтобы не было дубля. `Usage` (баланс провайдера) и
  `Usage (v2.6.0)` (токены/стоимость сессии) — разные данные.
- **Нижняя строка**: `@opencode-cockpit/status` — `git.diff`, `todo`, `diagnostics`,
  статус сессии; diagnostics показывает нездоровые MCP/LSP.
- **Бейдж профиля**: локальный плагин `config/plugins/profile-badge/tui.tsx` —
  `infra·infra-engineer·6/6` в `prompt.footer.status` (MCP — connected/active,
  disabled-серверы не считаются).
- **Токены за ход**: `debug.turn_tokens: true`.
- **Diff**: `diffs.source: turn`, `diffs.tree: true`.
- **Keybinds**: `<leader>v` — MCP, `<leader>d` — diff, `<leader>h` — thinking,
  `<leader>p` — плагины, `<leader>o` — usage.
- **Квоты**: `~/.config/opencode/usage-monitor.json` (v2, DeepSeek; файл
  синхронизируется). Панель квот включена во всех профилях.

После изменения `cli.json` или серверных плагинов перезапусти TUI и, при необходимости,
`opencode service restart`.

Ручная проверка всех пунктов — `docs/tui-smoke-test.md` (чек-лист по профилям,
диагностика и откат).

---

## Skills

Все профили используют единый каталог `~/.config/opencode/skills/` (`skills.paths`),
allowlist скиллов задаётся правилами `skill` в `permissions` каждого профиля. Всего **103** скилла
в `config/skills/`; в контекст профиля попадают только разрешённые (15–46).

Набор **caveman** (8 скиллов):
- `caveman` — ultra-compressed режим (экономия ~75% токенов)
- `caveman-commit` — короткие коммиты
- `caveman-review` — краткие ревью
- `caveman-compress` / `compress` — сжатие файлов памяти
- `caveman-stats` — статистика токенов
- `caveman-help` — шпаргалка
- `cavecrew` — делегирование подзадачам

Добавление скилла: положить каталог в `config/skills/<name>/` и добавить имя
в allowlist профилей — см. [skill-management.md](skill-management.md).

---

## Context management

Контекст ограничен, поэтому конфигурация использует четыре слоя: native
compaction, DCP, lazy references и ledger. Полная схема, пороги и
troubleshooting — [docs/context-management.md](context-management.md).

**Ledger** — `~/.config/opencode/context/` (подключён как reference `context`):

| Файл | Что внутри | Синкается |
|------|-----------|-----------|
| `INDEX.md` | точка входа: что читать и когда | да |
| `current.md` | активная задача: objective/constraints/decisions/files/next step | нет |
| `decisions.md` | долговечные решения, одна строка на решение | да |
| `current.template.md` | шаблон новой задачи | да |
| `playbooks/` | длинные how-to, вынесенные из `AGENTS.md` | да |
| `archive/` | завершённые и приостановленные задачи | нет |

Порядок чтения на старте задачи — `INDEX.md` → `current.md` → только те
playbook/archive, на которые указывает индекс. `docs/` репозитория подключён
вторым reference (`docs`), поэтому открывайте нужную страницу, а не каталог.

**Команды в сессии:**

- `/dcp` — состояние DCP: применённые стратегии и текущее потребление контекста.
- `/dcp-compress` — принудительное сжатие, если сессия разрослась до порога.
- `/compact` — ручная компакция истории (то же, что делает `compaction.auto`).

**Настройки.** `compaction` (`auto: true`, `keep.tokens: 20000`, `buffer: 24000`),
`references` и абсолютный путь к `instructions/context-protocol.md` прописаны
явно в default и во всех шести профилях — профиль не наследует глобальные ключи.

**DCP.** `~/.config/opencode/dcp.jsonc`: `turnProtection 4`, `compress
80000/140000`, `purgeErrors 3`, `allowSubAgents: true`. Пороги выбраны под окно
активной модели (262 144) и не превышают 75 % окна. State плагина —
`~/.local/share/opencode/storage/plugin/dcp/` (~18 MB); сам он не чистится,
удалять только при закрытых сессиях.

**SuperMemory.** `captureEveryNTurns: 0` (без авто-захвата), `recallMode: "direct"`.
Recall — только по теме текущей задачи, не весь store.

---

## Sync Mechanism (opencode-synced)

Работает в режиме LOCAL → REMOTE:

1. Изменения вносятся в runtime config: `~/.config/opencode/`
2. opencode-synced копирует их в локальный git-репозиторий
3. Sync создаёт коммит и пушит в GitHub

Для профилей (`opencode-dev`, `opencode-infra` и т.д.) — изменения вносятся
в `~/.config/opencode-{name}/`, затем копируются в `repo/profiles/{name}/` и коммитятся
вручную через `git commit` в репо.

---

## Security

- **VibeGuard** удалён (v1-only, не работает в V2); ключи — только через `{env:VAR}` или Vault
- **bash/edit=ask** — все профили с подтверждением
- **infra** — обязательный dry-run / --check перед изменениями
- **net** — read-only first, изменения только после backup и подтверждения
- API-ключи только через `{env:VAR}` в конфигах, реальные значения в `~/.zshrc`
- **Linux**: `sudo -n` (без промпта); при запросе пароля — `sudo -v` в терминале пользователя, никогда `sudo -S`
