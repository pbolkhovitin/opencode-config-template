# Сессии проекта: базовая схема

Единая модель работы с любым проектом под OpenCode. Загружается во всех профилях
как `config/instructions/project-sessions.md`; полная версия —
`config/templates/project-sessions/SESSION_PLAYBOOK.md`.

## Принцип

Сессия — расходуемый рабочий контур. Источник истины: `git` →
`AGENT_CONTEXT.md` → `docs/` → `docs/ROADMAP.md`. Если знание есть только в
истории диалога, это дефект документации.

## Контракт проекта

| Файл | Роль |
| --- | --- |
| `AGENT_CONTEXT.md` | текущее состояние, ограничения, следующий шаг |
| `docs/ROADMAP.md` | очередь вех и приоритеты |
| `docs/SESSION_INDEX.md` | реестр сессий (тип, область, цель, статус) |
| `docs/SESSION_PLAYBOOK.md` | полные правила сессий в проекте |

## Автоматический запуск

При первом ходе в проекте агент:

1. определяет корень (`git rev-parse --show-toplevel` или `cwd`);
2. запускает `oc-session-init.py --apply`;
3. создаёт только недостающие файлы (существующие не перезаписывает);
4. регистрирует текущую сессию в `docs/SESSION_INDEX.md`.

`ocp` также выполняет идемпотентный `oc-session-init.py --apply` перед
запуском TUI (отключается `OC_SESSION_INIT=0`). Для ручного запуска —
`/sessions-init`; аудит — `/sessions-audit`; передача контекста —
`/handoff`.

Скрипты:

```bash
oc-session-init.py --apply          # создать недостающее
oc-session-init.py --check          # rc=1, если чего-то не хватает
oc-session-init.py --root PATH      # явный корень
oc-session-init.py --force          # перезаписать шаблонами (опасно)

oc-handoff.py                       # docs/handoffs/<дата>-<тема>.md + промпт
oc-handoff.py --print               # только показать, не писать

oc-session-check.py                 # контракт, лимиты, устаревание контекста
oc-session-check.py --write-report  # docs/SESSION_AUDIT.md
oc-session-check.py --install-pre-commit
oc-session-check.py --strict        # rc=1 при ошибках
```

Плагины:

| Плагин | Что делает |
| --- | --- |
| `session-budget` | добавляет в контекст предупреждение при > 40 ходах, > 14 днях, > 2 compaction |
| `session-ledger` | добавляет новую корневую сессию в `docs/SESSION_INDEX.md` и помечает архив |
| `permission-guard` | поднимает `allow` до `ask` для скрытых sudo/критических команд и разрушающих MCP-инструментов |

`session-ledger` работает только в проектах, где уже есть
`docs/SESSION_INDEX.md` и `docs/SESSION_PLAYBOOK.md`; существующие строки не
перезаписываются. `session-budget` ничего не меняет в проекте.

## Типы сессий и лимиты

`HUB`, `WORK`, `SUB`, `OPS`, `ARCHIVE`. Лимиты: 1 HUB, ≤ 3 активных WORK.
Нейминг: `<ТИП> · <область> — <цель> [· <месяц/год>]`.

Пороги для закрытия: веха принята; смена проекта/типа работы; > 40 ходов;
> 400 сообщений; > 14 дней; > 2 несвязанных областей; > 2 сжатий контекста.

## Подтверждения действий

| Профиль | Поведение |
| --- | --- |
| все, кроме `ot` | автоподтверждение; `ask` только для sudo и критических команд |
| `ot` | `ask` для shell, edit, external_directory; read-only разрешён |
| проект | может ужесточить политику через `permissions` с `ask` |

Критический список: `sudo`/`su`/`doas`/`pkexec`; `rm -rf` и рекурсивное
удаление; `dd`/`mkfs`/`wipefs`/`fdisk`/`parted`/`nvme format`/
`blkdiscard`/`shred`/`cryptsetup`; `shutdown`/`reboot`/`poweroff`;
`git push --force`, `git reset --hard`, `git clean -f`, `git branch -D`;
`docker/podman system prune`, удаление томов/контейнеров; `qm/pct destroy`,
`zfs destroy`, `terraform/tofu destroy`.

Проект может потребовать подтверждение всех действий:

```jsonc
{
  "permissions": [
    { "action": "*", "resource": "*", "effect": "ask" },
    { "action": "read", "resource": "*", "effect": "allow" },
    { "action": "glob", "resource": "*", "effect": "allow" },
    { "action": "grep", "resource": "*", "effect": "allow" }
  ]
}
```

Проектные правила добавляются после глобальных, последнее совпадение побеждает.
Проверка: `opencode debug agents`.

## Реализованная автоматизация

- **Бюджет сессии** — плагин `session-budget` напоминает о порогах в контексте
  запроса; пороги: > 40 ходов, > 14 дней, > 2 compaction (критично: > 60,
  > 21 дня, > 3).
- **Реестр сессий** — плагин `session-ledger` добавляет корневые сессии в
  `docs/SESSION_INDEX.md` и помечает архив; SUB-сессии не засоряют индекс.
- **Handoff** — `/handoff` и `oc-handoff.py` собирают `docs/handoffs/*.md`:
  цель, следующий шаг, git-состояние, контракт документов и готовый промпт.
- **Аудит** — `/sessions-audit` и `oc-session-check.py` проверяют контракт,
  дубли, лимиты HUB/WORK и устаревание `AGENT_CONTEXT.md`; отчёт пишется в
  `docs/SESSION_AUDIT.md`.
- **Pre-commit** — `oc-session-check.py --install-pre-commit` ставит
  идемпотентный hook с маркером; чужой hook не перезаписывается без `--force`.
- **Пресеты политики** — `oc-project-init.py --policy standard|strict`
  добавляет проектные `ask`/`deny` правила.
- **Защита от обхода** — плагин `permission-guard` ловит sudo и критические
  команды внутри составных shell-строк и разрушающие MCP-инструменты.

## Ограничения

- `ask` — не sandbox: пользователь может подтвердить опасное действие.
  Для чувствительных проектов используйте `strict` и `deny`.
- Pattern matching не заменяет анализ shell; обёртки и скрипты — зона
  `permission-guard` и человеческого контроля.
- Автоматический ledger пишет только новые строки; закрытие сессии и статусы
  остаются ручными, чтобы не переписывать историю.
- В `ot` подтверждения — часть протокола безопасности; не отключать их
  проектной настройкой без согласования.

Подробности политики — `docs/permissions.md`.
