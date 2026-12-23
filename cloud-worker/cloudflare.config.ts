import { bindings, defineConfig, defineWorker } from "cf/config";
import * as entrypoint from "./src/index" with { type: "cf-worker" };

const worker = defineWorker({
  name: "cyber-discipline-bot",
  compatibilityDate: "2026-12-09",
  compatibilityFlags: ["nodejs_compat"],
  entrypoint,
  workersDev: true,
  triggers: [
    { type: "scheduled", schedule: "0 8 * * *" },
    { type: "scheduled", schedule: "0 17 * * *" },
  ],
  observability: {
    enabled: true,
    logs: {
      enabled: true,
      headSamplingRate: 1,
    },
  },
  env: {
    GITHUB_OWNER: bindings.text("shahzodbekavazxonov"),
    GITHUB_REPO: bindings.text("CyberDiscipline"),
    TELEGRAM_BOT_TOKEN: bindings.secret(),
    TELEGRAM_CHAT_ID: bindings.secret(),
    WEBHOOK_SECRET: bindings.secret(),
    GEMINI_API_KEY: bindings.secret(),
  },
});

export default defineConfig({
  worker,
});
