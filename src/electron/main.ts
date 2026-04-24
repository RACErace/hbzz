import path from "node:path";
import { fileURLToPath } from "node:url";
import { app, BrowserWindow, ipcMain, shell, screen } from "electron";
import type { AppConfig, WorkerEvent } from "../shared/types.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
import {
  loadCatalog,
  loadConfig,
  makeBootstrap,
  resolveAppPaths,
  saveConfig
} from "./config.js";
import { FileLogger } from "./logger.js";
import { WorkerManager } from "./workerManager.js";

let mainWindow: BrowserWindow | null = null;
let hudWindow: BrowserWindow | null = null;
const paths = resolveAppPaths();
const logger = new FileLogger(paths.logDir);
const catalog = loadCatalog(paths);
let config = loadConfig(paths);
const workerManager = new WorkerManager(paths, logger);

function forwardWorkerEvent(event: WorkerEvent): void {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("worker:event", event);
  }
  if (hudWindow && !hudWindow.isDestroyed()) {
    hudWindow.webContents.send("worker:event", event);
  }
}

workerManager.on("event", (event: WorkerEvent) => {
  logger.write(`[ipc-event] ${event.type}`);
  forwardWorkerEvent(event);
});

function getDevServerUrl(): string {
  const rawUrl = process.env.VITE_DEV_SERVER_URL ?? "http://127.0.0.1:5173";
  const trimmedUrl = rawUrl.trim();
  const normalizedUrl = (trimmedUrl || "http://127.0.0.1:5173").replace(/\/+$/, "");
  if (rawUrl !== normalizedUrl) {
    logger.write(`Normalized VITE_DEV_SERVER_URL from "${rawUrl}" to "${normalizedUrl}"`);
  }
  return normalizedUrl;
}

function createWindow(): BrowserWindow {
  const window = new BrowserWindow({
    width: 1480,
    height: 980,
    minWidth: 1180,
    minHeight: 760,
    show: false,
    backgroundColor: config.theme === "dark" ? "#101729" : "#edf3ff",
    autoHideMenuBar: true,
    title: "HBZZ Starter",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  const devServerUrl = getDevServerUrl();
  if (app.isPackaged) {
    window.loadFile(path.join(app.getAppPath(), "dist", "index.html")).catch((error) => {
      logger.write(`Failed to load packaged UI: ${String(error)}`);
    });
  } else {
    window.loadURL(devServerUrl).catch((error) => {
      logger.write(`Failed to load dev UI: ${String(error)}`);
    });
    // window.webContents.openDevTools({ mode: "detach" }); // 调试工具已关闭
  }

  window.once("ready-to-show", () => {
    window.show();
  });

  return window;
}

function createHudWindow(): void {
  if (hudWindow && !hudWindow.isDestroyed()) {
    return;
  }
  
  const display = screen.getPrimaryDisplay();
  const width = 400;
  const height = 250;
  
  hudWindow = new BrowserWindow({
    width,
    height,
    x: display.bounds.width - width - 20,
    y: 20,
    show: false,
    transparent: true,
    frame: false,
    hasShadow: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  // Make the window ignore mouse events so the user can click through it onto the game
  hudWindow.setIgnoreMouseEvents(true, { forward: true });

  const devServerUrl = getDevServerUrl();
  if (app.isPackaged) {
    hudWindow.loadFile(path.join(app.getAppPath(), "dist", "index.html"), { hash: "/hud" }).catch(e => logger.write(String(e)));
  } else {
    hudWindow.loadURL(`${devServerUrl}/#/hud`).catch(e => logger.write(String(e)));
  }

  // Force show to ensure it's visible, handle ready-to-show just in case
  hudWindow.showInactive();
}

app.whenReady().then(() => {
  mainWindow = createWindow();

  ipcMain.handle("config:get", async () => {
    return makeBootstrap(paths, catalog, config, workerManager.getSnapshot());
  });

  ipcMain.handle("config:save", async (_, nextConfig: AppConfig) => {
    config = saveConfig(paths, nextConfig);
    return makeBootstrap(paths, catalog, config, workerManager.getSnapshot());
  });

  ipcMain.handle("run:bind-window", async () => {
    return workerManager.bindCurrentWindow(config.windowTitleHint, config.ocrDevice);
  });

  ipcMain.handle("run:start", async (_, nextConfig: AppConfig) => {
    config = saveConfig(paths, nextConfig);
    if (mainWindow && !mainWindow.isMinimized()) {
      mainWindow.minimize();
    }
    createHudWindow();
    await workerManager.startRun(config);
  });

  ipcMain.handle("run:pause", async () => {
    await workerManager.pauseRun();
  });

  ipcMain.handle("run:resume", async () => {
    await workerManager.resumeRun();
  });

  ipcMain.handle("run:stop", async () => {
    if (hudWindow && !hudWindow.isDestroyed()) {
      hudWindow.close();
      hudWindow = null;
    }
    await workerManager.stopRun();
  });

  ipcMain.handle("app:open-log-directory", async () => {
    await shell.openPath(paths.logDir);
  });

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      mainWindow = createWindow();
    }
  });
}).catch((error) => {
  logger.write(`App bootstrap failed: ${String(error)}`);
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  workerManager.dispose();
  logger.close();
});
