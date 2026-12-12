/**
 * Pure helpers for the permission guard plugin.
 *
 * The guard runs after configured permission rules and only escalates
 * `allow` decisions. It catches dangerous commands hidden inside compound
 * shell strings and destructive MCP tools that are covered by a broad
 * `allow` rule.
 */

export type Effect = "allow" | "ask" | "deny"

export interface Evaluation {
  action: string
  resources: readonly string[]
  effect: Effect
  message?: string
}

interface CriticalPattern {
  pattern: RegExp
  reason: string
}

const CRITICAL_SHELL: CriticalPattern[] = [
  { pattern: /\b(?:sudo|su|doas|pkexec)\b/, reason: "повышение привилегий" },
  {
    pattern: /\brm\s+(?:-[^\s]*[rR][^\s]*|--recursive)\b/,
    reason: "рекурсивное удаление",
  },
  {
    pattern: /\b(?:dd|mkfs(?:\.[a-z0-9]+)?|wipefs|fdisk|sfdisk|parted|blkdiscard|shred|cryptsetup)\b/,
    reason: "операция с диском или файловой системой",
  },
  {
    pattern: /\b(?:shutdown|reboot|poweroff|halt)\b/,
    reason: "остановка или перезагрузка системы",
  },
  {
    pattern: /\bgit\s+push\b[^\n]*(?:--force|-f)\b/,
    reason: "принудительный push",
  },
  { pattern: /\bgit\s+reset\s+--hard\b/, reason: "жёсткий сброс git" },
  { pattern: /\bgit\s+clean\s+-[^\s]*f/, reason: "удаление неотслеживаемых файлов" },
  { pattern: /\bgit\s+branch\s+-D\b/, reason: "удаление git-ветки" },
  {
    pattern: /\b(?:docker|podman)\s+(?:system\s+prune|volume\s+rm|rm\s+-f)\b/,
    reason: "удаление контейнеров или томов",
  },
  { pattern: /\b(?:qm|pct|zfs)\s+destroy\b/, reason: "удаление VM, контейнера или dataset" },
  { pattern: /\b(?:terraform|tofu)\s+destroy\b/, reason: "удаление инфраструктуры" },
]

const DESTRUCTIVE_MCP =
  /(?:^|_)(remove|delete|destroy|prune|drop|kill|stop|reboot|shutdown|format|wipe|reset|truncate|purge)(?:_|$)/

export function criticalShellReason(command: string): string | undefined {
  for (const item of CRITICAL_SHELL) {
    if (item.pattern.test(command)) return item.reason
  }
  return undefined
}

export function destructiveMcpReason(action: string): string | undefined {
  // Built-in actions never contain "_", MCP actions always do
  // (`<server>_<tool>`). This keeps the check from matching ordinary tools.
  if (!action.includes("_")) return undefined
  const match = action.toLowerCase().match(DESTRUCTIVE_MCP)
  if (!match) return undefined
  return `MCP-инструмент '${action}' выполняет '${match[1]}'`
}

/**
 * Mutates the evaluation. Returns true when the effect was escalated.
 * Existing `ask` and `deny` decisions are never weakened.
 */
export function guard(event: Evaluation): boolean {
  if (event.effect !== "allow") return false

  const reasons: string[] = []
  if (event.action === "shell") {
    for (const resource of event.resources) {
      const reason = criticalShellReason(resource)
      if (reason) reasons.push(reason)
    }
  } else {
    const reason = destructiveMcpReason(event.action)
    if (reason) reasons.push(reason)
  }

  if (reasons.length === 0) return false
  event.effect = "ask"
  event.message = `Требуется подтверждение: ${[...new Set(reasons)].join("; ")}`
  return true
}
