"""Windows CI only. Exercise the installed Gecko tree, not a WebDriver copy.

Use several loopback sites so site isolation stays on. Compare the same profile
path and launch command, with a fresh copy of one warmed profile per measured cache trial.
"""
import argparse
from functools import lru_cache
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import random
import re
import shutil
import socket
from statistics import median
import threading
import time

from PIL import Image
import psutil
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait

from desktop import (app, runtime, profile, prefs, snapshot, launch, close,
                     logo, focus, kill_runtime)
from idle import sha256, verify_runtime, with_fixed_runtime, role

HTML = b"""<!doctype html><meta charset=utf-8><title>Loading</title>
<style>body{background:rgb(12, 34, 56);color:white;margin:0}
img{width:480px;height:300px}main{display:grid;grid-template-columns:repeat(3,1fr)}
article{padding:4px;background:#456;margin:2px}#bar{width:160px;height:20px}</style>
<div id=bar>FireRust local test</div><input id=entry><br>
<img src="/photo.jpg"><main></main>
<script>
const n = location.pathname.slice(1);
const root = document.documentElement;
root.dataset.token = String(Math.random());
window.addEventListener('pageshow', event => {
  root.dataset.restored = String(event.persisted);
});
document.querySelector('#entry').value = 'saved-'+n;
const main = document.querySelector('main');
for(let i=0;i<650;i++) {
  const el = document.createElement('article');
  el.textContent='Item '+i+' in tab '+n;
  main.append(el);
}
// Model a feed which keeps a subset after the initial response is parsed.
const records = Array.from({length:32000}, (_,i)=>({i, label:'story-'+n+'-'+i}));
window.feed = records.filter(x=>x.i%8===0);
records.length=0;
function workerMain() {
  let retained=[], checksum=0;
  self.onmessage=async ({data})=>{
    if(data.check) {
      self.postMessage([String(checksum),retained.length]);
      return;
    }
    for(let round=0;round<data.rounds;round++) {
      const batch=Array.from({length:data.size}, (_,i)=>({
        id:i, name:'item-'+data.n+'-'+round+'-'+i, values:[i,i+1,i+2], flags:{active:i%2===0}
      }));
      retained=batch.filter(r=>r.id%45===0);
      checksum+=retained.reduce((sum,r)=>sum+r.values[1],0);
      await new Promise(resolve=>setTimeout(resolve,0));
    }
    self.postMessage([String(checksum),retained.length]);
  };
}
async function workerHeap(light) {
  const started=performance.now();
  const url=URL.createObjectURL(new Blob(['('+workerMain.toString()+')()'],{type:'text/javascript'}));
  const worker=new Worker(url);
  window.heapWorker=worker;
  function send(data) {
    return new Promise((resolve,reject)=>{
      worker.onmessage=event=>resolve(event.data);
      worker.onerror=event=>reject(Error(event.message));
      worker.postMessage(data);
    });
  }
  let result;
  try {
    result=await send({rounds:light?2:4,size:light?45000:180000,n});
  } finally {
    URL.revokeObjectURL(url);
  }
  window.heapWorkerCheck=()=>send({check:true});
  root.dataset.heapChecksum=result[0];
  root.dataset.heapWorkMs=String(performance.now()-started);
  window.heapWorkerCount=result[1];
  const expected=light?['44957000',1000]:['1439656000',4000];
  if(result[0]!==expected[0] || result[1]!==expected[1]) throw Error('Worker checksum');
}
async function heapWork() {
  const light=location.search.endsWith('-heap-light') || location.search.endsWith('-worker-light');
  if(location.search.endsWith('-worker') || location.search.endsWith('-worker-light')) return workerHeap(light);
  if (!light && !location.search.endsWith('-heap')) return;
  const rounds=light ? 2 : 4, size=light ? 45000 : 180000;
  const expected=light ? 44957000 : 1439656000;
  const started=performance.now();
  let checksum=0;
  for(let round=0;round<rounds;round++) {
    const batch=Array.from({length:size}, (_,i)=>({
      id:i, name:'item-'+n+'-'+round+'-'+i, values:[i,i+1,i+2], flags:{active:i%2===0}
    }));
    const selected=batch.filter(r=>r.id%45===0);
    checksum+=selected.reduce((sum,r)=>sum+r.values[1],0);
    window.heapSelection=selected;
    await new Promise(resolve=>requestAnimationFrame(resolve));
  }
  root.dataset.heapChecksum=String(checksum);
  root.dataset.heapWorkMs=String(performance.now()-started);
  if (checksum!==expected || window.heapSelection.length!==size/45) throw Error('Heap fixture checksum');
}
async function showFeed() {
  const first=document.images[0];
  if (first) await first.decode();
  if (location.search.startsWith('?gallery')) {
    // A virtualised feed. Keep four DOM nodes and recycle them as the view moves.
    const slots=[first];
    for(let k=1;k<4;k++) {
      const img=document.createElement('img');
      first.after(img);
      slots.push(img);
    }
    const sequence = location.search === '?gallery-eviction'
      ? [0,1,2,3,4,5,6,7,0,1,8,9,10,11,12,13,0,1,14,15,16,17,18,19,0,1,2,3]
      : Array.from({length:20}, (_,i)=>i);
    for(let offset=0;offset<sequence.length;offset+=4) {
      await Promise.all(slots.map((img,k)=>{
        img.src='/slide'+sequence[offset+k]+'.jpg';
        return img.decode();
      }));
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    }
  }
}
heapWork().then(showFeed).catch(error=>{root.dataset.failure=String(error); throw error;}).then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
  if (window.feed.length===4000 && main.offsetWidth>0 && document.querySelector('#bar').offsetWidth===160)
    { root.dataset.ready = 'yes'; document.title='Loaded '+n; }
})));
</script>"""

hits = []


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/next':
            data, kind = b'<!doctype html><title>Next</title>', 'text/html'
        elif self.path == '/quality.jpg':
            data, kind = quality_jpeg(), 'image/jpeg'
        elif self.path == '/photo.jpg':
            data, kind = self.server.photo, 'image/jpeg'
        elif self.path in self.server.slides:
            data, kind = self.server.slides[self.path], 'image/jpeg'
            self.server.hits.append(self.path)
        elif self.path[1:].split('?')[0].isdigit():
            data, kind = HTML, 'text/html'
            if self.path.split('?')[-1].startswith('text'):
                data = data.replace(b'<img src="/photo.jpg">', b'')
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'public, max-age=3600' if self.path in self.server.slides or
                         (self.server.cache_html and kind == 'text/html') else 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def sites(stack, count, gallery, cache_html=False, eviction=False):
    urls = []
    rng = random.Random(617)
    slides = {}
    if gallery:
        for i in range(20):
            buf = BytesIO()
            Image.frombytes('RGB', (1280, 800), rng.randbytes(1280*800*3)).save(
                buf, 'JPEG', quality=(92 if i < 2 else 45 if i % 2 else 78) if eviction else 78)
            slides[f'/slide{i}.jpg'] = buf.getvalue()
        print('Gallery bytes per site',sum(map(len,slides.values())))
    for i in range(1, count+1):
        server = stack.enter_context(ThreadingHTTPServer((f'127.0.0.{i}', 0), Page))
        data = BytesIO()
        image = Image.frombytes('RGB', (1280, 800), rng.randbytes(1280*800*3))
        image.save(data, 'JPEG', quality=70)
        server.cache_html = cache_html
        server.photo = data.getvalue()
        server.slides = slides
        server.hits = hits
        threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True).start()
        stack.callback(server.shutdown)
        urls.append('http://%s:%d' % server.server_address)
    return urls


def add_idle_residency(row, seconds):
    """Estimate average unique resident MiB between nominal sample times.

    Do not interpolate across missing process samples. Store a separate
    coverage flag so even an entirely missing arm is visible in the report.
    """
    if seconds <= 0:
        return
    row['restSeconds'] = seconds
    points = [(0, 'switchUSS')]
    points.extend((t, f'uss{t}') for t in range(6, seconds, 6))
    points.append((seconds, 'restUSS'))
    row['idleSamplesComplete'] = int(all(k in row for _, k in points))
    if not row['idleSamplesComplete']:
        return
    area = sum((end-start)*(row[k1]+row[k2])/2
               for (start, k1), (end, k2) in zip(points, points[1:]))
    row['meanRestUSS'] = area / seconds
    if seconds > 30:
        head = sum((end-start)*(row[k1]+row[k2])/2
                   for (start,k1),(end,k2) in zip(points,points[1:]) if end <= 30)
        row['meanFirst30USS'] = head/30
        row['meanAfter30USS'] = (area-head)/(seconds-30)


def measure(seconds, samples=None):
    start = time.perf_counter()
    _, previous = snapshot()
    used = 0.
    points = []
    for second in range(1, seconds+1):
        time.sleep(max(0, start + second - time.perf_counter()))
        ram, cpu = snapshot()
        assert cpu, 'Gecko exited'
        used += sum(max(0, value-previous.get(key, 0)) for key, value in cpu.items())
        if samples is not None and second == 18 and seconds > 18:
            samples['first18SecCPU'] = used
        previous = cpu
        points.append((ram, len(cpu)))
        if samples is not None and second % 6 == 0 and second < seconds:
            uss = unique_resident()
            if uss is not None:
                samples[f'uss{second}'] = uss
    elapsed = time.perf_counter()-start
    if samples is not None:
        samples['restSecCPU'] = used
        if seconds > 18:
            samples['tailSecCPU'] = used - samples['first18SecCPU']
    return median(x[0] for x in points), 100*used/elapsed, median(x[1] for x in points)


def unique_resident(parent=None):
    # Sum pages private to each process, avoiding double-counted shared DLLs.
    before = snapshot()[1]
    if not before:
        return None
    total = 0
    by_role = {'parent':0, 'tab':0, 'other':0}
    for pid, birth in before:
        try:
            proc = psutil.Process(pid)
            if proc.create_time() != birth:
                return None
            uss = proc.memory_full_info().uss
            total += uss
            if parent is not None:
                kind = role(proc, parent)
                by_role[kind if kind in ('parent','tab') else 'other'] += uss
        except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
            return None
    if before.keys() != snapshot()[1].keys():
        return None
    if parent is None:
        return total/1048576
    return total/1048576, {k:v/1048576 for k,v in by_role.items()}


REPAINT = """
const done=arguments[0];
requestAnimationFrame(()=>requestAnimationFrame(()=>{
  const img=document.images[0];
  done([document.title,document.visibilityState,document.documentElement.dataset.token,
        document.querySelector('#entry').value,document.querySelector('#bar').offsetWidth,
        (location.search.startsWith('?text') ? !img : !!img && img.complete && img.naturalWidth===1280),document.querySelectorAll('article').length,
        getComputedStyle(document.body).backgroundColor]);
}));
"""


# Double rAF measures a frame opportunity, not physical screen presentation.
REVISIT = """
const done=arguments[0], img=document.images[0], start=performance.now();
img.src='/slide0.jpg';
img.decode().then(()=>{
    const ready=performance.now();
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
        const frame=performance.now();
        done([img.naturalWidth, document.documentElement.dataset.token,
              document.visibilityState, ready-start, frame-ready]);
    }));
},()=>done(null));
"""


def measure_revisit(driver, tabs, mixed):
    """Time the post-idle gallery phase separately from activeSecCPU."""
    switches, elapsed, decodes, frames = [], [], [], []
    before = snapshot()[1]
    for tab, n, token in tabs:
        if mixed and n % 2 == 0:
            continue
        start = time.perf_counter()
        driver.switch_to.window(tab)
        switched = time.perf_counter()
        result = driver.execute_async_script(REVISIT)
        elapsed.append(1000*(time.perf_counter()-switched))
        switches.append(1000*(switched-start))
        assert result and result[:3] == [1280, token, 'visible'], result
        decode, frame = result[3:]
        assert decode >= 0 and frame >= 0, result
        decodes.append(decode)
        frames.append(frame)
    after = snapshot()[1]
    metrics = dict(revisitMs=median(elapsed), revisitSwitchMs=median(switches),
                   decodeReadyMs=median(decodes), frameWaitMs=median(frames))
    # Exited processes lose CPU counters. Do not report an artificial saving.
    if before and before.keys() == after.keys() and all(after[k] >= v for k, v in before.items()):
        metrics['revisitSecCPU'] = sum(after[k]-v for k, v in before.items())
    return metrics


def exercise(driver, hwnd, urls, args):
    first = driver.current_window_handle
    assert driver.current_url == 'about:newtab' and logo(hwnd)
    one = measure(5)
    before = snapshot()[1]
    tabs = []
    heap_work = []
    heap_expected = ['44957000',1000] if args.heap_light else ['1439656000',4000]
    begin = time.perf_counter()
    start_hits = len(hits)
    for n in range(args.tabs):
        driver.switch_to.new_window('tab')
        query = '?text' if args.text_only or (args.mixed and n % 2 == 0) else ('?gallery-eviction' if args.eviction_trial or args.surface_budget else '?gallery' if args.gallery else '')
        if args.heap_trial:
            suffix = '-worker' if args.heap_trial.startswith('worker') else '-heap'
            query = (query or '?page') + suffix + ('-light' if args.heap_light else '')
        driver.get(urls[n % len(urls)]+'/'+str(n)+query)
        WebDriverWait(driver, 10, poll_frequency=.05).until(lambda d:d.title == 'Loaded '+str(n))
        if (args.jpeg_trial or args.cache_steps or args.eviction_trial or args.surface_budget) and query.startswith('?gallery'):
            sizes = driver.execute_script("""
                return [devicePixelRatio, ...Array.from(document.images,
                    i => [i.naturalWidth,i.naturalHeight,i.offsetWidth,i.offsetHeight])];
            """)
            assert sizes == [1] + [[1280,800,480,300], [1280,800,320,200]]*2, sizes
        token = driver.execute_script("return document.documentElement.dataset.token")
        assert token
        if args.heap_trial:
            checksum, count, elapsed = driver.execute_script("return [document.documentElement.dataset.heapChecksum, (window.heapSelection?.length ?? window.heapWorkerCount), Number(document.documentElement.dataset.heapWorkMs)]")
            assert [checksum,count] == heap_expected and elapsed > 0
            heap_work.append(elapsed)
            if args.heap_trial.startswith('worker'):
                assert driver.execute_async_script("const done=arguments[0];window.heapWorkerCheck().then(done,()=>done(null));") == heap_expected
        tabs.append((driver.current_window_handle, n, token))
    driver.switch_to.window(first)
    assert len(driver.window_handles) == args.tabs+1
    load_ms = (time.perf_counter()-begin)*1000
    ram, after = snapshot()
    load_cpu = sum(max(0, v-before.get(k, 0)) for k, v in after.items())
    early = measure(8)
    late = measure(args.seconds-8)
    resident = unique_resident()
    assert late[2] >= one[2] + len(urls) - 1, (one, late, 'expected multiple isolated sites')
    focus(hwnd)
    assert logo(hwnd)
    latency = []
    start_cpu = snapshot()[1]
    for tab, n, token in tabs * 2:
        start = time.perf_counter()
        driver.switch_to.window(tab)
        check = driver.execute_async_script(REPAINT)
        latency.append(1000*(time.perf_counter()-start))
        assert check == [f'Loaded {n}', 'visible', token, f'saved-{n}', 160, True, 650,
                         'rgb(12, 34, 56)'], check
        if args.heap_trial:
            assert driver.execute_script("return [document.documentElement.dataset.heapChecksum, (window.heapSelection?.length ?? window.heapWorkerCount)]") == heap_expected
            if args.heap_trial.startswith('worker'):
                assert driver.execute_async_script("const done=arguments[0];window.heapWorkerCheck().then(done,()=>done(null));") == heap_expected
    switch_ram, end_cpu = snapshot()
    switch_cpu = sum(max(0, v-start_cpu.get(k, 0)) for k, v in end_cpu.items())
    extra = {"secondPassMs":median(latency[args.tabs:]), "slowestMs":max(latency)}
    if args.scroll:
        # Exercise visible scrolling on every tab. Keep the content's token and
        # form state, and return to the top before the second idle interval.
        scroll_cpu_start = snapshot()[1]
        scroll_latency = []
        for tab, n, token in tabs:
            driver.switch_to.window(tab)
            for position in (.25, .5, .75, 1., 0.):
                start = time.perf_counter()
                check = driver.execute_async_script("""
                    const ratio=arguments[0], done=arguments[1];
                    const max=document.documentElement.scrollHeight-innerHeight;
                    const target=Math.round(max*ratio);
                    window.scrollTo({top:target,behavior:'instant'});
                    requestAnimationFrame(()=>requestAnimationFrame(()=>{
                        const element=document.documentElement;
                        done([Math.abs(scrollY-target)<=2, max>0, element.dataset.token,
                              document.querySelector('#entry').value, document.visibilityState]);
                    }));
                """, position)
                scroll_latency.append(1000*(time.perf_counter()-start))
                assert check == [True, True, token, f'saved-{n}', 'visible'], check
            check = driver.execute_async_script(REPAINT)
            assert check == [f'Loaded {n}', 'visible', token, f'saved-{n}', 160, True, 650,
                             'rgb(12, 34, 56)'], check
        scroll_ram, scroll_cpu_end = snapshot()
        extra.update(scrollMs=median(scroll_latency), maxScrollMs=max(scroll_latency),
                     scrollSecCPU=sum(max(0,v-scroll_cpu_start.get(k,0)) for k,v in scroll_cpu_end.items()),
                     afterScrollMiB=scroll_ram)
    if args.rest:
        # Keep the last feed visible and the other tabs in the background.
        switched = unique_resident()
        rest = measure(args.rest, extra)
        result = unique_resident(driver.capabilities['moz:processID'] if args.heap_trial else None)
        settled = result
        if args.heap_trial and result is not None:
            settled, buckets = result
            extra.update(restParentUSS=buckets['parent'], restTabUSS=buckets['tab'],
                         restOtherUSS=buckets['other'])
        extra.update(restMiB=rest[0], restCPU=rest[1])
        if switched is not None:
            extra['switchUSS'] = switched
        if settled is not None:
            extra['restUSS'] = settled
        add_idle_residency(extra, args.rest)
    if args.gallery:
        loaded = len(hits)
        extra.update(measure_revisit(driver, tabs, args.mixed))
        extra.update(downloads=loaded-start_hits,
                     repeatDownloads=len(hits)-loaded)
    if args.rest:
        # Test Back after the image measurements, without counting reloads as cache hits.
        tab, n, token = tabs[-1]
        driver.switch_to.window(tab)
        url = driver.current_url
        if args.same_site:
            # Use an in-page navigation with a real history entry.
            link = driver.execute_script("""
                const a = document.createElement('a');
                a.href = '/next';
                a.textContent = 'Next';
                document.body.prepend(a);
                return a;
            """)
            link.click()
            WebDriverWait(driver, 10).until(lambda d:d.title == 'Next')
            assert driver.current_url == urls[n % len(urls)] + '/next'
        else:
            driver.get('about:blank')
        start = time.perf_counter()
        driver.back()
        # History can restore the old title before the new document decodes its images.
        WebDriverWait(driver, 10, poll_frequency=.02).until(lambda d:d.execute_script("""
            const state=document.documentElement.dataset;
            if (state.failure) throw Error(state.failure);
            return state.ready === 'yes' && !!state.restored &&
                [...document.images].every(img=>img.complete && img.naturalWidth===1280);
        """))
        check = driver.execute_async_script(REPAINT)
        extra['backMs'] = 1000*(time.perf_counter()-start)
        assert driver.current_url == url and check[:2] == [f'Loaded {n}', 'visible']
        assert check[3:] == [f'saved-{n}', 160, True, 650, 'rgb(12, 34, 56)'], check
        if args.heap_trial:
            assert driver.execute_script("return [document.documentElement.dataset.heapChecksum, (window.heapSelection?.length ?? window.heapWorkerCount)]") == heap_expected
            if args.heap_trial.startswith('worker'):
                assert driver.execute_async_script("const done=arguments[0];window.heapWorkerCheck().then(done,()=>done(null));") == heap_expected
        extra['backRetained'] = int(check[2] == token)
        restored = driver.execute_script("return document.documentElement.dataset.restored")
        assert restored in ('true', 'false')
        assert (restored == 'true') == (check[2] == token), (restored, check[2], token)
        after_back = unique_resident()
        if after_back is not None:
            extra['backUSS'] = after_back
    for tab, _, _ in tabs:
        driver.switch_to.window(tab)
        driver.close()
    driver.switch_to.window(first)
    assert driver.window_handles == [first]
    WebDriverWait(driver, 4, poll_frequency=.08).until(lambda _:logo(hwnd))
    closed = measure(3)
    row = dict(idleMiB=one[0], idleCpu=one[1], loadMs=load_ms, loadSecCPU=load_cpu,
               openMiB=ram, earlyMiB=early[0], earlyCpu=early[1], lateMiB=late[0], addedMiB=late[0]-one[0],
               lateCpu=late[1], processes=late[2], returnMs=median(latency),
               firstPassMs=median(latency[:args.tabs]), switchSecCPU=switch_cpu,
               switchedMiB=switch_ram, closedMiB=closed[0])
    row.update(extra)
    if heap_work:
        row.update(heapWorkMs=median(heap_work), heapWorkMaxMs=max(heap_work))
    if args.scroll:
        # Includes tab activation in the scroll phase; excludes intentional idle.
        row['activeSecCPU'] = load_cpu + switch_cpu + extra['scrollSecCPU']
    if 'activeSecCPU' in row and 'restSecCPU' in row:
        row['activePlusRestSecCPU'] = row['activeSecCPU'] + row['restSecCPU']
    if resident is not None:
        row['privateResidentMiB'] = resident
    return {key:round(value, 4) for key,value in row.items()}


def check_thumbnails(driver, url):
    """Exercise a fixed edge/gradient fixture after all timed measurements."""
    from PIL import ImageChops, ImageStat
    ref = Image.open(BytesIO(quality_jpeg())).convert('RGB')
    metrics = {}
    driver.switch_to.new_window('tab')
    driver.get(url + '/next')
    for width in (320, 480):
        height = width*5//8
        dims = driver.execute_async_script("""
            const [width, height, done] = arguments;
            document.body.style.cssText='margin:0;overflow:hidden';
            const image = new Image(width, height);
            image.style.display = 'block';
            document.body.replaceChildren(image);
            image.src = '/quality.jpg';
            image.decode().then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>
                done([devicePixelRatio,image.naturalWidth,image.naturalHeight,
                      image.offsetWidth,image.offsetHeight]))),()=>done(null));
        """, width, height)
        assert dims == [1, 1280, 800, width, height], dims
        target = ref.resize((width, height), Image.Resampling.LANCZOS)
        shot = Image.open(BytesIO(driver.get_screenshot_as_png())).convert('RGB')
        assert shot.width >= width and shot.height >= height, shot.size
        frame = shot.crop((0, 0, width, height))
        error = ImageStat.Stat(ImageChops.difference(target, frame))
        metrics[f'mae{width}'] = sum(error.mean)/3
        metrics[f'rms{width}'] = (sum(x*x for x in error.rms)/3)**0.5
        assert metrics[f'mae{width}'] < 25, 'Large display error'
    driver.close()
    return metrics


@lru_cache(maxsize=1)
def quality_jpeg():
    from PIL import ImageDraw
    chart = Image.new('RGB', (1280, 800), 'white')
    draw = ImageDraw.Draw(chart)
    for x in range(1280):
        draw.line((x, 0, x, 399), (x//5, 200, 255-x//5))
    for step in (2, 4, 8, 16):
        left = {2:0, 4:320, 8:640, 16:960}[step]
        for x in range(left, left+320, step):
            draw.line((x, 400, x+20, 799), (15, 35, 55), step//2)
    draw.ellipse((120, 30, 470, 370), fill=(240, 95, 15))
    draw.polygon([(525, 360), (870, 45), (1160, 330)], fill=(18, 31, 60))
    buf = BytesIO()
    chart.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def run(driver_port, urls, args):
    hwnd, browser, paint = launch(automate=True)
    opts = webdriver.FirefoxOptions()
    opts.binary_location = str(runtime/'firefox.exe')
    service = Service(service_args=['--connect-existing', '--marionette-host','127.0.0.1',
                                    '--marionette-port',str(driver_port)])
    with webdriver.Firefox(options=opts, service=service) as driver:
        assert driver.capabilities['moz:processID'] == browser.pid
        driver.set_script_timeout(10)
        row = exercise(driver, hwnd, urls, args)
        if args.jpeg_pair or args.cache_steps or args.eviction_trial or args.surface_budget or args.heap_trial:
            original = driver.current_window_handle
            row.update({k:round(v, 4) for k,v in check_thumbnails(driver, urls[0]).items()})
            driver.switch_to.window(original)
    if browser.is_running():
        close(hwnd, browser)
    for _ in range(50):
        if not snapshot()[1]:
            break
        time.sleep(.1)
    assert not snapshot()[1], 'Runtime leak'
    return dict(paintMs=round(paint, 2), **row)


def report_cache_pairs(rows):
    """Pair by launch block, excluding warmups and incomplete measurements."""
    for arm in (a for a in rows if a != 'B'):
        pairs = list(zip(rows['B'], rows[arm], strict=True))
        for key in ('idleMiB', 'paintMs', 'lateMiB', 'closedMiB', 'switchUSS', 'uss6', 'uss12', 'uss18', 'uss24',
                    'uss30', 'uss36', 'uss42', 'uss48', 'uss54', 'restMiB', 'restUSS',
                    'meanRestUSS', 'meanFirst30USS', 'meanAfter30USS', 'restCPU', 'backMs', 'backUSS',
                    'backRetained', 'addedMiB', 'privateResidentMiB', 'returnMs',
                    'firstPassMs', 'slowestMs', 'loadSecCPU', 'switchSecCPU',
                    'activeSecCPU', 'activePlusRestSecCPU', 'restSecCPU', 'first18SecCPU',
                    'tailSecCPU', 'mae320', 'mae480', 'rms320', 'rms480', 'revisitMs', 'revisitSwitchMs', 'decodeReadyMs',
                    'frameWaitMs', 'revisitSecCPU', 'scrollMs', 'maxScrollMs', 'scrollSecCPU', 'afterScrollMiB', 'downloads', 'repeatDownloads', 'heapWorkMs', 'heapWorkMaxMs',
                    'restParentUSS', 'restTabUSS', 'restOtherUSS'):
            available = sum(key in b and key in candidate for b, candidate in pairs)
            if pairs and available == len(pairs):
                delta = [candidate[key]-b[key] for b, candidate in pairs]
                print(arm, 'minus B', key, round(median(delta), 4), 'lower in',
                      sum(d < 0 for d in delta), 'of', len(delta))
            elif (any(key in b or key in candidate for b, candidate in pairs)
                  or (key == 'revisitSecCPU' and any('decodeReadyMs' in b for b, _ in pairs))
                  or (key == 'meanRestUSS' and any('idleSamplesComplete' in b for b, _ in pairs))):
                print('INCOMPLETE', arm, 'vs B', key, available, 'of', len(pairs))


def verify_no_cache_override(folder):
    """Ensure the disposable profile does not shadow the installed cache default."""
    key = re.compile(rb'\buser_pref\s*\(\s*"image\.cache\.size"\s*,')
    for name in ('prefs.js', 'user.js'):
        path = folder / name
        if path.exists():
            assert not key.search(path.read_bytes()), f'Cache override in {name}'


def expiry_line(ms):
    return f'user_pref("image.mem.surfacecache.min_expiration_ms", {ms});'.encode()


def change_expiry(path, ms):
    assert ms in (5000, 7500, 10000, 15000, 20000)
    data = path.read_bytes()
    assert data.count(b'"image.mem.surfacecache.min_expiration_ms"') == 1
    assert expiry_line(10000) in data.splitlines()
    if ms != 10000:
        path.write_bytes(data.replace(expiry_line(10000), expiry_line(ms), 1))


JPEG_KEY = b'"image.jpeg.dct-scaling.min-factor"'


def jpeg_line(factor):
    assert factor in ('1.25', '1.75')
    return b'user_pref(' + JPEG_KEY + b', "' + factor.encode('ascii') + b'");'


def configure_jpeg(path, factor):
    # B is the unmodified warm seed. Never carry an override into another arm.
    for file in (path, path.with_name('user.js')):
        assert JPEG_KEY not in file.read_bytes()
    if factor is not None:
        with path.open('ab') as f:
            f.write(b'\n' + jpeg_line(factor) + b'\n')


def cache_steps(control):
    """Straddle the encoded size of three and four fixture images."""
    key = b'pref("image.cache.size", 2621440);'
    assert control.count(key) == 1 and control.count(b'image.cache.size') == 1
    assert JPEG_KEY not in control
    return {'A': control.replace(key, b'pref("image.cache.size", 1835008);'),
            'B': control,
            'C': control.replace(key, b'pref("image.cache.size", 2883584);')}


EVICTION_KEY = b'"image.cache.timeweight"'


def eviction_config(control, weight):
    assert EVICTION_KEY not in control and b'pref("image.cache.size", 2621440);' in control
    assert weight in (500, 1000)
    return control if weight == 500 else control + b'\npref(' + EVICTION_KEY + b', 1000);\n'


SURFACE_KEY = b'"image.mem.surfacecache.max_size_kb"'


def surface_config(control, budget):
    assert SURFACE_KEY not in control and b'pref("image.cache.size", 2621440);' in control
    assert budget in (0, 32768)
    return control if not budget else control + b'\npref(' + SURFACE_KEY + b', 32768);\n'


HEAP_SETTINGS = {
    'nursery12': ('javascript.options.mem.nursery.max_kb', 12288),
    'nursery16': ('javascript.options.mem.nursery.max_kb', 16384),
    'nursery20': ('javascript.options.mem.nursery.max_kb', 20480),
    'nursery32': ('javascript.options.mem.nursery.max_kb', 32768),
    'nursery24': ('javascript.options.mem.nursery.max_kb', 24576),
    'gc16': ('javascript.options.mem.gc_allocation_threshold_mb', 16),
    'empty0': ('javascript.options.mem.gc_min_empty_chunk_count', 0),
    'growth120': ('javascript.options.mem.gc_low_frequency_heap_growth', 120),
    'malloc24': ('javascript.options.mem.gc_malloc_threshold_base_mb', 24),
    'worker16': ('javascript.options.mem.worker.nursery.max_kb', 16384),
    'worker32': ('javascript.options.mem.worker.nursery.max_kb', 32768),
}


def heap_config(control, trial):
    name, value = HEAP_SETTINGS[trial]
    key = json.dumps(name).encode()
    assert key not in control and b'pref("image.cache.size", 2621440);' in control
    return key, control + b'\npref(' + key + b', ' + str(value).encode() + b');\n'


def compare(expected, urls, args):
    variants = json.loads(args.variants)
    assert variants['A'] == {} and len(variants) in (2, 3)
    orders = ['AB','BA','BA','AB'] if len(variants)==2 else ['ABC','BCA','CAB','CBA','BAC','ACB']
    if args.compare_tasks:
        assert variants in ({'A': {}, 'B': {}}, {'A': {}, 'B': {}, 'C': {}})
        configs = {arm:Path(arm+'.js').read_bytes() for arm in 'AB'}
        assert b'image.cache.size' not in configs['A']
        assert b'pref("image.cache.size", 5242880);' in configs['B']
        installed = runtime/'defaults/pref/firerust.js'
        saved_config = installed.read_bytes()
        assert configs['B'] == saved_config
        if 'C' in variants:
            # Vary only the cache size in a copy of the installed saver config.
            key = b'pref("image.cache.size", 5242880);'
            assert configs['B'].count(key) == 1
            expected_c = configs['B'].replace(key, f'pref("image.cache.size", {int(args.cache_mib * 1048576)});'.encode())
            if args.packaged_cache:
                # C comes from a real installer task, not a synthesized pref.
                configs['C'] = Path('C.js').read_bytes()
                assert configs['C'] == expected_c, 'Packaged candidate differs from expected cache-only change'
            else:
                configs['C'] = expected_c
            if args.cache_steps:
                assert args.packaged_cache and args.cache_mib == 2.5 and args.gallery
                assert not (args.trio or args.jpeg_trial or args.expiry_trial or args.latin_square)
                configs = cache_steps(configs['C'])
                print('Cache MiB A=1.75 B=2.5 installed C=2.75, default JPEG scaling')
            elif args.trio:
                assert args.cache_mib == 2
                configs['A'] = configs['B'].replace(key, b'pref("image.cache.size", 3145728);')
                print('Cache MiB A=3 B=5 C=2')
            else:
                if not args.expiry_trial and not args.jpeg_trial:
                    print(f'Cache MiB A=standard B=5 C={args.cache_mib}')
        else:
            orders = ['AB', 'BA']
    if args.latin_square:
        assert len(variants) == 3
        orders = orders[:3]  # ABC, BCA, CAB. Each arm occupies each position once.
    if args.jpeg_pair:
        assert args.jpeg_trial and not args.latin_square and len(variants) == 3
        # C supplies the installed cache config. Compare only A and B.
        del variants['C']
        orders = ['AB','BA','BA','AB','AB','BA']
    if args.eviction_trial or args.surface_budget:
        assert not (args.eviction_trial and args.surface_budget)
        assert args.packaged_cache and args.cache_mib == 2.5 and args.gallery
        assert not (args.jpeg_trial or args.cache_steps or args.expiry_trial or args.latin_square)
        if args.eviction_trial:
            configs = {arm: eviction_config(configs['C'], weight) for arm, weight in [('A', 1000), ('B', 500)]}
            print('Eviction timeweight A=1000 B=500 default; fixed installed 2.5 MiB')
        else:
            configs = {arm: surface_config(configs['C'], budget) for arm, budget in [('A', 32768), ('B', 0)]}
            print('Decoded surface cap A=32 MiB B=installed default; fixed installed 2.5 MiB')
        del variants['C']
        orders = ['AB','BA','BA','AB','AB','BA']
    if args.heap_trial:
        assert args.packaged_cache and args.cache_mib == 2.5 and len(variants) == 3
        assert not (args.eviction_trial or args.surface_budget or args.jpeg_trial or args.cache_steps
                    or args.expiry_trial or args.trio or args.latin_square)
        heap_key, candidate = heap_config(configs['C'], args.heap_trial)
        configs = {'A': candidate, 'B': configs['C']}
        del variants['C']
        orders = ['AB','BA','BA','AB','AB','BA']
        print('Heap trial A=', HEAP_SETTINGS[args.heap_trial], 'B=installed default; fixed 2.5 MiB')
    if args.cache_confirm:
        assert args.cache_steps and not args.jpeg_pair and len(variants) == 3
        del variants['C']
        orders = ['AB', 'BA']
        print('Short confirmation, two measured pairs only. Exclude from six-block replay.')
    if args.reverse:
        orders = [order[::-1] for order in orders]
    expiry = {'A': 15000, 'B': 10000, 'C': 20000} if args.expiry_trial else {}
    if args.short_expiry:
        assert args.expiry_trial
        expiry = {'A': 5000, 'B': 10000, 'C': 7500}
    if expiry:
        assert args.packaged_cache and args.cache_mib == 2.5
        print('Fixed 2.5 MiB compressed cache, decoded image minimum expiration (ms)', expiry)
    jpeg = {}
    if args.jpeg_trial:
        assert args.packaged_cache and args.cache_mib == 2.5 and args.gallery and not expiry
        jpeg = {'A': '1.25', 'B': None, 'C': '1.75'}
        print('2.5 MiB installed cache, JPEG min-factor (B unchanged)', jpeg)
    seed_arm = 'B' if args.trio or expiry or jpeg or args.cache_steps or args.eviction_trial or args.surface_budget or args.heap_trial else 'A'
    warm = ''.join(reversed(orders[0]))
    rows = {arm: [] for arm in variants}
    assert not (profile/'user.js').exists() and not snapshot()[1]
    original = profile.with_name('ram-original')
    seed = prefs.read_bytes()
    exe = sha256(app/'FireRust.exe')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    profile.rename(original)
    try:
        for arm, prefs_map in variants.items():
            path = profile.with_name('ram-'+arm)
            shutil.copytree(original, path)
            settings = {'marionette.port':port, 'browser.preonboarding.enabled':False, **prefs_map}
            (path/'user.js').write_text(''.join(f'user_pref({json.dumps(k)}, {json.dumps(v)});\n'
                                                for k,v in settings.items()),encoding='utf-8')
            with (path/'prefs.js').open('ab') as out:
                out.write(f'\nuser_pref("firerust.test.ram", "{arm}");\n'.encode())
        print('CONFIG', variants, orders, len(urls), args.tabs, args.seconds, flush=True)
        for i,arm in enumerate(warm + ''.join(orders)):
            path = profile.with_name('ram-'+arm)
            measured = i >= len(warm)
            clone = args.compare_tasks and measured
            if clone:
                # Reuse the shared seed's post-warmup state byte-for-byte, including the probe token.
                # Only delete the disposable copy after the browser has exited.
                shutil.copytree(profile.with_name('ram-'+seed_arm), profile)
            else:
                path.rename(profile)
            try:
                if args.compare_tasks:
                    effective_config = configs['C'] if expiry or jpeg else configs[arm]
                    installed.write_bytes(effective_config)
                    if jpeg:
                        assert JPEG_KEY not in effective_config
                        configure_jpeg(prefs, jpeg[arm])
                    if expiry:
                        # Only change disposable copies. Keep the seed identical across measured arms.
                        change_expiry(prefs, expiry[arm])
                    verify_no_cache_override(profile)
                    if args.eviction_trial or args.surface_budget or args.heap_trial:
                        key = heap_key if args.heap_trial else EVICTION_KEY if args.eviction_trial else SURFACE_KEY
                        for name in ('prefs.js', 'user.js'):
                            assert key not in (profile/name).read_bytes(), name
                row = run(port, urls, args)
                if args.compare_tasks:
                    assert installed.read_bytes() == effective_config
                    if jpeg:
                        raw = prefs.read_bytes()
                        assert raw.count(JPEG_KEY) == int(arm != 'B')
                        if arm != 'B':
                            assert jpeg_line(jpeg[arm]) in raw.splitlines()
                    if expiry:
                        assert expiry_line(expiry[arm]) in prefs.read_bytes().splitlines()
                    verify_no_cache_override(profile)
                    if args.eviction_trial or args.surface_budget or args.heap_trial:
                        key = heap_key if args.heap_trial else EVICTION_KEY if args.eviction_trial else SURFACE_KEY
                        for name in ('prefs.js', 'user.js'):
                            assert key not in (profile/name).read_bytes(), name
                marker = seed_arm if clone else arm
                assert f'user_pref("firerust.test.ram", "{marker}");'.encode() in prefs.read_bytes()
            except BaseException:
                kill_runtime()
                raise
            finally:
                if not snapshot()[1]:
                    if clone:
                        shutil.rmtree(profile)
                    else:
                        profile.rename(path)
            assert sha256(app/'FireRust.exe') == exe
            verify_runtime(expected, f'after launch {i+1}')
            if measured:
                rows[arm].append(row)
            print('RESULT' if measured else 'WARMUP',arm,json.dumps(row),flush=True)
        for arm, trials in rows.items():
            assert len(trials) == len(orders)
            keys = sorted(set.intersection(*(set(t) for t in trials)))
            if 'idleSamplesComplete' in keys:
                keys.remove('idleSamplesComplete')
                complete = sum(t['idleSamplesComplete'] for t in trials)
                print('Idle USS coverage', arm, complete, 'of', len(trials))
            print('MEDIAN',arm,json.dumps({k:round(median(t[k] for t in trials),4) for k in keys}))
        if args.compare_tasks:
            report_cache_pairs(rows)
    finally:
        if args.compare_tasks and not snapshot()[1]:
            installed.write_bytes(saved_config)
            assert installed.read_bytes() == saved_config
        if not profile.exists():
            original.rename(profile)
    assert prefs.read_bytes() == seed and not (profile/'user.js').exists()


if __name__ == '__main__':
    assert not os.getenv('GH_TOKEN') and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    parser = argparse.ArgumentParser()
    parser.add_argument('--variants', required=True)
    parser.add_argument('--tabs', type=int, default=8)
    parser.add_argument('--sites', type=int, default=8)
    parser.add_argument('--seconds', type=int, default=25)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--gallery', action='store_true')
    parser.add_argument('--compare-tasks', action='store_true')
    parser.add_argument('--cache-mib', type=float, choices=(1, 2, 2.5, 3, 4, 8), default=8)
    parser.add_argument('--latin-square', action='store_true')
    parser.add_argument('--rest', type=int, choices=range(0, 61), default=0)
    parser.add_argument('--cache-html', action='store_true')
    parser.add_argument('--same-site', action='store_true')
    parser.add_argument('--trio', action='store_true')
    parser.add_argument('--mixed', action='store_true')
    parser.add_argument('--scroll', action='store_true')
    parser.add_argument('--cache-confirm', action='store_true')
    parser.add_argument('--cache-steps', action='store_true')
    parser.add_argument('--jpeg-pair', action='store_true')
    parser.add_argument('--jpeg-trial', action='store_true')
    parser.add_argument('--short-expiry', action='store_true')
    parser.add_argument('--expiry-trial', action='store_true')
    parser.add_argument('--packaged-cache', action='store_true')
    parser.add_argument('--text-only', action='store_true')
    parser.add_argument('--eviction-trial', action='store_true')
    parser.add_argument('--surface-budget', action='store_true')
    parser.add_argument('--heap-trial', choices=tuple(HEAP_SETTINGS))
    parser.add_argument('--heap-light', action='store_true')
    args = parser.parse_args()
    assert not args.heap_light or args.heap_trial
    if args.packaged_cache:
        assert args.compare_tasks and not args.trio and 'C' in json.loads(args.variants)
    if args.text_only:
        assert not args.gallery and not args.mixed
    if args.mixed:
        assert args.gallery and args.tabs % 2 == 0
    if args.trio:
        assert args.compare_tasks and 'C' in json.loads(args.variants)
    assert 1 <= args.sites <= args.tabs <= 16 and 10 <= args.seconds <= 90
    if args.jpeg_trial or args.cache_steps or args.eviction_trial or args.surface_budget:
        # Two thumbnail sizes per gallery. Use the same fixture in all arms.
        assert HTML.count(b'img{width:480px;height:300px}') == 1
        HTML = HTML.replace(b'img{width:480px;height:300px}',
                            b'img{width:480px;height:300px}img:nth-of-type(even){width:320px;height:200px}')
    with ExitStack() as stack:
        urls = sites(stack, args.sites, args.gallery, args.cache_html, args.eviction_trial or args.surface_budget)
        with_fixed_runtime(lambda expected: compare(expected,urls,args))
    print('PASS installed RAM trials, retained state, JS/CSS, images, launcher and runtime')





