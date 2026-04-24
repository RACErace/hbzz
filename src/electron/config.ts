import fs from "node:fs";
import path from "node:path";
import { app } from "electron";
import { DEFAULT_CONFIG, DEFAULT_SNAPSHOT } from "../shared/defaults.js";
import type {
  AppConfig,
  Catalog,
  ConfigBootstrap,
  RuntimeSnapshot
} from "../shared/types.js";

export interface AppPaths {
  appDir: string;
  configDir: string;
  configPath: string;
  logDir: string;
  resourceDir: string;
}

function getResourceRoot(appDir: string): string {
  return app.isPackaged ? process.resourcesPath : appDir;
}

export function resolveAppPaths(): AppPaths {
  const appDir = app.getAppPath();
  const configDir = path.join(app.getPath("appData"), "HBZZStarter");
  return {
    appDir,
    configDir,
    configPath: path.join(configDir, "config.json"),
    logDir: path.join(configDir, "logs"),
    resourceDir: getResourceRoot(appDir)
  };
}

export function loadCatalog(paths: AppPaths): Catalog {
  const mergedPath = path.join(paths.resourceDir, "merged.json");
  const raw = JSON.parse(fs.readFileSync(mergedPath, "utf8")) as Record<
    string,
    string[]
  >;
  return {
    competitors: raw["竞争对手"] ?? [],
    affixes: raw["敌人词缀"] ?? [],
    environments: raw["投资环境"] ?? []
  };
}

export function loadConfig(paths: AppPaths): AppConfig {
  fs.mkdirSync(paths.configDir, { recursive: true });
  if (!fs.existsSync(paths.configPath)) {
    fs.writeFileSync(paths.configPath, JSON.stringify(DEFAULT_CONFIG, null, 2), "utf8");
    return DEFAULT_CONFIG;
  }
  const parsed = JSON.parse(fs.readFileSync(paths.configPath, "utf8")) as Partial<AppConfig>;
  return {
    ...DEFAULT_CONFIG,
    ...parsed
  };
}

export function saveConfig(paths: AppPaths, config: AppConfig): AppConfig {
  fs.mkdirSync(paths.configDir, { recursive: true });
  fs.writeFileSync(paths.configPath, JSON.stringify(config, null, 2), "utf8");
  return config;
}

export function makeBootstrap(
  paths: AppPaths,
  catalog: Catalog,
  config: AppConfig,
  snapshot: RuntimeSnapshot = DEFAULT_SNAPSHOT
): ConfigBootstrap {
  return {
    config,
    catalog,
    runtime: {
      configPath: paths.configPath,
      logDir: paths.logDir,
      workerMode: app.isPackaged ? "production" : "development"
    },
    snapshot
  };
}
