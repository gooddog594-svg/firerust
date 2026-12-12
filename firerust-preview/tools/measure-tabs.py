"""Compare two FireRust configurations using the same installed Windows runtime."""
import os
import statistics
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil
from selenium import webdriver


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><title>Local timer test</title>
        <script>
        setInterval(() => {
            const end = performance.now() + 15;
            while (performance.now() < end) Math.sqrt(performance.now());
        }, 500);
        </script>""")

    def log_message(self, *args):
        pass


def sample(root):
    memory = cpu = 0
    for process in [root, *root.children(recursive=True)]:
        try:
            memory += process.memory_info().private
            times = process.cpu_times()
            cpu += times.user + times.system
        except psutil.NoSuchProcess:
            continue
    return memory / 1048576, cpu


def sample_window(root, seconds):
    start = time.monotonic()
    _, before = sample(root)
    memory = []
    for _ in range(seconds // 2):
        time.sleep(2)
        private, cpu = sample(root)
        memory.append(private)
    return statistics.median(memory), 100 * (cpu - before) / (time.monotonic() - start)


def measure(url, baseline):
    options = webdriver.FirefoxOptions()
    options.binary_location = str(Path(os.environ["LOCALAPPDATA"]) / "Programs/FireRust/runtime/firefox.exe")
    options.add_argument("-headless")
    if baseline:
        options.set_preference("dom.ipc.processCount.webIsolated", 2)
        options.set_preference("dom.timeout.throttling_delay", 30000)
        options.set_preference("dom.timeout.background_budget_regeneration_rate", 100)
    with webdriver.Firefox(options=options) as browser:
        root = psutil.Process(browser.capabilities["moz:processID"])
        for index in range(8):
            browser.get(url + str(index))
            browser.switch_to.new_window("tab")
        browser.get("about:blank")
        time.sleep(8)
        for phase in ("early", "settled"):
            if phase == "settled":
                time.sleep(10)
            memory, cpu = sample_window(root, 20)
            print(f"Timer test baseline={baseline} phase={phase} privateMiB={memory:.1f} corePercent={cpu:.2f}", flush=True)
        browser.switch_to.window(browser.window_handles[0])
        assert browser.title == "Local timer test"


with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for baseline in [True, False, False, True]:
        measure(f"http://127.0.0.1:{server.server_port}/", baseline)
    server.shutdown()

