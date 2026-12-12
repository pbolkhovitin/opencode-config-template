import { Plugin } from "@opencode/plugin"

import { guard } from "./lib.ts"

export default Plugin.define({
  id: "permission-guard",
  async setup(ctx) {
    await ctx.permission.hook("evaluate", async (event: any) => {
      guard(event)
    })
  },
})
