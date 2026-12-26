"""Check logo paint on a disposable Windows runner, without WebDriver.

Compare the previously shipped Home + stylesheet against the fresh install.
Keep the installed runtime and profile fixed. With --compare-previous,
switch only the installed launcher and its application defaults. With
--compare-installed, switch the installed launcher as well as Home and CSS.
"""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import statistics
import sys
import subprocess
import time

import psutil
from PIL import ImageGrab

if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or not __debug__:
    raise RuntimeError("Requires a disposable GitHub-hosted runner with assertions on")

local = Path(os.environ["LOCALAPPDATA"])
app = local / "Programs/FireRust"
runtime = app / "runtime"
profile = local / "FireRust/profile"
prefs = profile / "prefs.js"
user = ctypes.windll.user32
user.SetProcessDPIAware()
user.FindWindowW.restype = wintypes.HWND
user.GetForegroundWindow.restype = wintypes.HWND


def snapshot():
    """Sample all installed runtime processes, including children after reparenting."""
    private = 0
    cpu = {}
    for proc in psutil.process_iter(["exe"]):
        try:
            path = proc.info["exe"]
            if not path or not Path(path).is_relative_to(runtime):
                continue
            times = proc.cpu_times()
            private += proc.memory_info().private
            cpu[(proc.pid, proc.create_time())] = times.user + times.system
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return private / 1048576, cpu


def sample(paint_ms):
    # A faster logo shifts the original 3–10 s sample earlier. Also take
    # readings aligned to the launcher, so we can tell those windows apart.
    origin = time.perf_counter()
    offsets = set(range(3, 11))
    lead = paint_ms / 1000
    if lead < 3:
        offsets.update((3 - lead, 10 - lead))
    points = {}
    memory, counts = [], []
    previous = None
    used = 0
    for offset in sorted(offsets):
        time.sleep(max(0, origin + offset - time.perf_counter()))
        mib, cpu = snapshot()
        if not cpu:
            raise RuntimeError("Gecko exited while sampling")
        if previous is not None:
            used += sum(max(0, value - previous.get(key, 0)) for key, value in cpu.items())
        points[offset] = (time.perf_counter(), used)
        previous = cpu
        if offset in range(4, 11):
            memory.append(mib)
            counts.append(len(cpu))

    def percent(start, end):
        t0, cpu0 = points[start]
        t1, cpu1 = points[end]
        return 100 * (cpu1 - cpu0) / (t1 - t0)

    result = {
        "privateMiB": statistics.median(memory),
        "cpuPercent": percent(3, 10),
        "processes": statistics.median(counts),
        "liveCpuSeconds": sum(previous.values()),
    }
    if lead < 3:
        result["launchAlignedCpuPercent"] = percent(3 - lead, 10 - lead)
    return result


def kill_runtime():
    for pid, _ in snapshot()[1]:
        try:
            psutil.Process(pid).kill()
        except psutil.NoSuchProcess:
            pass
    for _ in range(50):
        if not snapshot()[1]:
            return
        time.sleep(.2)

def focus(hwnd):
    if user.GetForegroundWindow() != hwnd:
        user.keybd_event(18, 0, 0, 0)
        user.keybd_event(18, 0, 2, 0)
        user.SetForegroundWindow(hwnd)
    for _ in range(10):
        if user.GetForegroundWindow() == hwnd:
            return
        time.sleep(.03)
    raise RuntimeError("Browser did not gain focus")


def logo(hwnd):
    rect = wintypes.RECT()
    if not user.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    x = (rect.left + rect.right) // 2
    y = (rect.top + rect.bottom) // 2
    image = ImageGrab.grab((x - 180, y - 120, x + 180, y + 180)).resize((90, 75))
    return sum(r > 210 and g < 165 and b < 100 for r, g, b in image.getdata()) > 20


def launch(*, automate=False):
    env = os.environ.copy()
    env.pop("GH_TOKEN", None)
    assert "MOZ_MARIONETTE" not in env and "MOZ_HEADLESS" not in env
    if automate:
        # Only the local multi-tab benchmark opts into a driver connection.
        env["MOZ_MARIONETTE"] = "1"
    start = time.perf_counter()
    subprocess.run([app / "FireRust.exe"], env=env, timeout=10, check=True)
    while time.perf_counter() - start < 30:
        hwnd = user.FindWindowW("MozillaWindowClass", None)
        if hwnd and user.IsWindowVisible(hwnd):
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                browser = psutil.Process(pid.value)
                if Path(browser.exe()) == runtime / "firefox.exe":
                    focus(hwnd)
                    result = ctypes.c_size_t()
                    # WM_NULL is a responsiveness probe, not a page interaction.
                    if logo(hwnd) and user.SendMessageTimeoutW(
                        hwnd, 0, 0, 0, 2, 250, ctypes.byref(result)
                    ):
                        return hwnd, browser, 1000 * (time.perf_counter() - start)
            except (psutil.NoSuchProcess, OSError):
                pass
        time.sleep(.01)
    raise RuntimeError("No responsive Gecko logo")


def close(hwnd, browser):
    if not user.PostMessageW(hwnd, 0x10, 0, 0):
        raise RuntimeError("Could not send WM_CLOSE")
    browser.wait(15)
    for _ in range(50):
        if not snapshot()[1]:
            return
        time.sleep(.1)
    raise RuntimeError("Runtime process leak")


def main():
    override = profile / "user.js"
    styles = profile / "chrome/userContent.css"
    original = styles.read_bytes()
    seed = prefs.read_bytes()
    # Match testing/profiles/common/user.js on repeated CI launches only.
    # Do not record acceptance or change the installer defaults.
    skip_welcome = 'user_pref("browser.preonboarding.enabled", false);\n'
    assert b'browser.preonboarding.enabled' not in seed and b'termsofuse.' not in seed
    new = Path("userContent.css").read_bytes()
    old = Path("previous-v2-tab.css").read_bytes()
    assert original.count(new) == 1 and not override.exists()
    home = (app / "home/home.html").as_uri()
    key = 'user_pref("browser.startup.homepage", '
    choices = [url for url in (home, "about:newtab")
               if key + json.dumps(url) + ");" in prefs.read_text(encoding="utf-8")]
    assert len(choices) == 1, choices
    variants = {"A": (home, original.replace(new, old)), "B": (choices[0], original)}
    recent = sys.argv[1:] == ["--compare-previous"]
    compare = recent or sys.argv[1:] == ["--compare-installed"]
    assert compare or len(sys.argv) == 1
    target = app / "FireRust.exe"
    if compare:
        control = Path("latest" if recent else "installed-control")
        launchers = {"A": control / "FireRust.exe", "B": Path("FireRust.exe")}
        assert target.read_bytes() == launchers["B"].read_bytes()
        previous = profile.with_name("profile-0186" if recent else "profile-0183")
        if recent:
            assert choices == ["about:newtab"]
            assert original == (previous / "chrome/userContent.css").read_bytes()
            variants["A"] = variants["B"]
            defaults = runtime / "defaults/pref/firerust.js"
            configs = {"A": (control / "firerust.js").read_bytes(), "B": defaults.read_bytes()}
        else:
            assert old in (previous / "chrome/userContent.css").read_bytes()
        def other_settings(text):
            return sorted(s.strip() for s in text.splitlines()
                          if s.startswith("user_pref(") and not s.startswith(key))
        old_seed = (previous / "prefs.js").read_text(encoding="utf-8-sig")
        assert key + json.dumps(variants["A"][0]) + ");" in old_seed
        assert other_settings(old_seed) == other_settings(seed.decode("utf-8-sig"))
        print("PASS installed control with matched profile preferences", previous.name)
    print("DESKTOP_CONFIG", home, choices[0], flush=True)
    marker = b'user_pref("firerust.test.retained", 731);'
    with prefs.open("ab") as fp:
        fp.write(b"\n" + marker + b"\n")
    results = {arm: [] for arm in variants}
    try:
        # First launch uses the fresh installer settings, no user.js.
        # Warm both layouts for a full idle window before reversing the trial order.
        for i, arm in enumerate("BA" + "AB" + "ABBABAAB"):
            assert not snapshot()[1]
            url, css = variants[arm]
            if i:
                override.write_text(skip_welcome + key + json.dumps(url) + ");\n", encoding="ascii")
                styles.write_bytes(css)
            if compare:
                # Use the same installed path for both launchers, outside the timer.
                shutil.copyfile(launchers[arm], target)
                if recent:
                    defaults.write_bytes(configs[arm])
            try:
                hwnd, browser, paint = launch()
            except BaseException:
                kill_runtime()
                raise
            try:
                if i >= 2:
                    row = {"paintMs": paint, **sample(paint)}
                    if i >= 4:
                        results[arm].append(row)
                    print("DESKTOP" if i >= 4 else "WARMUP", arm, json.dumps(row), flush=True)
                else:
                    time.sleep(1)
                focus(hwnd)
                assert logo(hwnd), f"Lost the logo on launch {i + 1} ({arm})"
            finally:
                try:
                    close(hwnd, browser)
                except BaseException:
                    kill_runtime()
                    raise
            assert marker in prefs.read_bytes()
        for arm, rows in results.items():
            assert len(rows) == 4
            common = set.intersection(*(set(row) for row in rows))
            med = {k: statistics.median(row[k] for row in rows) for k in sorted(common)}
            print("DESKTOP_MEDIAN", arm, json.dumps(med), flush=True)
    finally:
        override.unlink(missing_ok=True)
        styles.write_bytes(original)
        if not snapshot()[1]:
            prefs.write_bytes(seed)
            if compare:
                shutil.copyfile(launchers["B"], target)
                if recent:
                    defaults.write_bytes(configs["B"])
                    assert defaults.read_bytes() == configs["B"]
                assert target.read_bytes() == launchers["B"].read_bytes()
    assert prefs.read_bytes() == seed and not override.exists()
    print("PASS visible desktop logo, clean exit and profile reuse without WebDriver")


if __name__ == "__main__":
    main()
