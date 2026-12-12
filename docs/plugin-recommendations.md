# Плагины OpenCode: аудит, рекомендации и перспективы

Дата: 2026-11-22  
Статус: рекомендации; ничего из списка кандидатов не установлено.

## 1. Текущий стек

### Серверные и локальные плагины

| Плагин | Роль |
|---|---|
| `opencode-synced` | синхронизация конфига с GitHub |
| `@tarquinen/opencode-dcp` | Dynamic Context Pruning |
| `opencode-supermemory` | persistent memory между сессиями |
| `opencode-gemini-auth` | OAuth для Google/Gemini |
| `opencode-handoff` | передача контекста в новую сессию |
| `opencode-usage-monitor` | квоты/балансы провайдеров |
| `gigachat` (local) | GigaChat provider: Vault или `GIGACHAT_AUTH_KEY` |
| `opencode-mcp-sets` (local) | `/mcp list/off/on/only/reset` |

### TUI

| Плагин | Роль |
|---|---|
| `opencode-tui-usage` | cache/context/tokens/cost/speed/agents |
| `@opencode-cockpit/status` | git.diff, todo, diagnostics, session.status |
| `profile-badge` (local) | профиль · агент · MCP N/M |
| `folder-switcher` (local) | `/cd` / `/folder` — смена каталога сессии |
| `keymap-cheatsheet` (local) | подсказка по keybind’ам |

### Скиллы

- `graphify` — папка/репозиторий → knowledge graph.
- `design-toolkit` — арт-дирекшн, дизайн-система, вёрстка, скриншот-приёмка.
- Встроенные/профильные скиллы (CTF, ESP-IDF, network, security и др.).

### MCP

- GitHub (dev), GitLab `yandex` + `work`, `gitlab-personal` disabled.
- Docker, DuckDuckGo, Postgres, SSH, Playwright.
- В design: chrome-devtools, shadcn, mermaid, figma/magic/unsplash (часть off).

## 2. Главный вывод

Конфигурация уже насыщена. Основная проблема — **startup-таймауты MCP** при большом числе серверов и каталогов, а не нехватка плагинов. Новые плагины добавлять точечно, по одному, с фиксацией версии и проверкой в отдельном профиле.

## 3. Кандидаты

### 3.1 Quick wins (низкий риск)

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-plugin-updates` | уведомления об обновлениях плагинов | полезно при текущем ручном `plugin update` |
| `opencode-lazy-loader` | ленивая загрузка тяжёлых плагинов/скиллов | может ускорить старт; проверить V2 |
| `opencode-command-hooks` | хуки до/после команд | автоматизация, но следить за рекурсией |
| `opencode-auto-resume` | авто-продолжение после обрыва/лимита | риск зацикливания; включать осознанно |

### 3.2 Провайдеры и устойчивость

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-models-discovery` | авто-обнаружение моделей провайдеров | полезно при многих provider’ах |
| `@smart-coders-hq/opencode-model-fallback` | fallback на другую модель/провайдера | снижает простой при 429/5xx |
| `opencode-claude-auth` | auth для Claude | только если используется Claude |
| `opencode-google-antigravity-auth` | auth для Antigravity | только под этот сервис |

### 3.3 Автоматизация и сессии

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-scheduler` | запуск промптов/задач по расписанию | осторожно с автономными действиями |
| `opencode-atuin-history` | контекст из shell-истории | приватность истории |
| `@sven1103/opencode-worktree-workflow` | git worktree workflow | удобно для параллельных веток |
| `opencode-conductor` | оркестрация субагентов | сложность; пилотировать отдельно |
| `opencode-telegram`, `opencode-telegram-session-control` | удалённое управление сессией | безопасность токена/чата |

### 3.4 Наблюдаемость

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-otel` | OTLP-логи/трейсы | может отправлять промпты; opt-in |
| `@langfuse/opencode-observability-plugin` | LLM observability в Langfuse | облако/приватность |
| `@langchain/langsmith-opencode` | трейсы в LangSmith | облако/приватность |
| `@2digits/opencode-plugin` | продуктовая аналитика (PostHog) | только при явной необходимости |

### 3.5 Память и RAG

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-mem` | локальная векторная память (Turso/libSQL) | альтернатива/дополнение supermemory |
| `opencode-rag-plugin` | локальный RAG по документам | нужен корпус и индексация |
| `@cortexkit/opencode-magic-context` | управление контекстом | может дублировать DCP |
| `@openviking/opencode-plugin` | память/контекст | оценить в пилоте |

### 3.6 TUI

| Плагин | Что даёт | Замечания |
|---|---|---|
| `opencode-subagent-statusline-v2` | счётчики субагентов | peer-риск `@opentui/solid <0.6` |
| `@opencode-cockpit/status` (расширение) | больше сегментов статуса | уже установлен базовый вариант |

## 4. Чего не добавлять

- **V1-only:** `openrtk`, `opencode-statusline` 2.0.4, старый `opencode-worktree`, `opencode-notify` (retired).
- **Дубли TUI-статистики:** `opencode-visual-cache`, `oc-metricboard`, `@mynameistito/opencode-usage-limits`, `opencode-ai-usage`.
- **Тяжёлые context/RAG-плагины без реальной необходимости:** DCP + ledger + references уже закрывают базовый сценарий.
- **Плагины с нативными зависимостями/peer-конфликтами** без теста в отдельном профиле.
- **Новые MCP-серверы** до стабилизации startup-таймаутов.

## 5. Дорожная карта

1. **Стабилизация (сейчас):**
   - обновить `opencode-tui-usage`;
   - сократить/оптимизировать MCP (GitLab уже `yandex` + `work`);
   - увеличить timeout запуска MCP, если поддерживается;
   - проверить/почистить DCP state;
   - restart TUI/профилей, `opencode plugin check`.
2. **Quick wins:** `opencode-plugin-updates`, `opencode-lazy-loader`, `opencode-command-hooks`, `opencode-auto-resume`.
3. **Провайдеры:** `opencode-models-discovery`, `model-fallback`, auth под используемые сервисы.
4. **Пилот в отдельном профиле:** scheduler, atuin-history, worktree, conductor, telegram.
5. **Перспектива:** observability (OTel/Langfuse), RAG/vector memory, multi-agent orchestration.

## 6. Как проверять кандидата

```bash
opencode plugin add <package>@<version>
opencode plugin check
opencode plugin list
# restart TUI/profile
rg 'PluginModule.LoadError|plugin.*failed' ~/.local/share/opencode/log/opencode.log
```

Правила:

- фиксировать версию, не использовать `latest`;
- тестировать в отдельном профиле;
- проверять V2-entrypoint (`./v2`) и peer-зависимости;
- не хранить секреты в `opencode.json` — только env/Vault;
- иметь план отката: backup конфига + `opencode plugin remove`.

## 7. Перспективы

- **V2 API:** многие плагины V1 ломаются; проверять `PluginModule.LoadError` и наличие `./v2`.
- **MCP:** старт каждого сервера стоит времени/памяти; fewer servers + remote MCP предпочтительнее.
- **Контекст:** DCP + ledger + references достаточно; RAG/vector memory — только при больших корпусах.
- **Мультиагентность:** conductor/telegram дают эффект, но требуют изоляции и контроля стоимости.
- **Наблюдаемость:** OTel/Langfuse полезны, но требуют решения о приватности промптов.
