"""Compare two FireRust configurations using the same installed Windows runtime."""
import argparse
import os
import re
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

SERVICE_PREFS = {
    "browser.uitour.enabled": False,
    "messaging-system.askForFeedback": False,
    "browser.smartwindow.autoTabGrouping.preloadModels": False,
    "browser.pagethumbnails.capturing_disabled": True,
    "browser.urlbar.suggest.topsites": False,
    "browser.urlbar.suggest.remotetab": False,
    "browser.urlbar.suggest.addons": False,
    "browser.urlbar.suggest.mdn": False,
    "browser.urlbar.suggest.temporal": False,
    "browser.urlbar.suggest.quickactions": False,
    "browser.urlbar.suggest.recentsearches": False,
    "browser.taskbar.lists.enabled": False,
    "browser.urlbar.quicksuggest.rustEnabled": False,
    "browser.urlbar.suggest.clipboard": False,
    "browser.urlbar.suggest.flightStatus": False,
    "browser.urlbar.suggest.market": False,
    "browser.urlbar.suggest.wikipedia": False,
    "browser.urlbar.suggest.amp": False,
    "browser.urlbar.suggest.realtimeOptIn": False,
    "browser.urlbar.suggest.importantDates": False,
    "browser.urlbar.suggest.sports": False,
}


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
    counters = {}
    process_count = 0
    for process in [root, *root.children(recursive=True)]:
        try:
            with process.oneshot():
                identity = (process.pid, process.create_time())
                private = process.memory_info().private
                times = process.cpu_times()
            memory += private
            counters[identity] = times.user + times.system
            process_count += 1
        except psutil.NoSuchProcess:
            continue
    return memory / 1048576, counters, process_count


def cpu_delta(previous, current, previous_wall):
    """Count observed CPU work without subtracting counters of exited processes."""
    total = 0.0
    for identity, counter in current.items():
        if identity in previous:
            total += max(0.0, counter - previous[identity])
        elif identity[1] >= previous_wall:
            total += max(0.0, counter)
    return total


def sample_window(root, seconds):
    start = time.monotonic()
    previous_wall = time.time()
    _, previous, _ = sample(root)
    memory = []
    cpu = 0.0
    peak_processes = 0
    for _ in range(seconds // 2):
        time.sleep(2)
        wall = time.time()
        private, current, process_count = sample(root)
        memory.append(private)
        peak_processes = max(peak_processes, process_count)
        cpu += cpu_delta(previous, current, previous_wall)
        previous, previous_wall = current, wall
    return statistics.median(memory), max(memory), peak_processes, 100 * cpu / (time.monotonic() - start)


def measure(url, baseline, profile, compare_services=False):
    options = webdriver.FirefoxOptions()
    options.binary_location = os.environ.get("FIRERUST_BROWSER") or str(
        Path(os.environ["LOCALAPPDATA"]) / "Programs/FireRust/runtime/firefox.exe")
    options.add_argument("-headless")
    chrome = profile / "chrome"
    chrome.mkdir()
    # Match the installed FireRust profile: the installer seeds prefs.js from
    # browser-defaults.js. Gecko's default branch alone is not sufficient.
    defaults_file = Path("browser-defaults.js")
    if not defaults_file.is_file():
        raise FileNotFoundError("browser-defaults.js is required for an accurate profile")
    user_prefs = re.sub(r"(?m)^pref\(", "user_pref(", defaults_file.read_text(encoding="utf-8"))
    (profile / "prefs.js").write_text(user_prefs, encoding="utf-8")
    style = Path("previous-tab.css" if baseline and not compare_services else "userContent.css")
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
    if compare_services:
        # Identical tab styling and runtime in both arms; isolate the new defaults.
        for name, value in SERVICE_PREFS.items():
            options.set_preference(name, not value if baseline else value)
    service = Service(service_args=["--allow-system-access"])
    startup_started = time.monotonic()
    with webdriver.Firefox(options=options, service=service) as browser:
        startup_ms = (time.monotonic() - startup_started) * 1000
        print(f"Startup test baseline={baseline} elapsedMs={startup_ms:.1f}", flush=True)
        root = psutil.Process(browser.capabilities["moz:processID"])
        if compare_services:
            with browser.context("chrome"):
                actual = browser.execute_script(
                    "return arguments[0].map(name => Services.prefs.getBoolPref(name))",
                    list(SERVICE_PREFS),
                )
            assert actual == [not value if baseline else value for value in SERVICE_PREFS.values()]
            with browser.context("chrome"):
                preserved = browser.execute_script("""
                    return [
                        "browser.urlbar.suggest.history",
                        "browser.urlbar.suggest.bookmark",
                        "browser.urlbar.suggest.openpage",
                        "browser.urlbar.suggest.engines",
                        "browser.tabs.unloadOnLowMemory",
                        "privacy.trackingprotection.enabled",
                        "browser.sessionstore.restore_on_demand",
                    ].map(name => Services.prefs.getBoolPref(name));
                """)
            assert preserved == [True] * 7, f"Core browser features changed: {preserved}"
            with browser.context("chrome"):
                policy_ints = browser.execute_script("""
                    return [
                        "browser.cache.memory.capacity",
                        "browser.sessionhistory.max_total_viewers",
                        "dom.ipc.processCount.webIsolated",
                        "dom.timeout.throttling_delay",
                        "dom.timeout.background_budget_regeneration_rate",
                        "dom.min_background_timeout_value",
                        "browser.sessionstore.interval",
                    ].map(name => Services.prefs.getIntPref(name));
                """)
            assert policy_ints == [4096, 0, 1, 5000, 750, 10000, 30000], (
                f"FireRust enterprise policy preferences were not applied: {policy_ints}"
            )
            print("Preserved history, bookmarks, Google search, tracking protection and all policy resource limits.", flush=True)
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
        memory, peak, processes, cpu = sample_window(root, 24)
        print(f"Timer test baseline={baseline} phase=newtabs privateMiB={memory:.1f} peakPrivateMiB={peak:.1f} processes={processes} corePercent={cpu:.2f}", flush=True)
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
            memory, peak, processes, cpu = sample_window(root, 24)
            print(f"Timer test baseline={baseline} phase={phase} privateMiB={memory:.1f} peakPrivateMiB={peak:.1f} processes={processes} corePercent={cpu:.2f}", flush=True)
        if compare_services:
            # Exercise the optional providers rather than measuring only page timers.
            from selenium.webdriver.common.keys import Keys
            browser.switch_to.window(tabs[0])
            with browser.context("chrome"):
                bar = browser.find_element("id", "urlbar-input")
                for query in ("weather", "python", "calendar", "mozilla", "local"):
                    bar.send_keys(Keys.CONTROL, "l")
                    bar.send_keys(query)
                    time.sleep(1)
                    bar.send_keys(Keys.ESCAPE)
                bar.send_keys(Keys.CONTROL, "l")
                bar.send_keys("local")
                memory, peak, processes, cpu = sample_window(root, 24)
                print(f"Timer test baseline={baseline} phase=urlbar privateMiB={memory:.1f} peakPrivateMiB={peak:.1f} processes={processes} corePercent={cpu:.2f}", flush=True)
                bar.send_keys(Keys.ESCAPE)
        browser.switch_to.window(tabs[1])
        browser.back()
        assert browser.current_url == url + "idle/0"
        browser.forward()
        assert browser.current_url == url + "busy/0"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-services", action="store_true",
                        help="Compare optional services with identical current tab CSS")
    args = parser.parse_args()
    print(f"Comparison: {'optional services' if args.compare_services else 'tab style'}", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for baseline in [True, False, False, True]:
                with tempfile.TemporaryDirectory() as profile:
                    measure(f"http://127.0.0.1:{server.server_port}/", baseline, Path(profile), args.compare_services)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
