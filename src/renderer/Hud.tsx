import { useEffect, useState } from "react";
import type { WorkerEvent } from "@shared/types";

interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
}

export function Hud() {
  const [logs, setLogs] = useState<LogEntry[]>([]);

  useEffect(() => {
    let disposed = false;

    if (!window.hbzz) {
      return;
    }

    const unsubscribe = window.hbzz.onWorkerEvent((event: WorkerEvent) => {
      const payload = event.payload as { level?: string; message?: string };
      const message = payload.message ?? JSON.stringify(event.payload);
      const level = payload.level ?? event.type;
      
      // Filter out some noisy events if necessary, or just show logs and errors
      if (["log", "error", "phase", "matchDecision", "success"].includes(event.type)) {
        setLogs((prev) => {
          return [{ timestamp: event.timestamp, level, message }, ...prev].slice(0, 10);
        });
      }
    });

    return () => {
      disposed = true;
      unsubscribe();
    };
  }, []);

  return (
    <div style={{
      width: "100vw",
      height: "100vh",
      padding: "10px",
      boxSizing: "border-box",
      backgroundColor: "rgba(0, 0, 0, 0.7)",
      color: "#00ff00",
      fontFamily: "monospace",
      fontSize: "12px",
      overflow: "hidden",
      display: "flex",
      flexDirection: "column-reverse",
      pointerEvents: "none",
      userSelect: "none"
    }}>
      {logs.map((log, i) => (
        <div key={i} style={{ marginBottom: "4px", wordWrap: "break-word" }}>
          [{new Date(log.timestamp).toLocaleTimeString()}] [{log.level}] {log.message}
        </div>
      ))}
    </div>
  );
}