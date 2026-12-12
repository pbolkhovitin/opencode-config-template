---
description: Аудит сессий и документации проекта по базовой схеме
agent: build
---

Проведи аудит текущего проекта по базовой схеме сессий.

1. Запусти автоматическую проверку:
   `python3 ~/.local/bin/oc-session-check.py --write-report`
   Если скрипта нет:
   `python3 ~/.local/share/opencode/opencode-synced/repo/scripts/oc-session-check.py --write-report`
2. Покажи findings из вывода и из `docs/SESSION_AUDIT.md`.

Дополнительно проверь и выведи таблицу:

1. **Контракт документов:** `AGENT_CONTEXT.md`, `docs/ROADMAP.md`,
   `docs/SESSION_INDEX.md`, `docs/SESSION_PLAYBOOK.md` — есть/нет, когда обновлялись.
2. **Активные сессии:** типы HUB/WORK/SUB/OPS/ARCHIVE, лимиты
   (1 HUB, ≤ 3 активных WORK), у каждой ли одна цель и понятное имя.
3. **Индекс:** все активные сессии зарегистрированы, нет дублей и fork-копий.
4. **Состояние:** в `AGENT_CONTEXT.md` есть цель, критерий приёмки, следующий шаг.
5. **Риски:** сессии старше 14 дней, > 40 ходов, > 2 сжатий, смешение областей,
   устаревший `AGENT_CONTEXT.md` относительно последнего коммита кода.

Для каждой проблемы предложи конкретное действие: закрыть, заархивировать,
объединить, завести строку в ROADMAP или обновить документ. Ничего не меняй
без подтверждения, кроме `oc-session-check.py --write-report` и добавления
недостающих файлов через `oc-session-init.py --apply`.

В конце предложи установить pre-commit проверку:
`python3 ~/.local/bin/oc-session-check.py --install-pre-commit`.
