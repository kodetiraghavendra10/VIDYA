import { spawn } from "node:child_process";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const frontendDir = path.join(rootDir, "frontend");
const isWin = process.platform === "win32";

const pythonBin = isWin
  ? path.join(rootDir, "backend", ".venv", "Scripts", "python.exe")
  : path.join(rootDir, "backend", ".venv", "bin", "python");
const viteBin = path.join(frontendDir, "node_modules", "vite", "bin", "vite.js");

function isPortOpen(port, host = "127.0.0.1") {
  return new Promise((resolve) => {
    const socket = net.createConnection({ port, host });
    socket.setTimeout(500);
    socket.once("connect", () => {
      socket.destroy();
      resolve(true);
    });
    socket.once("timeout", () => {
      socket.destroy();
      resolve(false);
    });
    socket.once("error", () => {
      socket.destroy();
      resolve(false);
    });
  });
}

async function waitForPort(port, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (await isPortOpen(port)) return true;
    await new Promise((r) => setTimeout(r, 250));
  }
  return false;
}

const children = [];
let shuttingDown = false;

function cleanup(exitCode = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const child of children) {
    try {
      if (child.exitCode === null && !child.killed) {
        child.kill("SIGTERM");
      }
    } catch {
      // Ignore already-exited child errors
    }
  }
  setTimeout(() => process.exit(exitCode), 250);
}

process.on("SIGINT", () => cleanup(0));
process.on("SIGTERM", () => cleanup(0));

async function main() {
  const backendUp = await isPortOpen(8000);
  if (backendUp) {
    console.log("[VidyaGuide] Backend already running on http://127.0.0.1:8000");
  } else {
    console.log("[VidyaGuide] Starting FastAPI backend on http://127.0.0.1:8000 ...");
    const backend = spawn(
      pythonBin,
      [
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        "backend",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
      ],
      { cwd: rootDir, stdio: "inherit" }
    );
    backend.on("error", (err) => {
      console.error("[VidyaGuide] Failed to start backend:", err.message);
    });
    backend.on("exit", (code) => {
      if (!shuttingDown && code !== 0) {
        console.error(`[VidyaGuide] Backend exited unexpectedly with code ${code}`);
      }
    });
    children.push(backend);

    const ready = await waitForPort(8000, 15000);
    if (ready) {
      console.log("[VidyaGuide] Backend is ready on http://127.0.0.1:8000");
    } else {
      console.warn("[VidyaGuide] Backend did not open port 8000 within 15s; starting Vite anyway.");
    }
  }

  const frontendUp = await isPortOpen(5173, "localhost");
  if (frontendUp) {
    console.log("[VidyaGuide] Frontend already running on http://localhost:5173");
    if (children.length === 0) process.exit(0);
    return;
  }

  console.log("[VidyaGuide] Starting Vite frontend on http://localhost:5173 ...");
  const frontend = spawn(
    process.execPath,
    [viteBin, "--port", "5173", "--host", "localhost"],
    { cwd: frontendDir, stdio: "inherit" }
  );
  frontend.on("error", (err) => {
    console.error("[VidyaGuide] Failed to start Vite:", err.message);
    cleanup(1);
  });
  frontend.on("exit", (code) => {
    if (!shuttingDown) {
      cleanup(code ?? 0);
    }
  });
  children.push(frontend);
}

main();
