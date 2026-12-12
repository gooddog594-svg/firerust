import os
import statistics
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil

ready = threading.Event()


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if self.path == "/rendered":
            ready.set()
            return
        if self.path == "/":
            self.wfile.write(b"""<!doctype html><title>FireRust test</title>
              <main style="display:grid;width:200px;grid-template-columns:1fr 1fr">
                <span>FireRust</span><span>Test</span>
              </main><script>
              if(document.querySelector('span').offsetWidth === 100)
                requestAnimationFrame(() => fetch('/rendered'));
              </script>""")


def processes(folder):
    for proc in psutil.process_iter(["exe"]):
        if proc.info["exe"] and Path(proc.info["exe"]).is_relative_to(folder):
            yield proc


def sample(folder):
    memory = cpu = 0
    for proc in processes(folder):
        try:
            times = proc.cpu_times()
            cpu += times.user + times.system
            memory += proc.memory_info().private
        except psutil.NoSuchProcess:
            continue
    return memory / 1048576, cpu


def check(folder, url):
    ready.clear()
    subprocess.Popen([str(folder / "FireRust.exe"), url])
    try:
        if not ready.wait(40):
            raise RuntimeError(f"No layout callback from {folder.name}")
        time.sleep(8)
        names = {p.name().lower() for p in processes(folder)}
        print(folder.name, names, flush=True)
        if folder.name == "FireRustWebKit":
            assert "webkitwebprocess.exe" in names and "firefox.exe" not in names
        start = time.monotonic()
        _, before = sample(folder)
        samples = []
        for _ in range(8):
            time.sleep(2)
            memory, cpu = sample(folder)
            assert memory > 0
            samples.append(memory)
        percent = 100 * (cpu - before) / (time.monotonic() - start)
        print(f"RESULT {folder.name} privateMiB={statistics.median(samples):.1f} corePercent={percent:.2f}", flush=True)
    finally:
        for proc in processes(folder):
            try:
                proc.terminate()
            except psutil.NoSuchProcess:
                pass
        time.sleep(2)


if __name__ == "__main__":
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("This test requires a disposable GitHub-hosted runner.")
    apps = Path(os.environ["LOCALAPPDATA"]) / "Programs"
    with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for name in ("FireRustWebKit", "FireRust", "FireRust", "FireRustWebKit"):
            check(apps / name, f"http://127.0.0.1:{server.server_port}/")
        server.shutdown()

