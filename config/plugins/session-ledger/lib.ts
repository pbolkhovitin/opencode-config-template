/**
 * Pure helpers for the session ledger plugin.
 */

export const INDEX_HEADER =
  "| ID | Тип | Область | Цель | Статус | Открыта | Закрыта | Заметки |"

export interface LedgerEntry {
  id: string
  type: string
  area: string
  goal: string
  status: string
  opened: string
  closed: string
  notes: string
}

export function today(now = new Date()): string {
  return now.toISOString().slice(0, 10)
}

export function escapeCell(value: string): string {
  return value.replace(/\|/g, "\\|").replace(/\s+/g, " ").trim()
}

export function row(entry: LedgerEntry): string {
  return `| ${[
    entry.id,
    entry.type,
    entry.area,
    entry.goal,
    entry.status,
    entry.opened,
    entry.closed,
    entry.notes,
  ]
    .map((value) => escapeCell(value || "—"))
    .join(" | ")} |`
}

export function entryFromSession(input: {
  id: string
  title?: string
  parentID?: string
  now?: Date
}): LedgerEntry {
  const title = (input.title ?? "").trim() || input.id
  const type = /(?:^|[·\s])HUB(?:[·\s]|$)/i.test(title) ? "HUB" : "WORK"
  const afterType = title.replace(/^(?:HUB|WORK|SUB|OPS|ARCHIVE)\s*[·—]\s*/i, "")
  const area = afterType.split(/[·—]/)[0]?.trim() || "—"
  return {
    id: input.id,
    type: input.parentID ? "SUB" : type,
    area,
    goal: title,
    status: "active",
    opened: today(input.now),
    closed: "—",
    notes: "",
  }
}

export function hasSession(markdown: string, id: string): boolean {
  return markdown.split("\n").some((line) => {
    const cells = line.split("|").map((cell) => cell.trim())
    return cells[1] === id
  })
}

export function upsert(markdown: string, entry: LedgerEntry): { markdown: string; changed: boolean } {
  if (hasSession(markdown, entry.id)) return { markdown, changed: false }

  const lines = markdown.split("\n")
  let lastRow = -1
  for (let index = 0; index < lines.length; index += 1) {
    if (lines[index].trim().startsWith("|")) lastRow = index
  }

  if (lastRow < 0) {
    const next = `${markdown.trimEnd()}\n\n${INDEX_HEADER}\n| --- | --- | --- | --- | --- | --- | --- | --- |\n${row(entry)}\n`
    return { markdown: next, changed: true }
  }

  lines.splice(lastRow + 1, 0, row(entry))
  return { markdown: lines.join("\n"), changed: true }
}

export function setStatus(
  markdown: string,
  id: string,
  status: string,
  closed = today(),
): { markdown: string; changed: boolean } {
  let changed = false
  const lines = markdown.split("\n").map((line) => {
    const cells = line.split("|")
    if (cells.length < 9 || cells[1].trim() !== id) return line
    const next = [...cells]
    next[5] = ` ${status} `
    next[7] = ` ${closed} `
    changed = true
    return next.join("|")
  })
  return { markdown: lines.join("\n"), changed }
}
