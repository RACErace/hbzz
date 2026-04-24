import fs from "node:fs";
import path from "node:path";

export class FileLogger {
  private readonly stream: fs.WriteStream;

  constructor(logDir: string) {
    fs.mkdirSync(logDir, { recursive: true });
    const filename = `hbzz-${new Date().toISOString().replace(/[:.]/g, "-")}.log`;
    this.stream = fs.createWriteStream(path.join(logDir, filename), {
      flags: "a",
      encoding: "utf8"
    });
  }

  public write(message: string): void {
    this.stream.write(`[${new Date().toISOString()}] ${message}\n`);
  }

  public close(): void {
    this.stream.end();
  }
}

