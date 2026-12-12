# Подтверждения действий и permissions

Политика подтверждений для всех профилей и проектов. Базовая настройка —
`permissions` в OpenCode V2; проект может ужесточить её, но не ослабить
критические правила.

## Политика по умолчанию

| Область | Поведение |
| --- | --- |
| все профили, кроме `ot` | обычные действия `allow`; `ask` только для sudo и критических команд |
| `ot` | `ask` для `shell`, `edit`, `external_directory`; read/glob/grep/web разрешены |
| проект | может добавить `ask` или `deny`; проектные правила идут после глобальных и побеждают |
| секреты | `.env` и `.env.*` — `ask`; значения только через `agent-vault` |

Порядок правил: глобальные → проектные → правила агента. Побеждает последнее
совпадение. Поэтому агент не должен иметь `shell: allow`: это правило
добавляется последним и отменяет глобальные `ask` для sudo и критических
команд. Проверка: `opencode debug agents`.

## Критические команды

`sudo`, `su`, `doas`, `pkexec`; `rm -rf` и рекурсивное
удаление; `dd`, `mkfs*`, `wipefs`, `fdisk`, `sfdisk`,
`parted`, `nvme format`, `blkdiscard`, `shred`,
`cryptsetup`; `shutdown`, `reboot`, `poweroff`,
`halt`; `git push --force`, `git push -f`,
`git reset --hard`, `git clean -f`, `git branch -D`;
`docker/podman system prune`, удаление томов и контейнеров;
`qm/pct destroy`, `zfs destroy`,
`terraform/tofu destroy`.

## Plugin `permission-guard`

Правила `permissions` сравнивают строку команды целиком. Обёртки и
составные команды могут обойти префиксное правило. Плагин
`config/plugins/permission-guard` работает после обычных правил и
поднимает `allow` до `ask`, если:

- в любой части составной команды есть sudo/su/doas/pkexec, рекурсивное
  удаление, работа с диском, перезагрузка, force-push, destroy и т.п.;
- действие — MCP-инструмент с именем вида `<server>_<tool>`, где tool
  содержит `remove`, `delete`, `destroy`, `prune`, `drop`,
  `kill`, `stop`, `reboot`, `format`, `wipe`, `reset`,
  `truncate` или `purge`.

Плагин никогда не ослабляет `ask` и `deny`. Явный `deny` в
конфигурации вообще не доходит до hook.

## Ограничения pattern matching

- `permissions` не анализирует shell-синтаксис: `bash -c`,
  `sh -c`, `env sudo`, `xargs sudo`, alias и скрипты — это
  ответственность `permission-guard` и человека.
- Сканер может разбить составную команду на несколько ресурсов; каждое
  проверяется отдельно.
- `ask` — не sandbox: пользователь может подтвердить опасное действие.
  Для чувствительных проектов используйте `deny` на секреты и
  защищённые ветки.
- Паттерны MCP зависят от имени tool у конкретного сервера. Если сервер
  называет удаление нестандартно, добавьте явное правило.

## Пресеты проекта

`oc-project-init.py` умеет добавлять проектную политику:

```bash
oc-project-init.py --profiles dev --policy standard
oc-project-init.py --profiles dev --policy strict
oc-project-init.py --profiles dev --policy none
```

- `standard` — `ask` для критических команд и `.env`; обычные
  действия остаются автоподтверждёнными.
- `strict` — дополнительно `ask` для любого `shell` и
  `edit`, `deny` на `.ssh`, `.aws`, `gcloud`,
  `*.pem`, `*.key`, `id_rsa`, `id_ed25519`.
- `none` — не добавлять `permissions` (поведение профиля).

Проектный конфиг не должен добавлять широкий `allow`: он перекроет
глобальные `ask`. Пресет добавляет только `ask`/`deny`.

## Проверка

```bash
opencode debug agents
python3 tests/validate_configs.py config profiles
python3 -m pytest tests -q
```

Эффективные правила видны в выводе `opencode debug agents` для каждого
агента. Проектные правила должны стоять после глобальных.
