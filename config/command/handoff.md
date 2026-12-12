---
description: Сформировать handoff и передать контекст в новую сессию
agent: build
---

Сформируй документ передачи контекста для текущего проекта.

1. Запусти:
   `python3 ~/.local/bin/oc-handoff.py --session-id "$OPENCODE_SESSION_ID"`
   Если скрипта нет:
   `python3 ~/.local/share/opencode/opencode-synced/repo/scripts/oc-handoff.py --session-id "$OPENCODE_SESSION_ID"`
2. Покажи путь к созданному файлу в `docs/handoffs/` и промпт для новой сессии.
3. Проверь, что в handoff попали: текущая веха, следующий шаг, ограничения,
   состояние git и список документов для чтения.
4. Если handoff выглядит полным — вызови `handoff_session` с этим промптом и файлами:
   - `AGENT_CONTEXT.md`
   - `docs/ROADMAP.md`
   - `docs/SESSION_INDEX.md`
   - созданный файл `docs/handoffs/...md`
5. Не удаляй старую сессию и не переписывай историю. Если handoff неполный,
   сначала обнови `AGENT_CONTEXT.md` и повтори.
