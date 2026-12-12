---
description: Инициализировать контракт сессий проекта (AGENT_CONTEXT, ROADMAP, SESSION_INDEX, SESSION_PLAYBOOK)
agent: build
---

Инициализируй базовую схему сессий в текущем проекте.

1. Определи корень: `git rev-parse --show-toplevel` или текущий каталог.
2. Запусти:
   `python3 ~/.local/bin/oc-session-init.py --apply`
   Если скрипта нет:
   `python3 ~/.local/share/opencode/opencode-synced/repo/scripts/oc-session-init.py --apply`
3. Покажи отчёт: какие файлы созданы, какие уже были.
4. Если проект существующий — ничего не перезаписывай. Проверь `AGENT_CONTEXT.md`,
   `docs/ROADMAP.md`, `docs/SESSION_INDEX.md` и добавь только недостающие разделы/строки.
5. Зарегистрируй текущую сессию в `docs/SESSION_INDEX.md` (тип, область, цель,
   статус, дата, `$OPENCODE_SESSION_ID`).
6. Напомни правило: одна сессия — одна веха; новая тема сначала в ROADMAP.

Не удаляй старые сессии и не переименовывай каталоги без явной просьбы.
