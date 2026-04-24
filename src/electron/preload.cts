import { contextBridge, ipcRenderer } from "electron";
import type {
  AppConfig,
  BoundWindowInfo,
  ConfigBootstrap,
  HbzzApi,
  WorkerEvent
} from "../shared/types.js";

const api: HbzzApi = {
  getConfig: () => ipcRenderer.invoke("config:get"),
  saveConfig: (config) => ipcRenderer.invoke("config:save", config),
  bindCurrentWindow: () => ipcRenderer.invoke("run:bind-window") as Promise<BoundWindowInfo>,
  startRun: (config) => ipcRenderer.invoke("run:start", config),
  pauseRun: () => ipcRenderer.invoke("run:pause"),
  resumeRun: () => ipcRenderer.invoke("run:resume"),
  stopRun: () => ipcRenderer.invoke("run:stop"),
  openLogDirectory: () => ipcRenderer.invoke("app:open-log-directory"),
  onWorkerEvent: (callback) => {
    const listener = (_event: Electron.IpcRendererEvent, payload: WorkerEvent) => {
      callback(payload);
    };
    ipcRenderer.on("worker:event", listener);
    return () => ipcRenderer.removeListener("worker:event", listener);
  }
};

contextBridge.exposeInMainWorld("hbzz", api);
