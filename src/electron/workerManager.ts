import path from "node:path";
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { EventEmitter } from "node:events";
import readline from "node:readline";
import crypto from "node:crypto";
import { app } from "electron";
import type {
  AppConfig,
  BoundWindowInfo,
  RuntimeSnapshot,
  WorkerEvent,
  WorkerRequest,
  WorkerResponse
} from "../shared/types.js";
import { DEFAULT_SNAPSHOT } from "../shared/defaults.js";
import type { AppPaths } from "./config.js";
import { FileLogger } from "./logger.js";

interface PendingRequest {
  resolve: (value: any) => void;
  reject: (reason?: unknown) => void;
  timer: NodeJS.Timeout;
}

function createEvent<T>(
  type: WorkerEvent<T>["type"],
  payload: T
): WorkerEvent<T> {
  return {
    type,
    payload,
    timestamp: new Date().toISOString()
  };
}

export class WorkerManager extends EventEmitter {
  private child: ChildProcessWithoutNullStreams | null = null;
  private pending = new Map<string, PendingRequest>();
  private snapshot: RuntimeSnapshot = { ...DEFAULT_SNAPSHOT };

  constructor(
    private readonly paths: AppPaths,
    private readonly logger: FileLogger
  ) {
    super();
  }

  public getSnapshot(): RuntimeSnapshot {
    return this.snapshot;
  }

  private getWorkerCommand(): { command: string; args: string[] } {
    if (app.isPackaged) {
      const command = path.join(process.resourcesPath, "worker", "hbzz-worker.exe");
      return { command, args: [] };
    }
    return {
      command: "conda",
      args: [
        "run",
        "--no-capture-output",
        "-n",
        "hbzz",
        "python",
        "-m",
        "worker.app"
      ]
    };
  }

  private ensureWorker(): void {
    if (this.child && !this.child.killed) {
      return;
    }

    const { command, args } = this.getWorkerCommand();
    this.logger.write(`Starting worker: ${command} ${args.join(" ")}`);
    this.child = spawn(command, args, {
      cwd: this.paths.resourceDir,
      env: {
        ...process.env,
        PYTHONUTF8: "1",
        HBZZ_APPDATA_DIR: this.paths.configDir,
        HBZZ_RESOURCE_DIR: this.paths.resourceDir
      },
      stdio: "pipe",
      shell: false
    });

    const stdout = readline.createInterface({ input: this.child.stdout });
    stdout.on("line", (line) => this.handleStdoutLine(line));

    const stderr = readline.createInterface({ input: this.child.stderr });
    stderr.on("line", (line) => {
      this.logger.write(`[worker-stderr] ${line}`);
      this.emit("event", createEvent("log", { level: "stderr", message: line }));
    });

    this.child.on("close", (code, signal) => {
      this.logger.write(`Worker closed with code=${code ?? "null"} signal=${signal ?? "null"}`);
      const error = new Error(`Worker exited unexpectedly (${code ?? "null"})`);
      for (const pending of this.pending.values()) {
        clearTimeout(pending.timer);
        pending.reject(error);
      }
      this.pending.clear();
      this.child = null;
      this.snapshot = {
        ...this.snapshot,
        phase: "idle"
      };
      this.emit("event", createEvent("error", { message: error.message }));
    });
  }

  private handleStdoutLine(line: string): void {
    const trimmed = line.trim();
    if (!trimmed) {
      return;
    }

    this.logger.write(`[worker-stdout] ${trimmed}`);
    let message: WorkerResponse | WorkerEvent;
    try {
      message = JSON.parse(trimmed) as WorkerResponse | WorkerEvent;
    } catch (error) {
      this.emit(
        "event",
        createEvent("log", {
          level: "warn",
          message: `Failed to parse worker output: ${trimmed}`,
          error: String(error)
        })
      );
      return;
    }

    if ("requestId" in message) {
      const pending = this.pending.get(message.requestId);
      if (!pending) {
        return;
      }
      clearTimeout(pending.timer);
      this.pending.delete(message.requestId);
      if (message.ok) {
        pending.resolve(message.payload);
      } else {
        pending.reject(new Error(message.error ?? "Unknown worker error"));
      }
      return;
    }

    this.updateSnapshot(message);
    this.emit("event", message);
  }

  private updateSnapshot(event: WorkerEvent): void {
    switch (event.type) {
      case "phase":
        this.snapshot = { ...this.snapshot, phase: event.payload as RuntimeSnapshot["phase"] };
        break;
      case "status":
        this.snapshot = { ...this.snapshot, ...(event.payload as Partial<RuntimeSnapshot>) };
        break;
      case "boundWindow":
        this.snapshot = {
          ...this.snapshot,
          boundWindow: event.payload as BoundWindowInfo
        };
        break;
      case "matchDecision":
        this.snapshot = {
          ...this.snapshot,
          lastDecision: (event.payload as { message?: string }).message ?? this.snapshot.lastDecision
        };
        break;
      case "success":
        this.snapshot = {
          ...this.snapshot,
          phase: "completed",
          successes: this.snapshot.successes + 1,
          lastDecision: "命中目标投资环境，已停在 1-1"
        };
        break;
      case "error":
        this.snapshot = {
          ...this.snapshot,
          phase: "error",
          lastDecision:
            (event.payload as { message?: string }).message ?? "运行时错误"
        };
        break;
      default:
        break;
    }
  }

  public async request<TResponse = unknown, TPayload = unknown>(
    type: string,
    payload?: TPayload,
    timeoutMs = 120_000
  ): Promise<TResponse> {
    this.ensureWorker();
    if (!this.child) {
      throw new Error("Worker failed to start");
    }

    const requestId = crypto.randomUUID();
    const request: WorkerRequest = {
      type,
      requestId,
      payload
    };

    return new Promise<TResponse>((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(requestId);
        reject(new Error(`Worker request timeout: ${type}`));
      }, timeoutMs);
      this.pending.set(requestId, { resolve, reject, timer });
      this.child?.stdin.write(`${JSON.stringify(request)}\n`, "utf8");
    });
  }

  public async bindCurrentWindow(
    titleHint: string,
    ocrDevice: AppConfig["ocrDevice"]
  ): Promise<BoundWindowInfo> {
    return this.request<BoundWindowInfo, { titleHint: string; ocrDevice: AppConfig["ocrDevice"] }>("bindWindow", {
      titleHint: titleHint || "",
      ocrDevice
    });
  }

  public async startRun(config: AppConfig): Promise<void> {
    await this.request<void, { config: AppConfig }>("start", { config });
  }

  public async pauseRun(): Promise<void> {
    await this.request("pause");
    this.snapshot = { ...this.snapshot, phase: "paused" };
  }

  public async resumeRun(): Promise<void> {
    await this.request("resume");
  }

  public async stopRun(): Promise<void> {
    await this.request("stop");
    this.snapshot = { ...this.snapshot, phase: "idle" };
  }

  public async ping(): Promise<void> {
    await this.request("ping", undefined, 10_000);
  }

  public dispose(): void {
    if (this.child && !this.child.killed) {
      if (process.platform === "win32" && !app.isPackaged && this.child.pid) {
        spawn("taskkill", ["/pid", this.child.pid.toString(), "/t", "/f"]);
      } else {
        this.child.kill();
      }
    }
    this.child = null;
  }
}
