import { useEffect, useState } from "react";
import { DEFAULT_CONFIG, DEFAULT_SNAPSHOT } from "@shared/defaults";
import type {
  AppConfig,
  ConfigBootstrap,
  RecognizedData,
  RuntimeSnapshot,
  ThemeMode,
  WorkerEvent
} from "@shared/types";
import { LogPanel } from "./components/LogPanel";
import { RunToolbar } from "./components/RunToolbar";
import { StatusCard } from "./components/StatusCard";
import { TagSelector } from "./components/TagSelector";

interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
}

const EMPTY_RECOGNIZED: RecognizedData = {
  competitors: [],
  affixes: [],
  environments: [],
  rawTexts: []
};

export function App() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [config, setConfig] = useState<AppConfig>(DEFAULT_CONFIG);
  const [catalog, setCatalog] = useState<ConfigBootstrap["catalog"]>({
    competitors: [],
    affixes: [],
    environments: []
  });
  const [runtime, setRuntime] = useState<ConfigBootstrap["runtime"] | null>(null);
  const [snapshot, setSnapshot] = useState<RuntimeSnapshot>(DEFAULT_SNAPSHOT);
  const [recognizedData, setRecognizedData] = useState<RecognizedData>(EMPTY_RECOGNIZED);
  const [logs, setLogs] = useState<LogEntry[]>([]);

  useEffect(() => {
    let disposed = false;

    if (!window.hbzz) {
      setLoading(false);
      setLogs([{ timestamp: new Date().toISOString(), level: "error", message: "非 Electron 环境，缺失 hbzz API。请通过 npm run dev 或直接运行客户端启动。" }]);
      return;
    }

    window.hbzz
      .getConfig()
      .then((bootstrap) => {
        if (disposed) {
          return;
        }
        setConfig(bootstrap.config);
        setCatalog(bootstrap.catalog);
        setRuntime(bootstrap.runtime);
        setSnapshot(bootstrap.snapshot);
        document.documentElement.dataset.theme = bootstrap.config.theme;
      })
      .finally(() => {
        if (!disposed) {
          setLoading(false);
        }
      });

    const unsubscribe = window.hbzz.onWorkerEvent((event) => {
      handleWorkerEvent(event);
    });

    return () => {
      disposed = true;
      unsubscribe();
    };
  }, []);

  const handleWorkerEvent = (event: WorkerEvent) => {
    if (event.type === "recognizedData") {
      setRecognizedData(event.payload as RecognizedData);
    }

    if (event.type === "status") {
      setSnapshot((previous) => ({
        ...previous,
        ...(event.payload as Partial<RuntimeSnapshot>)
      }));
    }

    if (event.type === "phase") {
      setSnapshot((previous) => ({
        ...previous,
        phase: event.payload as RuntimeSnapshot["phase"]
      }));
    }

    if (event.type === "boundWindow") {
      setSnapshot((previous) => ({
        ...previous,
        boundWindow: event.payload as RuntimeSnapshot["boundWindow"]
      }));
    }

    if (event.type === "matchDecision") {
      setSnapshot((previous) => ({
        ...previous,
        lastDecision: (event.payload as { message?: string }).message ?? previous.lastDecision
      }));
    }

    if (event.type === "success") {
      setSnapshot((previous) => ({
        ...previous,
        phase: "completed",
        successes: previous.successes + 1,
        lastDecision: (event.payload as { message?: string }).message ?? "已停在 1-1"
      }));
    }

    if (event.type === "error") {
      setSnapshot((previous) => ({
        ...previous,
        phase: "error",
        lastDecision: (event.payload as { message?: string }).message ?? "运行错误"
      }));
    }

    const payload = event.payload as { level?: string; message?: string };
    const message = payload.message ?? JSON.stringify(event.payload);
    setLogs((previous) =>
      [{ timestamp: event.timestamp, level: payload.level ?? event.type, message }, ...previous].slice(0, 120)
    );
  };

  const persistConfig = async () => {
    const bootstrap = await window.hbzz.saveConfig(config);
    setConfig(bootstrap.config);
    setRuntime(bootstrap.runtime);
    document.documentElement.dataset.theme = bootstrap.config.theme;
  };

  const perform = async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } finally {
      setBusy(false);
    }
  };

  const updateTheme = (theme: ThemeMode) => {
    setConfig((previous) => ({ ...previous, theme }));
    document.documentElement.dataset.theme = theme;
  };

  if (loading) {
    return <main className="app-shell centered">正在加载配置...</main>;
  }

  return (
    <main className="app-shell">
      <section className="hero glass-card">
        <div>
          <p className="eyebrow">HBZZ Starter</p>
          <h1>Electron + PP-OCRv5 刷开局控制台</h1>
          <p className="hero-copy">
            绑定当前游戏窗口后，程序会按你的排除条件和目标投资环境自动循环刷开局。
          </p>
        </div>
        <div className="hero-meta">
          <div>
            <span className="muted">配置文件</span>
            <strong>{runtime?.configPath}</strong>
          </div>
          <div>
            <span className="muted">日志目录</span>
            <strong>{runtime?.logDir}</strong>
          </div>
        </div>
      </section>

      <RunToolbar
        phase={snapshot.phase}
        busy={busy}
        onBindWindow={() =>
          perform(async () => {
            const bootstrap = await window.hbzz.saveConfig(config);
            await window.hbzz.bindCurrentWindow();
          })
        }
        onSave={() => perform(persistConfig)}
        onOpenLogs={() => perform(() => window.hbzz.openLogDirectory())}
        onStart={() =>
          perform(async () => {
            await persistConfig();
            await window.hbzz.startRun(config);
          })
        }
        onPause={() => perform(() => window.hbzz.pauseRun())}
        onResume={() => perform(() => window.hbzz.resumeRun())}
        onStop={() => perform(() => window.hbzz.stopRun())}
      />

      <div className="layout-grid">
        <div className="column">
          <section className="glass-card settings-card">
            <div className="section-header">
              <div>
                <p className="eyebrow">基础配置</p>
                <h3>运行参数</h3>
              </div>
              <span className="pill">{runtime?.workerMode}</span>
            </div>
            <div className="form-grid">
              <label>
                <span className="status-label">窗口标题提示词</span>
                <input
                  className="search-input"
                  value={config.windowTitleHint}
                  onChange={(event) =>
                    setConfig((previous) => ({
                      ...previous,
                      windowTitleHint: event.target.value
                    }))
                  }
                  placeholder="例如：崩坏：星穹铁道"
                />
              </label>
              <label>
                <span className="status-label">模糊匹配阈值</span>
                <input
                  type="range"
                  min={60}
                  max={95}
                  value={config.matchThreshold}
                  onChange={(event) =>
                    setConfig((previous) => ({
                      ...previous,
                      matchThreshold: Number(event.target.value)
                    }))
                  }
                />
                <strong>{config.matchThreshold}</strong>
              </label>
            </div>
            <div className="inline-options">
              <div>
                <p className="status-label">OCR 设备</p>
                <div className="segmented">
                  {(["auto", "gpu", "cpu"] as const).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      className={config.ocrDevice === mode ? "active" : ""}
                      onClick={() =>
                        setConfig((previous) => ({
                          ...previous,
                          ocrDevice: mode
                        }))
                      }
                    >
                      {mode}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <p className="status-label">主题</p>
                <div className="segmented">
                  {(["dark", "light"] as const).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      className={config.theme === mode ? "active" : ""}
                      onClick={() => updateTheme(mode)}
                    >
                      {mode}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </section>

          <TagSelector
            label="竞争对手"
            options={catalog.competitors}
            selected={config.excludedCompetitors}
            onChange={(value) =>
              setConfig((previous) => ({ ...previous, excludedCompetitors: value }))
            }
            placeholder="排除的竞争对手"
          />
          <TagSelector
            label="敌人词缀"
            options={catalog.affixes}
            selected={config.excludedAffixes}
            onChange={(value) =>
              setConfig((previous) => ({ ...previous, excludedAffixes: value }))
            }
            placeholder="排除的敌人词缀"
          />
          <TagSelector
            label="投资环境"
            options={catalog.environments}
            selected={config.targetEnvironments}
            onChange={(value) =>
              setConfig((previous) => ({ ...previous, targetEnvironments: value }))
            }
            placeholder="期望的投资环境"
          />
        </div>

        <div className="column">
          <StatusCard snapshot={snapshot} recognizedData={recognizedData} />
          <LogPanel entries={logs} />
        </div>
      </div>
    </main>
  );
}

