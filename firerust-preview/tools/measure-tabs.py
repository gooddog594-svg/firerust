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


def measure(url, baseline):
    options = webdriver.FirefoxOptions()
    options.binary_location = str(Path(os.environ["LOCALAPPDATA"]) / "Programs/FireRust/runtime/firefox.exe")
    options.add_argument("-headless")
    if baseline:
        options.set_preference("browser.cache.memory.capacity", 16384)
        options.set_preference("browser.sessionhistory.max_total_viewers", 3)
        options.set_preference("dom.min_background_timeout_value", 2000)
        options.set_preference("dom.ipc.processCount.webIsolated", 4)
    with webdriver.Firefox(options=options) as browser:
        root = psutil.Process(browser.capabilities["moz:processID"])
        for index in range(8):
            browser.get(url + str(index))
            browser.switch_to.new_window("tab")
        browser.get("about:blank")
        time.sleep(8)
        start = time.monotonic()
        _, before = sample(root)
        memory = []
        for _ in range(10):
            time.sleep(2)
            private, cpu = sample(root)
            memory.append(private)
        return statistics.median(memory), 100 * (cpu - before) / (time.monotonic() - start)


with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for baseline in [True, False, False, True]:
        memory, cpu = measure(f"http://127.0.0.1:{server.server_port}/", baseline)
        print(f"Timer test baseline={baseline} privateMiB={memory:.1f} corePercent={cpu:.2f}", flush=True)
    server.shutdown()

