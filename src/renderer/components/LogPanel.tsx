interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
}

interface LogPanelProps {
  entries: LogEntry[];
}

export function LogPanel({ entries }: LogPanelProps) {
  return (
    <section className="glass-card log-card">
      <div className="section-header">
        <div>
          <p className="eyebrow">运行日志</p>
          <h3>最近事件</h3>
        </div>
        <span className="pill">{entries.length}</span>
      </div>
      <div className="log-list">
        {entries.length === 0 ? <p className="muted">等待事件...</p> : null}
        {entries.map((entry, index) => (
          <article className="log-entry" key={`${entry.timestamp}-${index}`}>
            <div className="log-meta">
              <span>{entry.level}</span>
              <time>{new Date(entry.timestamp).toLocaleTimeString()}</time>
            </div>
            <p>{entry.message}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

