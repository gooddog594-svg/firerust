"""Installed-only, disposable CI. Release comparison or three-way Home trial."""
import argparse
import ctypes
from ctypes import wintypes
from PIL import ImageChops, ImageGrab
from desktop import user
import collections
import hashlib
import os
import json
import shutil
import statistics
import time
import psutil
from desktop import app, runtime, profile, prefs, snapshot, launch, logo, close, focus

def role(proc, parent):
    if proc.pid == parent:
        return 'parent'
    if proc.name().lower() != 'firefox.exe':
        return 'helpers'
    try:
        args = set(proc.cmdline())
    except psutil.AccessDenied:
        return 'other'
    for key in ('gpu', 'socket', 'rdd', 'utility', 'tab'):
        if key in args:
            return key
    return 'other'

def sample(browser, paint, short=False):
    previous = {}
    roles = {}
    buckets = collections.defaultdict(collections.Counter)
    ram = []
    count = []
    # Include CPU already observed in children even after they exit.
    totals, stamps = {}, {}
    observed = 0.0
    lead = paint / 1000
    times = {0, 3, 6, 10, 12, 14, 16, 18} if short else {0, 3, 10, 20, 30, 40, 50, 60, 70, 80, 90}
    if lead < 3:
        times.update((3 - lead, 10 - lead))
    clock = time.perf_counter()
    for t in sorted(times):
        time.sleep(max(0, clock + t - time.perf_counter()))
        mib, cpu = snapshot()
        assert browser.is_running() and cpu
        stamps[t] = time.perf_counter()
        phase = 'startup' if t <= 3 else 'early' if t <= 10 else 'middle' if t <= 30 else 'settled'
        for key, value in cpu.items():
            if key not in roles:
                try:
                    roles[key] = role(psutil.Process(key[0]), browser.pid)
                except psutil.NoSuchProcess:
                    roles[key] = 'other'
            delta = max(0, value - previous.get(key, 0))
            buckets[phase][roles[key]] += delta
            observed += delta
        if t >= (10 if short else 30):
            ram.append(mib)
            count.append(len(cpu))
        totals[t] = observed
        previous = cpu
    def percent(start, end):
        return 100 * (totals[end] - totals[start]) / (stamps[end] - stamps[start])
    print('CPU_BY_ROLE',json.dumps(buckets),flush=True)
    metrics = {'paintMs':paint, 'privateMiB':statistics.median(ram),'processes':statistics.median(count),
            'cpuAt3':totals[3], 'cpuAt10':totals[10], 'earlyPct':percent(3,10)}
    if short:
        metrics.update(cpuAt18=totals[18], laterPct=percent(10,18),
                       parentEarlySec=buckets['early']['parent'], parentLaterSec=buckets['middle']['parent'])
    else:
        metrics.update(cpuAt30=totals[30], cpuAt90=totals[90], middlePct=percent(10,30),
                       settledPct=percent(30,90), settledParentSec=buckets['settled']['parent'],
                       settledGpuSec=buckets['settled']['gpu'],
                       parentStartupSec=buckets['startup']['parent'],
                       parentEarlySec=buckets['early']['parent'],
                       parentMiddleSec=buckets['middle']['parent'],
                       parentSettledSec=buckets['settled']['parent'])
    if lead < 3:
        metrics['launchAlignedCpuPercent'] = percent(3 - lead, 10 - lead)
    return metrics

files = ['xul.dll', 'firefox.exe', 'distribution/policies.json', 'browser/omni.ja']

def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def verify_runtime(expected, where):
    for name, digest in expected.items():
        actual = sha256(runtime / name)
        if actual != digest:
            raise RuntimeError(f"{where}: {name} changed from {digest} to {actual}")

def with_fixed_runtime(benchmark):
    expected = dict(zip(files, os.environ["FIRERUST_BENCH_HASHES"].lower().split(","), strict=True))
    verify_runtime(expected, 'installed files')
    # The shipped policy stays intact in both installers. Restrict this
    # override to the disposable CI directory for the duration of A/B.
    name = 'distribution/policies.json'
    policy = runtime / name
    original = policy.read_bytes()
    data = json.loads(original)
    data['policies']['DisableAppUpdate'] = True
    freeze = json.dumps(data, ensure_ascii=False).encode('utf-8')
    pinned = {**expected, name: hashlib.sha256(freeze).hexdigest()}
    try:
        policy.write_bytes(freeze)
        verify_runtime(pinned, 'benchmark start')
        benchmark(pinned)
        verify_runtime(pinned, 'benchmark end')
    finally:
        policy.write_bytes(original)
    verify_runtime(expected, 'restored installation')

def run_desktop(expected, warm_seconds=15):
    arms = {'A':(app/'home/home.html').as_uri(),'B':'about:newtab'}
    results = {key:[] for key in arms}
    for i, arm in enumerate('BA' + 'ABBABAAB'):
        assert not snapshot()[1] and not profile.exists()
        home = arms[arm]
        saved = profile.with_name('profile-'+arm)
        saved.rename(profile)
        marker = f'user_pref("firerust.test.owner", "{arm}");'.encode()
        if i < 2:
            assert ('user_pref("browser.startup.homepage", "' + home + '");').encode() in prefs.read_bytes()
            assert not (profile/'user.js').exists()
            # Installer defaults remain untouched. Exclude onboarding only in these CI profiles.
            (profile/'user.js').write_text('user_pref("browser.preonboarding.enabled", false);\n',encoding='ascii')
            with prefs.open('ab') as out:
                out.write(b'\n'+marker+b'\n')
        assert marker in prefs.read_bytes()
        shutil.copyfile(arm+'.exe', app/'FireRust.exe')
        hwnd, browser, paint = launch()
        try:
            if i < 2:
                time.sleep(warm_seconds)
            else:
                row = sample(browser,paint)
                results[arm].append(row)
                print('RESULT',arm,json.dumps(row),flush=True)
            focus(hwnd)
            assert logo(hwnd), (arm,i)
        finally:
            close(hwnd,browser)
        assert marker in prefs.read_bytes() and not snapshot()[1]
        profile.rename(saved)
        verify_runtime(expected, f"launch {i + 1} ({arm})")
    for arm, rows in results.items():
        assert len(rows)==4
        common = set.intersection(*(set(row) for row in rows))
        print('MEDIAN',arm,json.dumps({k:statistics.median(row[k] for row in rows) for k in sorted(common)}))


def warm_toolbar(hwnd, arm):
    # Observe thin vertical changes in the address bar during warmup only.
    # No images are stored or uploaded. Ignore large changes like startup panels.
    start = time.perf_counter()
    rect = wintypes.RECT()
    assert user.GetWindowRect(hwnd, ctypes.byref(rect))
    region = (max(0, rect.left + 70), max(0, rect.top + 30),
              rect.right - 70, rect.top + 118)
    pulses = collections.Counter()
    last = None
    while (elapsed := time.perf_counter() - start) < 15:
        current = ImageGrab.grab(region).convert('RGB')
        if last is not None:
            box = ImageChops.difference(current, last).getbbox()
            if box and box[2]-box[0] <= 4 and 6 <= box[3]-box[1] <= 40:
                pulses['before3' if elapsed < 3 else '3to10' if elapsed < 10 else 'after10'] += 1
        last = current
        time.sleep(.16)
    print('TOOLBAR', arm, dict(pulses))


def run_home(expected):
    # All three profiles originate from the same never-launched 0.18.5 setup.
    # A = current defaults, B = shorter blinking, C = legacy file homepage.
    # C still uses the new launcher, tab style and prefs to isolate Home.
    assert (app / 'home/home.html').is_file()
    assert not (profile / 'user.js').exists()
    seed = prefs.read_bytes()
    assert b'user_pref("browser.startup.homepage", "about:newtab");' in seed
    assert b'ui.caretBlinkCount' not in seed
    arms = {'A': '', 'B': 'user_pref("ui.caretBlinkCount", 3);\n',
            'C': 'user_pref("browser.startup.homepage", ' + json.dumps((app / 'home/home.html').as_uri()) + ');\n'}
    output = {arm: [] for arm in arms}
    launcher = sha256(app / 'FireRust.exe')
    original = profile.with_name("seed-0185")
    profile.rename(original)
    try:
        for arm, overrides in arms.items():
            path = profile.with_name('trial-' + arm)
            shutil.copytree(original, path)
            (path/'user.js').write_text('user_pref("browser.preonboarding.enabled", false);\n' + overrides, encoding='utf8')
            with (path/'prefs.js').open('ab') as f:
                f.write(f'\nuser_pref("firerust.test.owner", "{arm}");\n'.encode())
        # Each condition appears twice at every position across six blocks.
        blocks = ['ABC','BCA','CAB','CBA','BAC','ACB']
        for i, arm in enumerate('CBA' + ''.join(blocks)):
            assert not snapshot()[1] and not profile.exists()
            saved = profile.with_name('trial-' + arm)
            saved.rename(profile)
            marker = f'user_pref("firerust.test.owner", "{arm}");'.encode()
            assert marker in prefs.read_bytes()
            hwnd, browser, paint = launch()
            try:
                if i < 3:
                    warm_toolbar(hwnd, arm)
                else:
                    row = sample(browser, paint, short=True)
                    output[arm].append(row)
                    print('RESULT', arm, json.dumps(row), flush=True)
                focus(hwnd)
                assert logo(hwnd), (arm, i)
            finally:
                close(hwnd, browser)
            assert not snapshot()[1] and marker in prefs.read_bytes()
            profile.rename(saved)
            verify_runtime(expected, f'launch {i+1} ({arm})')
            assert sha256(app / 'FireRust.exe') == launcher
        for arm, rows in output.items():
            assert len(rows) == 6
            keys = set.intersection(*(set(r) for r in rows))
            print('MEDIAN', arm, json.dumps({k: statistics.median(r[k] for r in rows) for k in sorted(keys)}))
    finally:
        if not profile.exists():
            original.rename(profile)
    assert prefs.read_bytes() == seed and not (profile/'user.js').exists()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('trial', choices=['home','releases','parent'])
    args = parser.parse_args()
    if args.trial == 'home':
        with_fixed_runtime(run_home)
        print('PASS 18 launches, three reused profiles and unchanged runtime')
    elif args.trial == 'parent':
        with_fixed_runtime(lambda expected: run_desktop(expected, warm_seconds=90))
        print('PASS 8 measured 90 s desktop runs after 90 s profile warmups')
    else:
        with_fixed_runtime(run_desktop)
        print('PASS 8 measured 90 s desktop runs on independent reused profiles')
