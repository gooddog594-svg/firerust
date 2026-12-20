"""Compare two FireRust configurations using the same installed Windows runtime."""
import os
import statistics
import struct
import tempfile
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait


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
    memory = 0
    cpu = {}
    for process in [root, *root.children(recursive=True)]:
        try:
            memory += process.memory_info().private
            times = process.cpu_times()
            cpu[process.pid, process.create_time()] = times.user + times.system
        except psutil.NoSuchProcess:
            continue
    return memory / 1048576, cpu


def sample_window(root, seconds):
    start = time.monotonic()
    _, before = sample(root)
    used = 0.0
    memory = []
    for _ in range(seconds // 2):
        time.sleep(2)
        private, cpu = sample(root)
        # Exiting processes must not subtract their lifetime CPU from the sample.
        # Work between a process's last observation and exit remains unobserved.
        used += sum(max(0.0, value - before.get(key, 0.0)) for key, value in cpu.items())
        before = cpu
        memory.append(private)
    return statistics.median(memory), 100 * used / (time.monotonic() - start)


def measure(url, baseline, profile):
    options = webdriver.FirefoxOptions()
    options.binary_location = str(Path(os.environ["LOCALAPPDATA"]) / "Programs/FireRust/runtime/firefox.exe")
    options.add_argument("-headless")
    chrome = profile / "chrome"
    chrome.mkdir()
    style = Path("previous-tab.css" if baseline else "userContent.css")
    (chrome / "userContent.css").write_bytes(style.read_bytes())
    options.add_argument("-profile")
    options.add_argument(str(profile))
    options.set_preference("toolkit.legacyUserProfileCustomizations.stylesheets", True)
    options.set_preference("browser.newtabpage.enabled", False)
    options.set_preference("browser.startup.homepage.abouthome_cache.enabled", False)
    options.set_preference("browser.places.speculativeConnect.enabled", False)
    options.set_preference("browser.urlbar.quicksuggest.online.enabled", False)
    options.set_preference("image.mem.surfacecache.min_expiration_ms", 10000)
    options.set_preference("image.mem.surfacecache.size_factor", 8)
    options.set_preference("javascript.options.compact_on_user_inactive_delay", 15000)
    service = Service(service_args=["--allow-system-access"])
    with webdriver.Firefox(options=options, service=service) as browser:
        root = psutil.Process(browser.capabilities["moz:processID"])
        tabs = [browser.current_window_handle]
        browser.get("about:blank")
        for _ in range(8):
            with browser.context("chrome"):
                browser.execute_script("window.gBrowser.selectedTab = window.gBrowser.addTrustedTab('about:newtab');")
            opened = WebDriverWait(browser, 10).until(lambda d: set(d.window_handles) - set(tabs))
            tabs.append(opened.pop())
            browser.switch_to.window(tabs[-1])
        time.sleep(3)
        nodes = browser.execute_script("return document.querySelectorAll('*').length")
        print(f"New tab baseline={baseline} nodes={nodes}", flush=True)
        assert 0 < nodes <= 10
        memory, cpu = sample_window(root, 24)
        print(f"Timer test baseline={baseline} phase=newtabs privateMiB={memory:.1f} corePercent={cpu:.2f}", flush=True)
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
            time.sleep(5)
            memory, cpu = sample_window(root, 24)
            print(f"Timer test baseline={baseline} phase={phase} privateMiB={memory:.1f} corePercent={cpu:.2f}", flush=True)
        browser.switch_to.window(tabs[1])
        browser.back()
        assert browser.current_url == url + "idle/0"
        browser.forward()
        assert browser.current_url == url + "busy/0"


def measure_images(url, baseline, profile, warmup=False):
    import shutil
    installed = os.getenv("FIRERUST_INSTALLED_EXPIRY")
    if installed:
        package = Path(os.environ["LOCALAPPDATA"]) / "Programs/FireRust"
    else:
        package = Path("source/FireRust").resolve()
        shutil.copytree(package / "profile", profile, dirs_exist_ok=True)
    options = webdriver.FirefoxOptions()
    options.binary_location = str(package / "runtime/firefox.exe")
    for arg in ("-headless", "-profile", str(profile)):
        options.add_argument(arg)
    limited = os.getenv("FIRERUST_CAP")
    expiry = 10000 if baseline or limited else int(installed or 3000)
    if limited and not baseline:
        options.set_preference("image.mem.surfacecache.max_size_kb", int(limited))
    if not (installed and baseline):
        options.set_preference("image.mem.surfacecache.min_expiration_ms", expiry)
    options.set_preference("image.mem.surfacecache.size_factor", 8)
    options.set_preference("javascript.options.compact_on_user_inactive_delay", 15000)
    with webdriver.Firefox(options=options, service=Service(service_args=["--allow-system-access"])) as browser:
        with browser.context("chrome"):
            assert browser.execute_script("return Services.prefs.getIntPref('image.mem.surfacecache.min_expiration_ms')") == expiry
            cap = browser.execute_script("return Services.prefs.getIntPref('image.mem.surfacecache.max_size_kb', -1)")
            if limited and not baseline:
                assert cap == int(limited)
        root = psutil.Process(browser.capabilities["moz:processID"])
        first = browser.current_window_handle
        tabs = []
        def decode():
            assert browser.execute_async_script("""
                const done = arguments[0], img = document.images[0];
                img.decode().then(() => requestAnimationFrame(() => requestAnimationFrame(
                    () => done(img.naturalWidth === 1600 && !document.hidden))), () => done(false));
            """)
        if limited:
            browser.get((package / "home/home.html").as_uri())
            time.sleep(60 if warmup else 30)
            idle, idlecpu = sample_window(root, 10)
            print(f"{cap=} {idle=:.1f} {idlecpu=:.2f}", flush=True)
        for i in range(8 if limited else 12):
            browser.switch_to.new_window("tab")
            tabs.append(browser.current_window_handle)
            browser.get(f"{url}history/{i}")
            decode()
        browser.switch_to.window(first)
        time.sleep(5)
        early, cpu1 = sample_window(root, 8)
        late, cpu2 = sample_window(root, 12)
        if limited:
            sustained, sustained_cpu = sample_window(root, 30)
            print(f"{cap=} {sustained=:.1f} {sustained_cpu=:.2f}", flush=True)
        _, before_switch = sample(root)
        delays = []
        for tab in tabs:
            start = time.monotonic()
            browser.switch_to.window(tab)
            decode()
            delays.append((time.monotonic() - start) * 1000)
        _, after_switch = sample(root)
        switch_cpu_ms = 1000 * sum(max(0, value - before_switch.get(key, 0))
                                   for key, value in after_switch.items())
        label = "WARMUP" if warmup else "RESULT"
        print(f"{label} {cap=} {expiry=} switchCPUms={switch_cpu_ms:.1f} early={early:.1f} late={late:.1f} "
              f"cpu={0.4*cpu1+0.6*cpu2:.2f} returnMs={statistics.median(delays):.1f} "
              f"maxMs={max(delays):.1f}", flush=True)


def measure_feeds(profile, baseline, warmup=False):
    import shutil
    package = Path("source/FireRust").resolve()
    shutil.copytree(package / "profile", profile, dirs_exist_ok=True)
    options = webdriver.FirefoxOptions()
    options.binary_location = str(package / "runtime/firefox.exe")
    for arg in ("-headless", "-profile", str(profile)):
        options.add_argument(arg)
    for key, value in [("image.mem.surfacecache.min_expiration_ms", 10000),
                       ("image.mem.surfacecache.size_factor", 8),
                       ("javascript.options.compact_on_user_inactive_delay", 15000)]:
        options.set_preference(key, value)
    prefix = "browser.newtabpage.activity-stream."
    names = [prefix + name for name in ("feeds.system.topsites", "feeds.system.topstories",
                                        "feeds.system.highlights", "feeds.telemetry", "telemetry")]
    isolated = os.getenv("FIRERUST_FEEDS") == "telemetry"
    if isolated:
        names = [prefix + "telemetry"]
    if not baseline:
        for key in names:
            options.set_preference(key, False)
    with webdriver.Firefox(options=options, service=Service(service_args=["--allow-system-access"])) as driver:
        root = psutil.Process(driver.capabilities["moz:processID"])
        driver.get((package / "home/home.html").as_uri())
        if isolated:
            time.sleep(30)
        with driver.context("chrome"):
            values = driver.execute_script("""
                return arguments[0].map(k => Services.prefs.getPrefType(k) === 128
                  ? Services.prefs.getBoolPref(k) : null);
            """, names)
            if not baseline:
                assert values == [False] * len(names)
        if not isolated:
            time.sleep(12)
        idle, idle_cpu = sample_window(root, 20)
        for i in range(8):
            handles = set(driver.window_handles)
            with driver.context("chrome"):
                driver.execute_script("gBrowser.selectedTab = gBrowser.addTrustedTab('about:newtab');")
            opened = WebDriverWait(driver, 10).until(lambda d: set(d.window_handles) - handles)
            driver.switch_to.window(opened.pop())
        time.sleep(15 if isolated else 5)
        assert driver.execute_script("return document.scripts.length === 0 && getComputedStyle(document.documentElement,'::before').backgroundImage.includes('gradient')")
        tabs, tabs_cpu = sample_window(root, 20)
        label = "WARMUP" if warmup else "RESULT"
        print(f"{label} {baseline=} {values=} idle={idle:.1f} cpu={idle_cpu:.2f} tabs={tabs:.1f} tabsCPU={tabs_cpu:.2f}", flush=True)


if os.getenv("FIRERUST_FEEDS"):
    order = [True, True, False, False, True]
    if os.getenv("FIRERUST_FEEDS") == "telemetry":
        order = [True, False, True, True, False]
    for index, baseline in enumerate(order):
        with tempfile.TemporaryDirectory() as profile:
            measure_feeds(Path(profile), baseline, index == 0)
    raise SystemExit(0)


with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    if os.getenv("FIRERUST_INSTALLED_EXPIRY"):
        import shutil
        source = Path(os.environ["LOCALAPPDATA"]) / "FireRust/profile"
        assert (source / "prefs.js").is_file()
        for index, arm in enumerate("ABBA" + "BAABABBA"):
            with tempfile.TemporaryDirectory() as tmp:
                profile = Path(tmp) / "profile"
                shutil.copytree(source, profile)
                measure_images(url, arm == "A", profile, warmup=index < 4)
        server.shutdown()
        raise SystemExit(0)
    order = [True, False, False, True]
    if os.getenv("FIRERUST_IMAGES"):
        with tempfile.TemporaryDirectory() as profile:
            measure_images(url, True, Path(profile), warmup=True)
        if os.getenv("FIRERUST_REVERSE"):
            order = [not value for value in order]
    if os.getenv("FIRERUST_CAP"):
        order += [not x for x in order]
    for baseline in order:
        with tempfile.TemporaryDirectory() as profile:
            trial = measure_images if os.getenv("FIRERUST_IMAGES") else measure
            trial(url, baseline, Path(profile))
    server.shutdown()
