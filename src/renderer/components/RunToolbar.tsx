import type { RunnerPhase } from "@shared/types";

interface RunToolbarProps {
  phase: RunnerPhase;
  busy: boolean;
  onBindWindow: () => Promise<void>;
  onSave: () => Promise<void>;
  onOpenLogs: () => Promise<void>;
  onStart: () => Promise<void>;
  onPause: () => Promise<void>;
  onResume: () => Promise<void>;
  onStop: () => Promise<void>;
}

export function RunToolbar(props: RunToolbarProps) {
  const isPaused = props.phase === "paused";
  return (
    <section className="glass-card toolbar-card">
      <div className="toolbar-actions">
        <button className="secondary" type="button" onClick={() => void props.onBindWindow()}>
          绑定当前窗口
        </button>
        <button className="secondary" type="button" onClick={() => void props.onSave()}>
          保存配置
        </button>
        <button className="secondary" type="button" onClick={() => void props.onOpenLogs()}>
          打开日志目录
        </button>
      </div>
      <div className="toolbar-actions">
        <button
          className="primary"
          type="button"
          disabled={props.busy}
          onClick={() => void props.onStart()}
        >
          开始刷取
        </button>
        <button
          className="secondary"
          type="button"
          disabled={props.busy || isPaused}
          onClick={() => void props.onPause()}
        >
          暂停
        </button>
        <button
          className="secondary"
          type="button"
          disabled={props.busy || !isPaused}
          onClick={() => void props.onResume()}
        >
          继续
        </button>
        <button className="danger" type="button" disabled={props.busy} onClick={() => void props.onStop()}>
          停止
        </button>
      </div>
    </section>
  );
}

