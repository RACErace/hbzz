import type { AppConfig, RuntimeSnapshot } from "./types.js";

export const DEFAULT_CONFIG: AppConfig = {
  excludedCompetitors: [],
  excludedAffixes: [],
  targetEnvironments: [],
  theme: "dark",
  ocrDevice: "auto",
  windowTitleHint: "",
  matchThreshold: 80
};

export const DEFAULT_SNAPSHOT: RuntimeSnapshot = {
  phase: "idle",
  cycles: 0,
  successes: 0,
  lastDecision: "等待开始",
  refreshed: false,
  boundWindow: null
};
