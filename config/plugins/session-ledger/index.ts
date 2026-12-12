import { access, readFile, writeFile } from "node:fs/promises"

import { Plugin } from "@opencode/plugin"

import { entryFromSession, setStatus, today, upsert } from "./lib.ts"

async function hasContract(directory: string): Promise<boolean> {
  try {
    await Promise.all([
      access(`${directory}/docs/SESSION_INDEX.md`),
      access(`${directory}/docs/SESSION_PLAYBOOK.md`),
    ])
    return true
  } catch {
    return false
  }
}

export default Plugin.define({
  id: "session-ledger",
  async setup(ctx) {
    const handle = async (event: any) => {
      const data = event?.data ?? event
      const sessionID = data?.sessionID ?? data?.id
      const directory = data?.location?.directory ?? ctx.location.directory
      if (!sessionID || !directory) return
      if (!(await hasContract(directory))) return

      const file = `${directory}/docs/SESSION_INDEX.md`
      const markdown = await readFile(file, "utf8")

      if (event.type === "session.created") {
        // Subagent sessions are disposable and would flood the index.
        if (data.parentID) return
        const result = upsert(
          markdown,
          entryFromSession({ id: sessionID, title: data.title ?? data.slug }),
        )
        if (result.changed) await writeFile(file, result.markdown, "utf8")
      } else if (event.type === "session.archived") {
        const result = setStatus(markdown, sessionID, "archived", today())
        if (result.changed) await writeFile(file, result.markdown, "utf8")
      }
    }

    void (async () => {
      for await (const event of ctx.event.subscribe({
        types: ["session.created", "session.archived"],
      })) {
        try {
          await handle(event)
        } catch {
          // The ledger is a convenience; never break a session because of it.
        }
      }
    })()
  },
})
