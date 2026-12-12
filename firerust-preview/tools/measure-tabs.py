"""Compare two FireRust configurations using the same installed Windows runtime."""
import os
import statistics
import struct
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil
from selenium import webdriver


def test_image():
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    header = struct.pack(">IIBBBBB", 1600, 1000, 8, 2, 0, 0, 0)
    row = b"\0" + bytes(range(240)) * 20
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(row * 1000)) + chunk(b"IEND", b""))


IMAGE = test_image()


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        if self.path.endswith(".png"):
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(IMAGE)
            return
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<!doctype html><title>Local tab test</title>")
        if self.path.startswith("/history/"):
            self.wfile.write(f'<img src="{self.path}.png">'.encode())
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
    # Both temporary profiles use the same installed image cache defaults.
    options.set_preference("image.mem.surfacecache.min_expiration_ms", 10000)
    options.set_preference("image.mem.surfacecache.size_factor", 8)
    if baseline:
        options.set_preference("browser.cache.memory.capacity", 8192)
        options.set_preference("dom.min_background_timeout_value", 6000)
        options.set_preference("network.dns.disablePrefetch", False)
        options.set_preference("network.http.speculative-parallel-limit", 6)
        options.set_preference("browser.sessionstore.max_tabs_undo", 25)
        options.set_preference("browser.sessionstore.max_windows_undo", 3)
        options.set_preference("browser.tabs.min_inactive_duration_before_unload", 300000)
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
                    assert browser.execute_async_script("""
                        const done = arguments[0];
                        document.images[0].decode().then(() => done(true), () => done(false));
                    """)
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

