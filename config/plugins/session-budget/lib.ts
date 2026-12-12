/**
 * Pure helpers for the session budget plugin.
 */

export interface BudgetInput {
  created?: number
  messages?: readonly unknown[]
  tokens?: {
    input?: number
    output?: number
    reasoning?: number
    cache?: { read?: number; write?: number }
  }
}

export type BudgetLevel = "ok" | "warn" | "critical"

export interface BudgetMetrics {
  turns: number
  ageDays: number
  compactions: number
  tokens: number
  level: BudgetLevel
  reasons: string[]
}

function messageType(message: unknown): string | undefined {
  if (!message || typeof message !== "object") return undefined
  const item = message as { type?: unknown; role?: unknown }
  if (typeof item.type === "string") return item.type
  if (typeof item.role === "string") return item.role
  return undefined
}

function tokenTotal(tokens: BudgetInput["tokens"]): number {
  if (!tokens) return 0
  return (
    (tokens.input ?? 0) +
    (tokens.output ?? 0) +
    (tokens.reasoning ?? 0) +
    (tokens.cache?.read ?? 0) +
    (tokens.cache?.write ?? 0)
  )
}

export function measure(input: BudgetInput, now = Date.now()): BudgetMetrics {
  const messages = input.messages ?? []
  const turns = messages.filter((message) => messageType(message) === "user").length
  const compactions = messages.filter((message) => messageType(message) === "compaction").length
  const created = input.created ?? now
  const ageDays = Math.max(0, Math.floor((now - created) / 86_400_000))
  const tokens = tokenTotal(input.tokens)

  const reasons: string[] = []
  let level: BudgetLevel = "ok"

  const raise = (next: BudgetLevel, reason: string) => {
    reasons.push(reason)
    if (next === "critical" || level === "critical") level = "critical"
    else if (next === "warn" || level === "warn") level = "warn"
  }

  if (turns > 60) raise("critical", `${turns} ходов (> 60)`)
  else if (turns > 40) raise("warn", `${turns} ходов (> 40)`)

  if (ageDays > 21) raise("critical", `${ageDays} дн. (> 21)`)
  else if (ageDays > 14) raise("warn", `${ageDays} дн. (> 14)`)

  if (compactions > 3) raise("critical", `${compactions} compaction (> 3)`)
  else if (compactions > 2) raise("warn", `${compactions} compaction (> 2)`)

  return { turns, ageDays, compactions, tokens, level, reasons }
}

export function notice(metrics: BudgetMetrics): string | undefined {
  if (metrics.level === "ok") return undefined
  const details = [
    `ходов: ${metrics.turns}`,
    `возраст: ${metrics.ageDays} дн.`,
    `compaction: ${metrics.compactions}`,
    `токенов: ${metrics.tokens}`,
  ].join(", ")

  return [
    `<session-budget level="${metrics.level}">`,
    `Сессия выходит за бюджет: ${details}.`,
    `Причины: ${metrics.reasons.join("; ")}.`,
    "Действие: обнови AGENT_CONTEXT.md и docs/SESSION_INDEX.md, предложи /handoff и новую сессию;",
    "не продолжай длинную работу в этой сессии без явного решения пользователя.",
    "</session-budget>",
  ].join("\n")
}
