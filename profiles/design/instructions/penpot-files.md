# Penpot files — библиотека готовых макетов

Официальный публичный репозиторий: <https://github.com/penpot/penpot-files>.

- **143** файла `.penpot`, **~1,7–2,0 ГБ**.
- Лицензия репозитория — **CC BY 4.0**; у 15 файлов есть отдельные `.LICENSE`.
- Внутри: дашборды, дизайн-системы, иконки, графики, мобильные паттерны,
  шаблоны и иллюстрации.
- Локальный индекс: [`penpot-files.tsv`](penpot-files.tsv) — размер и путь
  каждого файла, срез `main` на 2026-11-19 (rev `be9b1c3`).

## Быстрый поиск

Не нужно клонировать весь репозиторий, чтобы понять, что в нём есть:

```bash
cd profiles/design/instructions

grep -iE 'dashboard|admin|table|chart' penpot-files.tsv
grep -iE 'shadcn|ant|material|bootstrap|coreui' penpot-files.tsv
sort -t$'\t' -k1 -nr penpot-files.tsv | head -20   # самые тяжёлые
```

## Скачать

GitHub хранит `.penpot` через Git LFS, поэтому `raw.githubusercontent.com`
может вернуть текстовый указатель вместо файла. Надёжный вариант — `raw`-URL
через `github.com` (он редиректит на LFS) или клон с `git lfs`.

Один файл:

```bash
base='https://github.com/penpot/penpot-files/raw/main'
name='Dashboard UI Kit - Dashboard, Free Admin Dashboard (Community).penpot'
url="$base/$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$name")"
curl -L --fail -o design.penpot "$url"
file design.penpot        # Zip archive data
```

Весь репозиторий:

```bash
git lfs install
git clone --depth 1 https://github.com/penpot/penpot-files.git ~/penpot-files
cd ~/penpot-files && git lfs pull
```

Это ~2 ГБ. Не копируй репозиторий внутрь контейнера Penpot: он продублируется
в writable-слое. Импортируй файлы — они лягут в volumes.

## Прочитать без импорта

`.penpot` — это zip: `manifest.json`, `files/<file-id>/`, `objects/`, `images/`.
Структуру и названия страниц можно посмотреть обычным `unzip` + `jq`:

```bash
f=design.penpot

unzip -l "$f" | head
unzip -p "$f" manifest.json | jq .

# Страницы: index + name
unzip -p "$f" 'files/*/pages/*.json' \
  | jq -r 'select(.index != null) | "\(.index)\t\(.name)"'

# Крупные фреймы
unzip -p "$f" '*.json' \
  | jq -r 'select(.type=="frame" and .width>=1000)
           | [.name, (.width|tostring), (.height|tostring)] | @tsv' \
  | head -20
```

Этого достаточно, чтобы понять состав макета, не поднимая Penpot. Для визуальной
оценки и экспорта PNG нужен импорт или MCP.

## Импорт в локальный Penpot

1. Открой <http://localhost:9001>.
2. Главное меню → **Import file** (или drag-and-drop `.penpot`).
3. При необходимости подключи файл как Shared Library.

Ориентир по месту: все 143 файла — **~2–3 ГБ** (assets ~1,6–1,7 ГБ,
`file_data` ~150–200 МБ, оверхед Postgres ~100 МБ). Планировать с запасом
**3 ГБ**. Данные лягут в `penpot_penpot_assets` и `penpot_penpot_postgres_v15`,
а не в контейнер.

## Лицензии

- Репозиторий — **CC BY 4.0**, но это не отменяет лицензии отдельных файлов.
- У Ant Design, Material Design, Font Awesome, Bootstrap Icons, GNOME и др.
  есть собственные `.LICENSE` рядом с файлом.
- **SnowUI / ByeWind Dashboard UI Kit** — сторонний коммерческий продукт.
  Community-копия не даёт автоматически права на коммерческое использование
  ассетов; для переноса экранов/иконок/иллюстраций нужна лицензия
  Commercial ($59) или Extended ($177).
- Композицию, сетку и ритм можно использовать как референс; брендинг, аватары,
  иллюстрации и наборы иконок не копировать.

## Что где искать

| Нужно | Кандидаты |
|---|---|
| Дашборд / админка | `Dashboard UI Kit…`, `SaaS Dashboard UI Kit`, `Dashboard UI Starter Kit` |
| Дизайн-система | `@shadcn_ui`, `Ant Design System`, `Material 3 Design Kit`, `Bootstrap 5`, `CoreUI`, `Pencil` |
| Таблицы и графики | `59 Charts UI…`, `Table`, `Chart` в имени файла |
| Мобильные паттерны | `50 Mobile Bottom Navigation Bar`, `Android & iOS Keyboards Kit`, `Android UI Kit` |
| Иконки | `Lucide`, `Heroicons`, `Iconoir`, `Font Awesome`, `Bootstrap Icons`, `Material Icons` |
| Шаблоны/воркшопы | `100 card design templates`, `Lean-UX-Canvas`, `CSD-Matrix`, `BPMN`, `Eisenhower` |
| Иллюстрации | `Gopher`, `BLOBA`, `Avataaars`, `Open Color Scheme` |

## Если нужен живой макет через MCP

- UI: <http://localhost:9001>, MCP: `http://localhost:9001/mcp/stream`.
- Ключ: Vault `secret/agent/YOUR_PROJECT/penpot-mcp-key`; `ocp design` подставляет
  `PENPOT_MCP_TOKEN`.
- В открытом файле нажать **MCP** в тулбаре; плагин должен оставаться открытым,
  иначе `No Penpot instance connected`.
- Сначала `high_level_overview`, затем `execute_code` / `export_shape`.

## Обновить индекс

```bash
curl -s 'https://api.github.com/repos/penpot/penpot-files/git/trees/main?recursive=1' \
  | jq -r '.tree[] | select(.path|endswith(".penpot"))
           | "\(.size/1048576|floor)\t\(.path)"' \
  | sort -k2 > penpot-files.tsv
```

У LFS-файлов `size` в API — размер указателя, а не макета. После клона проверяй
`git lfs ls-files -s`; сейчас так хранится `Material 3 Design Kit` (~156 МБ).
