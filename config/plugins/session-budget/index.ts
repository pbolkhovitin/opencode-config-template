import { Plugin } from "@opencode/plugin"

import { measure, notice } from "./lib.ts"

function messagesOf(value: unknown): unknown[] {
  if (Array.isArray(value)) return value
  if (value && typeof value === "object") {
    const list = (value as { messages?: unknown }).messages
    if (Array.isArray(list)) return list
  }
  return []
}

export default Plugin.define({
  id: "session-budget",
  async setup(ctx) {
    await ctx.session.hook("context", async (event: any) => {
      try {
        const [session, context] = await Promise.all([
          ctx.session.get({ sessionID: event.sessionID }),
          ctx.session.context({ sessionID: event.sessionID }),
        ])
        const metrics = measure({
          created: session?.time?.created,
          messages: messagesOf(context),
          tokens: session?.tokens,
        })
        const text = notice(metrics)
        if (!text) return
        if (Array.isArray(event.system)) event.system.push({ type: "text", text })
      } catch {
        // Budget hints must never break a request.
      }
    })
  },
})
