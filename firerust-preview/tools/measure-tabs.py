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
        self.wfile.write(b"<!doctype html><title>Local tab test</title>")
        self.wfile.write(b"<article><h2>Local article</h2><p>Sample page content.</p></article>" * 500)
        if not self.path.startswith("/busy/"):
            return
        self.wfile.write(b"""<script>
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
        options.set_preference("browser.cache.memory.capacity", 12288)
        options.set_preference("browser.sessionhistory.max_total_viewers", 2)
        options.set_preference("dom.min_background_timeout_value", 4000)
        options.set_preference("dom.timeout.background_budget_regeneration_rate", 250)
    with webdriver.Firefox(options=options) as browser:
        root = psutil.Process(browser.capabilities["moz:processID"])
        for _ in range(8):
            browser.switch_to.new_window("tab")
        tabs = browser.window_handles
        for phase in ("idle", "busy"):
            for index, tab in enumerate(tabs[1:]):
                browser.switch_to.window(tab)
                if phase == "idle":
                    browser.get(f"{url}history/{index}")
                browser.get(f"{url}{phase}/{index}")
            browser.switch_to.window(tabs[0])
            time.sleep(10)
            memory, cpu = sample_window(root, 20)
            print(f"Timer test baseline={baseline} phase={phase} privateMiB={memory:.1f} corePercent={cpu:.2f}", flush=True)
        browser.switch_to.window(tabs[1])
        browser.back()
        assert browser.current_url == url + "idle/0"
        browser.forward()
        assert browser.current_url == url + "busy/0"


with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for baseline in [True, False, False, True]:
        measure(f"http://127.0.0.1:{server.server_port}/", baseline)
    server.shutdown()

