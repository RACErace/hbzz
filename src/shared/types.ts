export type ThemeMode = "light" | "dark";
export type OcrDevice = "auto" | "gpu" | "cpu";

export interface AppConfig {
  excludedCompetitors: string[];
  excludedAffixes: string[];
  targetEnvironments: string[];
  theme: ThemeMode;
  ocrDevice: OcrDevice;
  windowTitleHint: string;
  matchThreshold: number;
}

export interface Catalog {
  competitors: string[];
  affixes: string[];
  environments: string[];
}

export interface WindowRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface BoundWindowInfo {
  handle: number | null;
  title: string;
  rect: WindowRect | null;
}

export type RunnerPhase =
  | "idle"
  | "binding"
  | "navigating"
  | "reading-rivals"
  | "reading-environments"
  | "refreshing-environments"
  | "confirming-entry"
  | "aborting-run"
  | "completed"
  | "paused"
  | "error";

export interface RuntimeSnapshot {
  phase: RunnerPhase;
  cycles: number;
  successes: number;
  lastDecision: string;
  refreshed: boolean;
  boundWindow: BoundWindowInfo | null;
}

export interface RecognizedData {
  competitors: string[];
  affixes: string[];
  environments: string[];
  rawTexts: string[];
}

export interface ConfigBootstrap {
  config: AppConfig;
  catalog: Catalog;
  runtime: {
    configPath: string;
    logDir: string;
    workerMode: "development" | "production";
  };
  snapshot: RuntimeSnapshot;
}

export interface WorkerEvent<T = unknown> {
  type:
    | "phase"
    | "recognizedData"
    | "matchDecision"
    | "success"
    | "error"
    | "log"
    | "boundWindow"
    | "status";
  payload: T;
  timestamp: string;
}

export interface HbzzApi {
  getConfig: () => Promise<ConfigBootstrap>;
  saveConfig: (config: AppConfig) => Promise<ConfigBootstrap>;
  bindCurrentWindow: () => Promise<BoundWindowInfo>;
  startRun: (config: AppConfig) => Promise<void>;
  pauseRun: () => Promise<void>;
  resumeRun: () => Promise<void>;
  stopRun: () => Promise<void>;
  openLogDirectory: () => Promise<void>;
  onWorkerEvent: (callback: (event: WorkerEvent) => void) => () => void;
}

export interface WorkerRequest<T = unknown> {
  type: string;
  requestId: string;
  payload?: T;
}

export interface WorkerResponse<T = unknown> {
  type: string;
  requestId: string;
  ok: boolean;
  payload?: T;
  error?: string;
}
