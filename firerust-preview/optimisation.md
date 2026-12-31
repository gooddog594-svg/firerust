# FireRust optimisation log

## 18 December 2026, 00:37 London

[Windows package checks](https://github.com/gooddog594-svg/firerust/actions/runs/50183850652) passed before this change. [Portable comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50193798223) ran six headless launches on the same SHA-256 checked v0.18.1-preview.1 ZIP, swapping only the Rust launcher. Both followed the bundled homepage after copying to a path containing spaces. The old launcher reset a chosen about:blank after another copy. The candidate preserved it and skips rewriting preferences for custom homepages. No RAM or CPU claim.

Next, benchmark the resident launcher cost on the same ZIP using alternating trial order and total process private bytes. Keep release checks separate.

## 18 December 2026, 01:36 London

[Portable idle comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50202120054) used fresh profiles on the verified 0.18.1 runtime. Desktop launches omit the wait flag. Command-line screenshot completion passed. ABBA trial medians of five samples after 12 seconds were 438.62, 420.20, 416.79 and 433.91 MiB private bytes. Baseline averaged 436.27 MiB and candidate 418.50 MiB. Six Firefox processes remained in both. The Rust launcher alone accounted for 1.00–1.05 MiB of confirmed savings. Two trials each cannot attribute the rest to the flag.

Next, isolate the wait flag against 72f38d6 with the same compiler flags and repeated launches. Retain only if beneficial. Profile and package gates remain required.

## 18 December 2026, 02:36 London

[Ten Windows trials](https://github.com/gooddog594-svg/firerust/actions/runs/50209953912) on the verified v0.18.1 ZIP averaged 437.05 MiB stock (2), 431.04 MiB with wait (4), 430.07 MiB without (4). The flag comparison split two wins each across adjacent pairs. Reverted flag removal. Only the roughly 1 MiB launcher saving is consistent. Both empty and invalid UTF-8 location markers recovered while preserving about:blank. A missing marker still denotes first use.

[Restored suite](https://github.com/gooddog594-svg/firerust/actions/runs/50210793555) passed recovery and CLI checks. Stock 436.14 vs candidate 440.63 MiB (two trials each) contradicts the initial total-memory gain. No reliable whole-browser reduction.

Next, test multi-tab image memory with decoded images and measured return-to-tab latency.

## 18 December 2026, 03:36 London

[Image expiry comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50217962747) added a twelve-tab decoded PNG workload, checking active preference values, image decoding and two animation frames on return. Four headless ABBA runs used the same verified portable v0.18.1 runtime. Changing 10 s to 3 s gave early private memory 518.8 → 519.4 MiB, late 475.0 → 472.3 MiB, one-core CPU 7.18 → 4.56%, and average trial median return 35.5 → 35.8 ms. Keep 10 s. Memory changes were small and CPU samples varied with run order. No shipping preference change.

Next, repeat in reversed order with a warmup and separate switch CPU measurement to check for extra decoding cost.

## 18 December 2026, 04:40 London

[Warm BAAB retest](https://github.com/gooddog594-svg/firerust/actions/runs/50225810080) excluded one warmup and measured CPU separately over 12 tab returns. Stock 10 s vs 3 s had early private memory 519.45 vs 519.30 MiB, median return 46.5 vs 47 ms and total switch CPU 617 vs 758 ms (two trials each). Stock late memory varied from 474.4 to 586.0 MiB and idle CPU from 6.08 to 15.12% of one core. The apparent average saving depends on a single high sample. Reject shorter expiry and keep 10 s.

Next, test smaller Rust launcher binaries with identical functionality using release compiler settings. Compare size and repeated startup to first rendered local page against the verified portable package.

## 18 December 2026, 05:33 London

[Launcher comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50232329303) used the verified 0.18.1 runtime, one warmup and six balanced headless screenshots per build. Stock, same-source control and compact Rust launchers measured 271360, 271872 and 249344 bytes. Median time to screenshot file appearance was 423, 425 and 429 ms with 10 ms polling. All JS/CSS pixel checks passed. LTO saved 22 KiB vs control, with no established startup gain. [Both package tests](https://github.com/gooddog594-svg/firerust/actions/runs/50232487681) passed using the compact flags in firerust-optimise.yml. Release flags remain unchanged.

Next, repeat with higher resolution and more trials before adopting compact flags. Reject if slowdown repeats.

## 18 December 2026, 06:39 London

[72 warm launches](https://github.com/gooddog594-svg/firerust/actions/runs/50240700250) used Windows process start and screenshot creation timestamps with JS/CSS pixel checks. Median stock, control and compact times were 425.6, 427.5 and 429.7 ms. Compact lost 16 of 24 matched comparisons to control. Rejected the 22 KiB tradeoff. [Restored package checks](https://github.com/gooddog594-svg/firerust/actions/runs/50240984986) passed. This measures headless output, not interactive readiness.

Next, test missing portable marker recovery with an existing profile and an explicit blank homepage. Distinguish an existing profile from a fresh extraction without modifying user choices.

## 18 December 2026, 07:32 London

[Ten Windows launches](https://github.com/gooddog594-svg/firerust/actions/runs/50248797423) used the verified v0.18.1 portable runtime. A missing marker now triggers first-run setup only if neither places.sqlite nor compatibility.ini exists. Both versions located the logo page on fresh extraction and relocation. Stock reset about:blank after marker loss. The candidate preserved it, recreated the marker and kept the choice on reopen. Without the marker, a previously bundled URL cannot reliably be distinguished from a custom local URL.

Next, check whether the installer preserves existing homepage choices on upgrade, including about:blank. Keep fresh installs on the logo page.

## 18 December 2026, 08:43 London

[Windows installer comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50258507105) verified matching xul.dll hashes. Reinstalling v0.18.1 replaced about:blank with the logo page. The candidate skips profile initialisation on upgrade, preserving prefs.js byte for byte with blank and custom homepages. Fresh logo rendering, both JS/CSS launch checks and uninstall passed. Existing profiles keep their settings, including old tuning values.

Next, test reducing background work from unused dashboard feeds on the verified portable runtime. Measure idle CPU and RAM with balanced fresh profiles before adopting changes.

## 18 December 2026, 09:37 London

[Windows feed test](https://github.com/gooddog594-svg/firerust/actions/runs/50266961522) rejected disabling five Activity Stream preferences together. On the same v0.18.1 runtime, idle private memory averaged 393.5 → 381.1 MiB and CPU 8.74 → 8.00% of one core. After eight new tabs, memory fell from 478.0 to 470.1 MiB but CPU rose from 1.02 to 1.37% in two consistently worse trials. Logo CSS passed. Headless ABBA with fresh profiles, one excluded warmup and 20-second samples. Some stock preferences varied at startup.

Next, isolate Activity Stream telemetry alone with longer settling and reverse trial order. Keep defaults pending repeatable gains without CPU regression.

## 18 December 2026, 10:38 London

[Telemetry alone](https://github.com/gooddog594-svg/firerust/actions/runs/50276414463) rejected. Verified v0.18.1 portable runtime, headless fresh profiles, BAAB after warmup, 30 s idle and 15 s tab settling. Mean private MiB fell from 420.05 to 418.40 idle but rose from 456.65 to 458.95 with eight extra tabs. CPU changes (2.655 → 2.575 and 0.625 → 0.550% of one core) were within trial variation. Logo and preference checks passed. No shipping change.

Next, measure repeat portable startup and profile writes with an unchanged profile against v0.18.1. Check whether redundant writes can be skipped safely.

## 18 December 2026, 11:36 London

[Windows portable test](https://github.com/gooddog594-svg/firerust/actions/runs/50286942714) used identical verified v0.18.1 runtimes. After moving the folder with prefs.js missing, baseline exited 1. Candidate rendered a screenshot and Gecko regenerated prefs.js. Missing settings cannot be restored. Neither launcher changed prefs or marker timestamps across four warm version probes each (ABBA BAAB, median 85.5 vs 77 ms). These probes do not measure interactive startup.

Next, validate both candidate packages with downloaded artifact hashes, JS/CSS and profile tests before considering release.

## 18 December 2026, 12:41 London

[Windows 0.18.2 candidate](https://github.com/gooddog594-svg/firerust/actions/runs/50296598712) at f634cebb5680fc9bc21cab64af93730e39023fac passed after switching to a bounded, run-specific artifact download. Both downloaded packages matched SHA256SUMS.txt (manifest SHA256 215181E785D5587A8717C36D515166345E2A038C08957C334CEBF00C8679F251). Launch, JS/CSS, profile isolation, upgrade and desktop launcher checks passed. No release yet.

Next, retest the exact windows-x64 artifact after moving an active portable profile. Reuse these bytes for any release after confirming the hashes again.

## 18 December 2026, 14:12 London

[Six Windows launches](https://github.com/gooddog594-svg/firerust/actions/runs/50306426720) with identical xul.dll confirmed both packages followed the logo URL through spaces and a hash character. Only 0.18.2 retained about:blank on the second move. [Published v0.18.2-preview.1](https://github.com/gooddog594-svg/firerust/releases/tag/v0.18.2-preview.1) after [downloaded draft hashes passed](https://github.com/gooddog594-svg/firerust/actions/runs/50312638753). Future experiment, measure interactive first paint on reused profiles. No further builds in this window.

## 18 December 2026, 17:11 London

[Visible startup test](https://github.com/gooddog594-svg/firerust/actions/runs/50346261568) rejected high priority synchronous logo decoding. Median time to visible orange pixels in the foreground Gecko window rose from 1382.5 to 1421.5 ms (+2.8%). Same SHA-256 verified v0.18.2 portable runtime and reused profile, two warmups then ABBA BAAB. Screen sampling estimates logo paint, not input readiness. Production unchanged.

Next, compare a losslessly optimised PNG with identical decoded pixels using the same test and reversed order.

## 18 December 2026, 18:10 London

[Windows logo test](https://github.com/gooddog594-svg/firerust/actions/runs/50357226266) rejected lossless PNG re-encoding. Identical RGBA pixels cost 14,437 bytes versus 13,513 stock. Median visible logo time was 1,001.5 versus 996 ms on the same verified v0.18.2 runtime and reused profile (two warmups, eight measured launches each). No shipping change.

Next, measure idle process memory and CPU after startup on reused profiles with and without speculative connections. Verify the preference is active before testing.

## 18 December 2026, 19:17 London

Speculative URL bar and Places connections already disabled. [Foreground Windows trial](https://github.com/gooddog594-svg/firerust/actions/runs/50368374102) tested a 5 s SpiderMonkey compaction delay against 15 s on verified v0.18.2, reused profile, ABBA BAAB. Median private memory 411.84 → 412.96 MiB, visible logo 951.5 → 899.5 ms with a 3539 ms candidate outlier. CPU at 20–40 s fell from 0.780 to 0.156% of one core but work could simply move earlier. No change accepted.

Next, measure cumulative CPU from launch through 60 s with reversed ordering and include early memory peaks.

## 18 December 2026, 20:10 London

[First-minute Windows test](https://github.com/gooddog594-svg/firerust/actions/runs/50377426213) rejected the 5 s compaction delay. On verified v0.18.2 with a reused profile (BAAB ABBA), median observed Gecko CPU rose from 2.071 to 2.094 s despite faster logo paint (751 → 726 ms) and lower private memory (early sampled peak 540 → 528 MiB, late 401 → 394 MiB). First pair had extreme values including 15.938 CPU seconds for the candidate. Sampling after paint misses short-lived processes. Keep 15 s.

Next, use full-minute warmups before comparing idle and eight-tab memory with a smaller decoded image cache on image-heavy local pages. Check tab revisit latency.

## 18 December 2026, evening

[Windows image trial](https://github.com/gooddog594-svg/firerust/actions/runs/50381322046) tested a 64 MiB decoded cache limit on verified v0.18.2. Four headless trials each, fresh profiles, BAAB ABBA after warmup. Median early private memory fell from 588.9 to 556.5 MiB but later rose from 492.7 to 496.1 MiB. Median revisit time fell from 35.5 to 31.75 ms and switching CPU fell from 398.5 to 375.0 ms. Idle CPU varied up to 9.52%. No adoption.

Next, repeat with longer settling and a 96 MiB limit to check sustained memory and CPU.

## 18 December 2026, 21:25 London

[96 MiB image cache](https://github.com/gooddog594-svg/firerust/actions/runs/50388735237) rejected on verified v0.18.2. Four headless trials per arm, ABBA BAAB, fresh profiles. Median eight-tab private memory during seconds 25–55 barely changed (472.45 → 471.50 MiB), CPU rose from 0.21 to 0.415% of one core and homepage idle memory rose from 436.2 to 444.35 MiB. Median revisit time improved from 42.75 to 39.25 ms. Defaults unchanged.

Next, test portable startup recovery when both the marker and prefs.js are missing, preserving surviving profile data.

## 18 December 2026, 22:08 London

[Portable recovery ABBA](https://github.com/gooddog594-svg/firerust/actions/runs/50398438192) used the same verified v0.18.2 runtime. With initial prefs and marker missing, stock failed twice. Candidate rendered twice, seeded the logo URL and preserved the test file. Both subsequent launches after removing prefs and marker again passed. This recovers startup only, not lost settings or the full packaged defaults.

Next, provide a clean fallback copy of the shipped defaults for incomplete profiles and verify full preference parity without replacing surviving user choices.

## 18 December 2026, 22:42 London

[Embedded defaults](https://github.com/gooddog594-svg/firerust/actions/runs/50403350336) restored byte-identical initial preferences on the verified 0.18.2 runtime, preserved a custom preference and passed four recovery launches. Stock failed twice. [Full package build](https://github.com/gooddog594-svg/firerust/actions/runs/50403514804) was cancelled during Inno Setup. No release.

Next, verify the packaged launcher and both downloads before further tuning.

## 18 December 2026, 23:08 London

[Downloaded Windows packages](https://github.com/gooddog594-svg/firerust/actions/runs/50406753317) passed SHA-256, launch, JS/CSS, profile and upgrade checks using v0.18.2 as the installer baseline. The new ZIP recovery check produced identical preference hashes on two clean and two missing-file launches. This verifies defaults only. No release.

Next, compare visible logo startup on reused profiles with the packaged recovery launcher versus v0.18.2, checking identical runtime hashes.

## 19 December 2026, 00:08 London

[Packaged launcher test](https://github.com/gooddog594-svg/firerust/actions/runs/50415517775) swapped only the executable on one reused profile. Both ZIPs verified, Gecko and homepage hashes identical. After four warmups, 12 launches each in balanced order gave median visible logo times of 940 ms (0.18.2) and 923 ms (recovery build). All launchers exited successfully. The 17 ms difference is close to the screen sampling interval, so no speedup claimed.

Next, test removing the redundant profile directory creation attempt on repeat portable launches while checking missing-directory recovery.

## 19 December 2026, 00:11 London

[Windows directory recovery and startup](https://github.com/gooddog594-svg/firerust/actions/runs/50415800211) passed. Skipping directory creation on repeat launches gave no measurable gain (1388.5 ms stock vs 1392 ms candidate, 12 launches each on one v0.18.2 profile). Reverted the optimisation and kept the missing-directory test.

Next, test preservation of customised preferences when an interrupted move leaves a stale marker.

## 19 December 2026, 00:47 London

[Windows relocation comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50420311911) found v0.18.2 edited a comment instead of the live homepage twice. In-place line replacement passed both large CRLF cases. Reused profile median logo paint was 1482.5 vs 1498 ms across 12 launches each, within one sampling interval. No speed or RAM claim.

Next, measure peak launcher memory during large-profile moves and check custom homepage preservation.

[Windows relocation stress test](https://github.com/gooddog594-svg/firerust/actions/runs/50422424839) — verified v0.18.2-preview.1 runtime, ABBA BAAB, 8 MiB synthetic prefs, longer destination. Median launcher peak working set 20.736 → 12.754 MiB (−38.5%). Candidate preserved custom home and exact relocated bytes. Headless version probe only. Next measure reused-profile interactive paint with normal prefs.

[19 Dec responsive paint](https://github.com/gooddog594-svg/firerust/actions/runs/50429478353) — visible foreground logo plus WM_NULL reply on one reused v0.18.2 profile, four warmups then 12 balanced trials each. Stock 1320.5 ms vs compact candidate 1331.5 ms median. Saved 35 KiB of launcher disk space but no startup gain within 16 ms polling. Keep flags experimental. Next compare default flags with identical responsiveness check and startup CPU.

[19 Dec 03:10 Windows](https://github.com/gooddog594-svg/firerust/actions/runs/50435659586) — verified v0.18.2 vs current standard launcher, one reused profile, 12 balanced launches each. Median responsive paint 794 → 768 ms. At 4 s live Gecko tree private memory 504.2 → 490.8 MiB, cumulative CPU 1836 → 1844 ms. Excludes exited processes. Mixed result, no promotion. Next repeat with 30 s idle sampling to test persistence.

[19 Dec 04:15 idle follow-up](https://github.com/gooddog594-svg/firerust/actions/runs/50441676221) — four balanced trials each, verified v0.18.2 vs current launcher. Responsive paint medians 853.5 → 982.5 ms (one candidate 2776 ms), private MiB at 4 s 536.87 → 537.30 and 34 s 409.66 → 408.72. Surviving processes used 289 → 383 ms CPU during 30 s idle. Earlier memory gain did not replicate. Reject promotion. Next run identical stock launchers under both labels to quantify runner noise.

[19 Dec 05:14 stock calibration](https://github.com/gooddog594-svg/firerust/actions/runs/50447211639) — byte-identical v0.18.2 launchers, 4 trials per label. Median responsive paint 1051 / 1107.5 ms, 34 s private memory 410.85 / 409.48 MiB, idle CPU 391 / 445 ms. Trial index 6 again took ~2.76 s. No promotion. Next give warmups the full idle period and counterbalance the first label across blocks.

[19 Dec 06:08 full warmups](https://github.com/gooddog594-svg/firerust/actions/runs/50451895979) — verified v0.18.2 vs current launcher, BAAB ABBA after four 34 s warmups on one candidate-initialised profile. Median responsive paint 1093 → 1065.5 ms, private at 34 s 404.70 → 396.98 MiB, idle CPU 453 → 445.5 ms. Small mixed-history sample, no promotion. Next isolate profile defaults with separate reused profiles and compare eight local tabs.

[19 Dec 07:09 eight loopback pages](https://github.com/gooddog594-svg/firerust/actions/runs/50457502357) — separate reused profiles, four balanced trials per launcher, verified v0.18.2 runtime. All JS/layout callbacks passed. Median responsive foreground paint 1295 → 1185.5 ms, 34 s private MiB 428.28 → 428.95, idle CPU ms 422 → 430. No resource win. Next replicate reversed order with image-heavy pages before considering promotion.

[19 Dec 08:11 image tabs](https://github.com/gooddog594-svg/firerust/actions/runs/50462983603) — ABBA BAAB, four measured launches each on separate reused profiles, verified v0.18.2 vs current launcher. All 32 JPEG decodes and eight layout checks per launch passed. Responsive foreground paint 1286 → 1210.5 ms, median 38 s private memory 432.35 → 422.15 MiB, live-tree idle CPU 430 → 429.5 ms. Memory gap narrowed in block two. Next repeat with visible images and measure tab reactivation cost.

[19 Dec 09:13 visible image tabs](https://github.com/gooddog594-svg/firerust/actions/runs/50468613745) — 64/64 switches passed after idle. Four balanced trials each, verified v0.18.2 vs candidate. Median responsive startup 1051 → 991 ms, private memory 433 → 431.65 MiB, idle CPU 351.5 → 344 ms. Median per-run switch time (key to decode, two frame callbacks and loopback) worsened 35.5 → 40.25 ms. Hold promotion. Next isolate surface cache expiry by retaining stock expiry on candidate.

[19 Dec 10:12 expiry trial](https://github.com/gooddog594-svg/firerust/actions/runs/50474082284) — byte inspection confirmed v0.18.2 sets 10000 ms, candidate omitted override. Four balanced trials each, all 64 switches passed. Median switch 35.75 → 27.75 ms, idle CPU 375 → 312.5 ms, 38 s private 433.48 → 433.60 MiB, startup 1212.5 → 1253.5 ms. Reject startup regression. Next reverse order and compare both candidate variants against stock to isolate expiry.

[19 Dec 11:17 three-way trial](https://github.com/gooddog594-svg/firerust/actions/runs/50479423969) — all six launch orders, 144 switches passed. Verified v0.18.2 / no expiry override / current 10 s medians: responsive paint 1230 / 1207.5 / 1180.5 ms, private at 38 s 433.10 / 435.07 / 434.17 MiB, idle CPU 422 / 351.5 / 406.5 ms, switch 36.75 / 35.5 / 33.25 ms. Earlier 22% switch gain did not replicate. Reject expiry removal for higher memory. Next isolate surface cache size factor with 10 s expiry fixed.

[19 Dec 12:19 cache trial](https://github.com/gooddog594-svg/firerust/actions/runs/50485067450) — verified v0.18.2 / factor 16 / current factor 8, all 10 s expiry. Six balanced orders, 144 switches passed. Median startup 1228 / 1303.5 / 1286.5 ms, 38 s private MiB 433.55 / 433.02 / 434.34, idle CPU ms 398.5 / 367.5 / 367, switch ms 36 / 32.75 / 33.25. Reject factor 16 for slower startup with negligible memory savings. Next test JS idle compaction delay under transient allocations.

[19 Dec 13:24 JS allocation trial](https://github.com/gooddog594-svg/firerust/actions/runs/50491283780) — verified v0.18.2 / 5 s delay / current 15 s. Six balanced orders, 144 switches retained JS state. Median responsive paint 1162 / 1170 / 1195.5 ms, private at 38 s 463.87 / 487.05 / 465.34 MiB, idle CPU 492 / 383 / 453 ms, switch 39.5 / 37.25 / 32.75 ms. Reject 5 s for +23.18 MiB vs stock. Next sample memory at 12, 24 and 60 s with a 20 s delay.

[19 Dec 14:36 minute trial](https://github.com/gooddog594-svg/firerust/actions/runs/50497428647) — spaced inputs after callback timeout. All 144 switches passed across six balanced orders. Verified v0.18.2 vs 20 s delay, median paint 1234.5 → 1206 ms, idle CPU 484.5 → 476.5 ms, switch 42 → 40.5 ms. Private MiB at 24 s rose 493.64 → 519.05 despite 473.32 → 470.41 at 60 s. Reject delayed cleanup. Next test a 12 s delay for earlier recovery.

[19 Dec 15:27 12 s compaction](https://github.com/gooddog594-svg/firerust/actions/runs/50502454575) — six balanced orders, 144 switches passed. Verified v0.18.2 vs 12 s median private MiB at 20/24/60 s 522.75/492.26/469.66 → 484.52/468.19/469.26. Idle CPU 398.5 → 383 ms but responsive paint 1062.5 → 1079 ms and switches 35 → 40 ms. Reject transient gain. Next measure CPU and latency on return at 20 s during the largest memory gap.

[19 Dec 16:11 early return](https://github.com/gooddog594-svg/firerust/actions/runs/50508339421) — six balanced orders, 144 switches passed. Verified v0.18.2 vs 12 s median paint 1082 → 1001.5 ms, private at 20 s 516.46 → 483.89 MiB and after switches 485.17 → 483.25 MiB. CPU 20–24 s 734.5 → 601.5 ms (current 15 s launcher 578 ms). Switching slowed 34.5 → 36.25 ms. Keep 15 s. Next isolate portable profile relocation with non-ASCII paths and retained user preferences.

[19 Dec 17:03 Unicode moves](https://github.com/gooddog594-svg/firerust/actions/runs/50514705986) — verified v0.18.2 runtime, ABBA BAAB. With BOM + CRLF markers, stock relocated 0/2 bundled URLs vs candidate 2/2. Both preserved custom homes 2/2 and avoided repeat prefs writes. Headless version probes only. Next verify visible logo paint after moves with the same special characters.

[19 Dec 18:12 relocated paint](https://github.com/gooddog594-svg/firerust/actions/runs/50521758149) — verified v0.18.2 runtime, 16/16 responsive logo and saved URL checks passed including four candidate-only BOM + CRLF moves. Four balanced normal moves per launcher, median 1280 → 1291.5 ms within 16 ms sampling. No speed gain. Next check interrupted moves where prefs update succeeds but marker replacement fails.

[19 Dec 19:03 blocked moves](https://github.com/gooddog594-svg/firerust/actions/runs/50527222312) — ABBA BAAB on verified v0.18.2 runtime. Read-only prefs or marker left 8/8 temporary files on stock vs 0/8 on candidate. All candidate retries preserved exact preferences and repaired location without rewriting already moved prefs. Headless version checks only. Next force temporary name collisions and verify unrelated files survive.

[19 Dec 19:07 collision tests](https://github.com/gooddog594-svg/firerust/actions/runs/50527629960) — both profile targets succeeded with 1 or 15 occupied names and safely refused all 16 occupied. All 64 pre-existing files survived. Balanced blocked-write probes repeated 8 stock leaks vs zero candidate. Next verify real logo startup and preferences after interrupted marker recovery.

[19 Dec 20:04 interrupted moves](https://github.com/gooddog594-svg/firerust/actions/runs/50533227871) — all 12 visible retries repaired markers, retained the test preference and rendered a responsive logo. Candidate left no temporary files in eight retries including four edited markers. Four balanced trials per launcher on verified v0.18.2 runtime, median 1576 → 1537 ms. Small sample. Next test blocked prefs replacement before marker update with the same visible checks.

- [Windows blocked prefs recovery](https://github.com/gooddog594-svg/firerust/actions/runs/50539200181) — all 12 failed writes preserved prefs and marker bytes, then recovered on launch, including four candidate BOM cases. No candidate temp leaks. Reused-profile responsive logo median 1545.5 ms v0.18.2-preview.1 vs 1542 ms candidate (same runtime, BAAB/ABBA, four each, candidate max 1744 ms). Inconclusive for speed. Next rehearse both packages with read-only CI.

- [Preference migration checks](https://github.com/gooddog594-svg/firerust/actions/runs/50542270454) — two Rust tests and Windows recovery passed. Reused-profile responsive logo median 1191.5 ms baseline vs 1189.5 ms candidate (four each, same v0.18.2 runtime). No speed claim. Next measure first-run allocations separately.

- [Windows first-run stress](https://github.com/gooddog594-svg/firerust/actions/runs/50542748997) vs pinned 0.18.3, four balanced measurements each. Synthetic 8 MiB prefs, identical output, launcher median peak working set 28.80 → 20.76 MiB (-27.9%). Does not measure browser RAM. Reused relocated responsive logo 1444.5 → 1449 ms, inconclusive. Next check realistic prefs sizes and idle browser memory.

- Reserved prefs capacity before reading. [8 MiB stress](https://github.com/gooddog594-svg/firerust/actions/runs/50543674394) launcher peak 28.83 → 12.76 MiB, identical output. [128 KiB](https://github.com/gooddog594-svg/firerust/actions/runs/50544081966) 5.28 → 5.03 MiB. [Settled](https://github.com/gooddog594-svg/firerust/actions/runs/50544466091) and [reversed](https://github.com/gooddog594-svg/firerust/actions/runs/50545229972) CPU and paint deltas changed sign. [Unmoved reuse](https://github.com/gooddog594-svg/firerust/actions/runs/50546000646) 887 → 926.5 ms, 426.67 → 427.63 MiB private, 0.55 → 0.62% core. Four per build, unchanged marker, noisy. Hold release pending further trials. Next isolate multi-tab memory.

- [Windows focus repair](https://github.com/gooddog594-svg/firerust/actions/runs/50548331301) passed. Explicitly foreground verified Gecko after synthetic input. Four trials each vs 0.18.3, median responsive logo 953 → 969 ms, 128 KiB initialization 5.26 → 4.95 MiB. Seven Ctrl+T requests, private 421.87 → 424.10 MiB, CPU 1.25 → 0.94% core. Tab count unverified, no general gain claimed. Next verify tab count before sampling.

- 20 Dec. Fixed fixture-only script permission and verified eight distinct JS titles. Rejected 2s background timer override. [Initial](https://github.com/gooddog594-svg/firerust/actions/runs/50577450869) CPU advantage disappeared [after settling](https://github.com/gooddog594-svg/firerust/actions/runs/50577946419) (0.25 → 0.31% core, paint 1214 → 1300 ms). [Without override](https://github.com/gooddog594-svg/firerust/actions/runs/50578725268) vs 0.18.3, four per build, paint 1209 → 1178 ms, private 436 → 426 MiB, CPU 0.37 → 1.81%. Hold. Next isolate process churn with interval samples.

- [Interval sampling](https://github.com/gooddog594-svg/firerust/actions/runs/50579551918) found two exits per initial eight-tab trial. [Matched warmups](https://github.com/gooddog594-svg/firerust/actions/runs/50580375946) isolated both, zero exits across eight measured trials. v0.18.3 → candidate private 418.31 → 418.55 MiB, CPU 0.342% core each, responsive logo 1476.5 → 1552.5 ms. No browser gain. Next reverse profile order and check paint variance.

- [Reverse order, 17s settling](https://github.com/gooddog594-svg/firerust/actions/runs/50581389622) paint 1048.5 → 1229.5 ms, CPU 0.47 → 0.75%, private 415.89 → 416.83 MiB. Reject promotion. Next run identical stock launchers in both locations to quantify bias.

- [Identical stock](https://github.com/gooddog594-svg/firerust/actions/runs/50582390083) differed by 139.5 ms. Fixed reference path and crossed over warmed profiles. [Forward](https://github.com/gooddog594-svg/firerust/actions/runs/50583379386) paint 1244.5 → 1128 ms, [reverse](https://github.com/gooddog594-svg/firerust/actions/runs/50584340708) 792.5 → 824.5 ms. Mixed private memory and CPU, no general improvement. Next isolate single-page launch from eight-tab loading.

- [Separate desktop paint](https://github.com/gooddog594-svg/firerust/actions/runs/50585270490) no arguments, four each across two reused profiles. 952.5 → 969 ms. Eight-tab private 416.83 → 417.60 MiB and CPU 0.62 → 0.69% core. Hold. Next test normal desktop launches in reverse order.

- [Reverse desktop](https://github.com/gooddog594-svg/firerust/actions/runs/50586290645) 878 → 889.5 ms, 409.92 → 409.65 MiB and 0.34 → 0.37% core. Six of eight pairs slower overall. Next isolate launch-to-process time from visible paint before promotion.

- [Launcher exit](https://github.com/gooddog594-svg/firerust/actions/runs/50587842068) 10.22 → 10.10 ms. Rejected [sync priority](https://github.com/gooddog594-svg/firerust/actions/runs/50588777161) and [async](https://github.com/gooddog594-svg/firerust/actions/runs/50589812912) logo decoding (+12.5 and +18 ms median). [Original logo, finer sampling](https://github.com/gooddog594-svg/firerust/actions/runs/50590825083) exit 10.66 → 10.75 ms, paint 1072 → 1128 ms, private 420.07 → 419.16 MiB, CPU both 0.50% core. Hold. Next measure window creation separately from logo visibility.

- [Window timing](https://github.com/gooddog594-svg/firerust/actions/runs/50592929494) separated foreground from responsive logo. CSS containment looked promising [forward](https://github.com/gooddog594-svg/firerust/actions/runs/50593892879) and [reversed](https://github.com/gooddog594-svg/firerust/actions/runs/50594925721), but [12 pairs](https://github.com/gooddog594-svg/firerust/actions/runs/50595953614) split 6–6, median 1087.5 → 1086 ms. Reject containment. Next test profile recovery with malformed marker bytes.

- [Bounded marker reads](https://github.com/gooddog594-svg/firerust/actions/runs/50597734332) preserved prefs bytes for invalid UTF-8, NUL, empty and oversized markers at the same path. [8 MiB synthetic damage](https://github.com/gooddog594-svg/firerust/actions/runs/50598857830) median launcher peak 45.87 → 5.34 MiB (4 each). Desktop responsive paint 1072 → 1088 and 1172.5 → 1203 ms (12 each per run). Hold. Next isolate ordinary short-marker fast path.

- Reverted [stack marker trial](https://github.com/gooddog594-svg/firerust/actions/runs/50603883489) after 985 → 1046 ms paint. [Bounded reader](https://github.com/gooddog594-svg/firerust/actions/runs/50605056850) passed new size and Unicode tests. Twelve pairs 1102 → 1117 ms, damaged marker peak 45.85 → 5.34 MiB. Hold. Next isolate installed startup without portable marker I/O.

- Installed-mode launcher on identical portable runtime, isolated LOCALAPPDATA copies, 12 reused launches per build per run. [Forward](https://github.com/gooddog594-svg/firerust/actions/runs/50609502723) responsive logo 932 → 924.5 ms, [reverse](https://github.com/gooddog594-svg/firerust/actions/runs/50610712631) 1090 → 1050 ms. Portable prefs unchanged. Second run avoided redundant exe copies. No full installer claim. Next compare both modes on the same runner.

- Same-runner [mixed](https://github.com/gooddog594-svg/firerust/actions/runs/50612047114) and [alternate](https://github.com/gooddog594-svg/firerust/actions/runs/50613303589) trials, six per mode/build per run. Installed-mode median deltas −1/−34 ms, portable −6/+15.5 ms. No consistent portable win. Next check marker recovery with custom homepages.

- Fixed session snapshot rotation race. [Five damaged/missing marker cases](https://github.com/gooddog594-svg/firerust/actions/runs/50615627651) and [two physical moves](https://github.com/gooddog594-svg/firerust/actions/runs/50616893912) preserved custom prefs byte-for-byte. Latest installed-mode 936.5 → 954 ms, portable 936 → 971.5 ms. Hold. Next check read-only profile relocation retries with custom settings.

- [Blocked custom marker](https://github.com/gooddog594-svg/firerust/actions/runs/50618167934) failed cleanly and recovered without preference changes or temp leaks. Installed-mode 950.5 → 923.5 ms, portable 920 → 915.5 ms. Direction varies. Next test existing read-only prefs where no rewrite is needed.

- [Unchanged initialization](https://github.com/gooddog594-svg/firerust/actions/runs/50620575687) and [missing fields](https://github.com/gooddog594-svg/firerust/actions/runs/50621813228) passed. Baseline replaced identical prefs 8/8, candidate 0/8, read-only succeeded and three missing fields repaired once each. Combined desktop medians 1077 → 1091.5 and 1094 → 1168 ms. Hold promotion. Next isolate binary layout effects using identical compiler options on both sources.

- [Matched compiler](https://github.com/gooddog594-svg/firerust/actions/runs/50626840336) mixed results. Against verified 0.18.3, [fat LTO](https://github.com/gooddog594-svg/firerust/actions/runs/50628146317) and [size-first](https://github.com/gooddog594-svg/firerust/actions/runs/50629524404) added 19.5 and 40.5 ms portable. [Thin LTO](https://github.com/gooddog594-svg/firerust/actions/runs/50630857911) portable −32.5 ms but installed +68.5 ms, private memory flat. No compiler change promoted. Next restore standard flags and measure launcher-only I/O.

## 20 December 2026, installed x64 only

Verified v0.18.3-preview.1 setup, reused profile, 4 warmups then 12 launches per arm in balanced blocks. Median foreground logo plus responsive window, private MiB and CPU seconds over 5 s. Compare within runs only.

- [Launcher](https://github.com/gooddog594-svg/firerust/actions/runs/50633039428) 866 → 866.5 ms. No gain.
- 5 ms override did not persist, so discarded. [Zero delay](https://github.com/gooddog594-svg/firerust/actions/runs/50634391457) 852 → 866 ms, 461.91 → 462.75 MiB, 0.117 → 0.133 s. Reject.
- [Synchronous logo decode](https://github.com/gooddog594-svg/firerust/actions/runs/50635072573) 1069 → 1087 ms, 458.48 → 458.51 MiB, 0.117 → 0.125 s. Reject. Profile marker survived every measured restart. Next measure deferred background image decoding across local tabs.
- [12 image tabs](https://github.com/gooddog594-svg/firerust/actions/runs/50637945373), installed 0.18.3, isolated profile copies, headless, four balanced trials per arm after warmups. 10 → 6 s cache expiry reduced median late private memory 474.05 → 471.65 MiB and sampled CPU 4.57 → 4.33% of one core, but tab return rose 31.75 → 35.5 ms. Reject. Next try 8 s.
- [8 s expiry](https://github.com/gooddog594-svg/firerust/actions/runs/50638817642), same design. Median return 42.75 → 32 ms but early private memory 544.15 → 547.05 MiB and CPU 0.975 → 1.29% core. Late memory 475.95 → 475.05 MiB. Reject. Keep 10 s. Next isolate background timer coalescing on scripted tabs and verify foreground responsiveness.

- [Installed timer verification](https://github.com/gooddog594-svg/firerust/actions/runs/50642669160) stopped because effective background timeout was 10,000 ms, not the assumed 1,000. [5 s recovery trial](https://github.com/gooddog594-svg/firerust/actions/runs/50642848022) confirmed settings at runtime, four balanced measured runs per arm after warmups, eight scripted tabs. Median busy private memory 453.90 → 462.69 MiB; CPU 9.10 → 10.01% of one core; tab return 44.41 → 42.69 ms; idle 458.02 → 458.72 MiB and 0.55 → 0.78% core. All visible JS/CSS and foreground callbacks passed; original installed profile bytes unchanged. Reject higher resource use. Next test a byte-identical inline logo avoiding one homepage asset read.

- [Inline homepage image](https://github.com/gooddog594-svg/firerust/actions/runs/50644457664) tested the identical logo bytes under a data-only image CSP on the same installed runtime. Four warmups, 12 balanced measured launches per arm. Median responsive logo 881 → 895 ms, private 471.01 → 469.63 MiB, 5 s CPU 0.125 → 0.117 s. Reject slower startup and larger HTML (684 → 18,708 bytes). Next check a UTF-8 BOM at the first installed homepage preference.

- [Installed UTF-8 BOM profile migration](https://github.com/gooddog594-svg/firerust/actions/runs/50645308351): two balanced repetitions per build, two fixtures per repetition. Baseline created duplicate homepage preferences in 4/4 cases. Candidate preserved the custom homepage byte-for-byte and seeded the bundled logo URL exactly once in 4/4; Gecko confirmed the effective URLs and JS/CSS in all four cases. Original installed profile unchanged. Applied the tested BOM handling plus permanent unit test to the preview branch. This is an installer/initialisation reliability fix; no browser RAM/CPU gain claimed. Next run full installer validation and repeat installed startup comparison.

- [Full installer verification](https://github.com/gooddog594-svg/firerust/actions/runs/50645557658) passed the new unit test, downloaded installer SHA-256, AMD64 JS/CSS, launch and existing blank/custom profile upgrade plus uninstall preservation. Artifact SHA-256 `dbb27afe11529663452832f524a1d974c545bba5fc1181b82238c3cbaacb56e7`. This is a tested CI artifact, not a published release. Next compare the actual packaged launcher with v0.18.3 on the identical installed runtime.
- [Actual packaged launcher comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50646055764) verified both downloaded installer hashes, identical xul/firefox and retained installed prefs. Same reused profile, four warmups and 12 balanced foreground trials per build. Median responsive logo 1069 → 1084 ms, private 463.14 → 461.51 MiB and five-second CPU 0.156 → 0.109 s. The startup delta is small relative to run spread; no speed claim or release promotion. Next repeat reversed warmups/order.
- [Reversed installed comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50646748608) repeated the downloaded-artifact test and 12 balanced foreground launches per arm. Median logo 1074 → 1053 ms, private 467.70 → 470.40 MiB, five-second CPU 0.125 → 0.102 s. CPU direction repeated in both runs but memory and paint changed direction. No general resource claim; retain profile reliability candidate for final evaluation. Next isolate the desktop-only Gecko startup wait flag with identical launcher sources.

- [Desktop wait-flag isolation](https://github.com/gooddog594-svg/firerust/actions/runs/50647666110) used verified 0.18.3 setup (A), fully tested candidate (B), and same candidate source removing the wait flag only for installed launches with no arguments (C). All runtime-path processes sampled, six warmups, six balanced measured trials per arm. Medians A/B/C: runtime process count 9/9/8, private MiB 490.26/483.82/484.48, 5 s CPU 0.133/0.141/0.117 s, responsive paint 909.5/884.5/896.5 ms. All profiles retained marker, all processes exited after close, command-line screenshot JS/CSS passed. One fewer resident process is promising; repeat reversed order before promotion.
- [Reversed six-order wait-flag trial](https://github.com/gooddog594-svg/firerust/actions/runs/50648247468) replicated A/B/C medians: process count 9/9/8, private MiB 480.54/478.61/477.29, CPU seconds 0.102/0.141/0.125, responsive paint 910.5/914.5/899.5 ms. Combined isolated comparison verifies one fewer resident runtime process; memory vs release lower by 3.25–5.78 MiB, CPU and startup timing noisy. All shutdown, marker, command-line render checks passed. Applied desktop-only wait removal (leaves command-line semantics untouched). Next fully verify installer and measure actual packaged build across eight tabs.
- [Full installer with reduced resident process](https://github.com/gooddog594-svg/firerust/actions/runs/50648907541) passed unit, downloaded SHA-256, AMD64 JS/CSS, logo, upgrade preservation, launch and uninstall checks. Verified installer SHA-256 `6a97e5cf38d43ddb2408ccfea863ec57c7a323c40370c5f16a78ace84a9f5da7`. CI artifact only. Next compare downloaded candidate on same installed runtime across eight uniquely titled visible JS/CSS pages.
- [Installed eight-tab comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50649902190) replaced failed keyboard input with WebDriver attached to the desktop process. All 96 local page checks passed including warmups, with no process leaks. Four measured trials each. Median private MiB fell 432.72 → 427.48 idle and 437.58 → 434.58 with eight pages plus Home. Processes 9 → 8 and 10 → 9. Busy CPU unchanged at 1.03% core. Responsive logo 933.8 → 951.9 ms, tab return 46.8 → 46.6 ms. Repeat reversed with longer sampling to check startup and CPU.
- [Reversed longer sampling](https://github.com/gooddog594-svg/firerust/actions/runs/50666082460) passed 96 more local loads. Median runtime processes again 9 → 8 and 10 → 9. Paint 939.1 → 931.3 ms, return 51.0 → 46.7 ms. Eight-page private MiB 436.74 → 436.17, CPU 1.63 → 1.60% core. Early idle worsened 397.85 → 401.70 MiB and 1.16 → 1.55% core. Hold promotion pending settled idle at 30–55 s.
- [Settled idle](https://github.com/gooddog594-svg/firerust/actions/runs/50667586220) 367.42 → 366.50 MiB, CPU 0.403 → 0.372% core, responsive paint 942 → 908 ms. Eight-page RAM and CPU essentially flat. [0.18.4 installer](https://github.com/gooddog594-svg/firerust/actions/runs/50671730585) passed downloaded SHA-256, launch, JS/CSS, upgrades and malformed profile preservation without a blocking dialog. Next repeat settled metrics on this exact installer.
- [0.18.4 settled](https://github.com/gooddog594-svg/firerust/actions/runs/50672366340) and [40 switches per launch](https://github.com/gooddog594-svg/firerust/actions/runs/50674432292) both saved one process and roughly 2 MiB idle and loaded. Paint 792 → 776 and 712 → 699 ms. Eight-tab CPU 1.63 → 1.52 and 1.56 → 1.48% core. Return delta +7.34 then +0.60 ms. Next reverse with 80 switches per launch before deciding.
- [Short window](https://github.com/gooddog594-svg/firerust/actions/runs/50676526151) paint +64 ms and loaded CPU +0.23 percentage points, tab return −7 ms. [Matched settled confirmation](https://github.com/gooddog594-svg/firerust/actions/runs/50677549595) 80 returns per launch, paint 978 → 931 ms, return 32.70 → 32.54 ms, idle 366.31 → 366.26 MiB, loaded 426.50 → 425.95 MiB and 1.78 → 1.40% core. One fewer process consistently, no repeatable settled regression. Select verified installer for process and profile fixes. Next verify staged and public downloads.

## 21 December 2026 · installed profile

- [Windows, installed 0.18.4](https://github.com/gooddog594-svg/firerust/actions/runs/50700938934) compared the file homepage with the existing script-free new tab. Four warmups, four measured launches per arm on one reused profile. Median responsive logo 929 → 850 ms, private memory 433.65 → 408.91 MiB idle and 448.19 → 427.74 MiB with eight extra pages. One fewer process throughout. Early CPU rose 1.66 → 2.33% of one core. All 96 page checks passed.
- [Logo test](https://github.com/gooddog594-svg/firerust/actions/runs/50701808622) matched six screenshots exactly with shorter gradients (31,248 → 27,380 bytes excluding trailing whitespace). Gecko's bundled icon also rendered at all three widths in the light theme using only 843 bytes. Chose the original PNG over the gradient approximation. Next reverse the homepage trial, separate settled CPU and check dark mode, upgrades and real desktop launches on the packaged build.
- [Reversed order](https://github.com/gooddog594-svg/firerust/actions/runs/50701995905) gave 994 → 924 ms and saved one process again. Private memory at 20–32 s fell 370.34 → 353.25 MiB and with eight extra pages 428.11 → 413.43 MiB. Tab return 46.58 → 46.38 ms. Early CPU 2.33 → 2.22%, settled 0.84 → 1.10%, loaded 0.87 → 0.78% of one core. No consistent CPU gain. Both runs used the old artwork and passed 176 local page loads combined.
- [Desktop diagnosis](https://github.com/gooddog594-svg/firerust/actions/runs/50904251515) showed the first-run privacy dialog covering the logo on launch three. Keep the normal first launch and use Mozilla's test profile setting only for repeat CI measurements. No product consent setting changed. Next verify setup and measure the final artwork against installed 0.18.4.
- [Installer checks](https://github.com/gooddog594-svg/firerust/actions/runs/50905683140) passed. Check the full painted rectangle and the wordmark separately from the icon. Light and dark art measured 222 × 74 px. Setup cut the generated tab rule from 31,251 to 846 bytes and preserved edited styles, blank and custom homepages on upgrade.
- [Eight-page Windows trial](https://github.com/gooddog594-svg/firerust/actions/runs/50906571354) on identical Gecko, three measured launches per arm after warmups, one reused profile. Installed 0.18.4 → new defaults, median responsive logo 643 → 579 ms, private MiB 439.37 → 421.18 early and 476.99 → 456.27 with eight extra pages, one fewer process in both. Early CPU rose 1.56 → 2.08% of a core while loaded CPU fell 1.21 → 0.86%. Return 39.60 → 34.04 ms was variable. All 96 page loads passed. Rejected 3 s timer throttling because deferred work took 2,624 vs 1,000 ms. Kept 5 s.
- The same run reproduced two preference rewrites during explicit profile initialisation. The guarded launcher left both UTF-16 without a BOM and embedded NUL files intact and matched valid output exactly. Next verify the guard inside the normally compressed installer and reverse the warm startup order.
- [Final x64 installer](https://github.com/gooddog594-svg/firerust/actions/runs/50907981500) passed downloaded SHA-256, desktop launch, JS/CSS, both logo themes, three malformed profile cases, upgrades and uninstall. Reversed order with full warmups, four trials each. Old vs new defaults on this build gave 756 → 722 ms, 449.53 → 430.94 MiB private and 8 → 7 processes. Early CPU (3–10 s) rose 1.67 → 2.00% of one core despite live CPU time of 2.53 → 2.50 s. Across both desktop runs all eight matched pairs showed earlier logo paint, lower private memory and one fewer process. Early idle used about 23–39 ms extra CPU time over seven seconds. Existing homepages stay unchanged on upgrade. Hold release. Next isolate 30–90 s idle CPU with separate reused profiles and trace the work after paint. Installer SHA-256 `8e0de0506a765a00aa69d4ec548229046b80829978fcebf1c784c975fb9d1d0d`.

## 21 December 2026 · Windows launcher and early CPU

- [Installer check](https://github.com/gooddog594-svg/firerust/actions/runs/50919118237) passed downloaded SHA-256, JS/CSS through both launcher names, both logo themes, extensions UI, Google, profile upgrades and uninstall. The same-source control was 286,208 bytes, installed-only 265,728 and with link-time optimisation 244,736 (14.5% smaller than control). Independent downloads confirmed both installer hashes. Setup itself shrank only 6,872 bytes from [the prior CI build](https://github.com/gooddog594-svg/firerust/actions/runs/50907981500), from 100,873,597 to 100,866,725 bytes. Fresh setup installs identical preference bytes without starting another process. Existing profiles keep their settings.
- Installed v0.18.3-preview.1 vs this candidate on matched Gecko, one reused profile, four warmups then ABBA BAAB. Median responsive logo 649 → 609 ms, early private memory 454.91 → 432.43 MiB, 9 → 7 processes. All four pairs improved on these three measures. This compares the launcher, Home and artwork together. CPU from 3–10 s rose 1.56 → 1.79% of a core whether timed from launch or logo. Three pairs used more CPU. Hold release.
- Discarded the [90-second run](https://github.com/gooddog594-svg/firerust/actions/runs/50916547186). The four hashes matched at install, then the final check failed after eight trials. It did not identify the changed file. The revised test pins updates on the disposable runner, identifies drift after each launch and restores the original policy. It passed injected file-change and interruption tests plus 24 synthetic CPU cases. A Windows rerun is still needed.
- Next run the [corrected idle trial](https://github.com/gooddog594-svg/firerust/commit/4a46b8cde2197a9cb86d6f1efc50f351a1f3136b) against installed 0.18.3, then isolate Home with the launcher held fixed. Installer SHA-256 `49c78e449f0a53bccb45b3f3f8a3993c2a383f70a509cd1e3a0a8aaa7262f19f`.

## 21 December 2026 · settled CPU and profile reuse

- [Pinned Windows comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50922599904) passed all eight 90 s runs. Installed 0.18.3 → 0.18.5, median private memory at 30–90 s 393.91 → 374.63 MiB, processes 9 → 7, responsive logo 790 → 800 ms. CPU at 3–10 s rose 1.45 → 2.46% of one core in four of four pairs. Settled CPU 0.47 → 0.61%, mixed pairs and substantial first-run noise.
- [18 launches on 0.18.5](https://github.com/gooddog594-svg/firerust/actions/runs/50925034285) with all six launch orders. Keep native Home (820 vs 926 ms for file Home, 358 vs 381 MiB). Reject three caret blinks. Early CPU fell from 1.90 to 1.67%, but 10–18 s CPU rose from 1.27 to 1.56%, RAM rose in all six blocks and paint took 852 ms.
- [Launcher](https://github.com/gooddog594-svg/firerust/commit/cb65176f3a5c2f6bd756206bf13eadef1043814b) checks for an existing profile before requesting recursive creation. [Windows verification](https://github.com/gooddog594-svg/firerust/actions/runs/50926722923) measured this operation alone at 32.17 → 9.41 µs (eight batches of 2,000 per variant). Four tests and both executable names passed JS/CSS and profile checks using installed 0.18.5 with the new launcher. No overall startup claim or new installer. Next isolate parent CPU after fully warming each profile for 90 s.

## 22 December 2026 · parent CPU harness

- Added a `parent` trial to the installed idle harness: each reused 0.18.3/0.18.5 profile is warmed for 90 s before the same eight balanced 90 s measured launches, and parent-role CPU is now reported for startup, early (3–10 s), middle (10–30 s) and settled (30–90 s) phases in the medians. Synthetic sampling checks pass locally. The matching workflow change (25-minute timeout, `parent` trial, new benchmark window) could not be pushed from this session: GitHub returned 403 for workflow files, so the Windows run is still outstanding and no parent-CPU result is claimed. Next push that workflow change with workflow permission and run it before deciding on 0.18.6.
- Installer audit found no issue invalidating the verified 0.18.6 fresh install or 0.18.5 upgrade. Untested conditions to cover before a later release: upgrade while the browser is running (Inno close/restart behaviour is currently implicit), stale runtime files after a future Gecko bump (only the ML DLLs are pruned), and an existing but empty/damaged `prefs.js` (never repaired). Fixed one test-harness leak: a failed launch/close in the installed desktop test now kills leaked Gecko processes instead of contaminating later checks.

## 26 December 2026 · memory with several sites open

- [Eight sites](https://github.com/gooddog594-svg/firerust/actions/runs/51981458695) on installed 0.18.6. Releasing dirty pages on backgrounding left late private memory flat at 612 MiB. Immediate heap minimisation reached 566 MiB but raised median tab return from 33.6 to 39.5 ms. Rejected both.
- [Six local photo feeds](https://github.com/gooddog594-svg/firerust/actions/runs/51983338406) on the same installed release, three warmed profiles, all six launch orders. Each site recycled four image elements through 20 JPEGs. Delaying heap minimisation by 1.5 s cut late private memory to 526 MiB but raised tab return from 47.5 to 61.0 ms. Rejected.
- Reducing the unused compressed image cache from 20 to 5 MiB reduced private memory in every block. Medians across launches were 730 → 691 MiB just after loading and 633 → 600 MiB during seconds 9–17. Unique resident memory at 17 s was 654 → 483 MiB, a separate measure that includes resident file-backed pages. Two rounds of tab returns took 47.5 → 47.2 ms per switch but used 0.35 → 0.63 CPU seconds per 12 switches. Home alone showed no saving (443 → 448 MiB). No repeat downloads on the warmed fixture. All 6 sites per trial retained form state, DOM tokens, decoded images and CSS. These are workload-specific results, not a general reduction in idle memory.
- [0.18.7 installer](https://github.com/gooddog594-svg/firerust/actions/runs/51984998171) offers the 5 MiB cache as an unchecked task. The runtime reported 5,242,880 bytes and no user override. Verified normal and renamed launches, JS/CSS, Google, extension controls, light/dark logo, upgrades through 0.18.6, opt-out, re-enabling and uninstall. SHA-256 `6e02e7b7ef9ebc8af257d9fc96f180d36a3e6e89ae412686237048895258cc91`.
- [Paired 0.18.7 check](https://github.com/gooddog594-svg/firerust/actions/runs/51985870693), normal vs memory-saving setup on the same Gecko build, no injected cache preference. Four photo feeds, one warmup per option and two measured launches each in BAAB order. Median private memory at 9–10 s fell 532.3 → 507.7 MiB. Unique resident memory at 10 s fell 513.3 → 392.4 MiB. First-pass tab return rose 47.8 → 55.3 ms and the combined median stayed near 47 ms. CPU over eight switches rose 0.34 → 0.39 s. No extra requests on the explicit image revisit. Keep this optional. Next test an intermediate 8 MiB cache with more repeated trials and longer idle windows.
- [Installed 0.18.7 cache comparison](https://github.com/gooddog594-svg/firerust/actions/runs/51996043555) across all six launch orders with four photo feeds. Standard / 5 / 8 MiB medians were 550 / 498 / 511 MiB private commit at 9–14 s and 499 / 406 / 460 MiB unique resident at 14 s. Eight switches used 0.211 / 0.172 / 0.203 CPU seconds. Home already differed by up to 30 MiB across warmed profiles. Keep 5 MiB optional and reject 8 MiB. [Next trials](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046) compare 2 and 3 MiB with the same installed 5 MiB option and standard setup.


## 27 December 2026 — smaller image caches

All four [gallery jobs](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046) passed. Keep standard as default and 5 MiB optional. Reject 2 MiB for general use and hold 3 MiB for replication.

Memory medians show A standard / B installed 5 MiB / C candidate. Deltas are medians of six paired C − B differences, independent of the displayed rounding. Counts show pairs with lower memory. Repeat download deltas were zero in every job.

| Job | C MiB | Late commit MiB A/B/C | Private resident MiB A/B/C | Δ commit MiB | Δ resident MiB | Δ tab return ms | Δ switch CPU s |
|---|---:|---|---|---:|---:|---:|---:|
| [4 tabs, 35 s](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046/job/160850679504) | 3 | 533.72 / 511.80 / 499.61 | 383.78 / 356.55 / 336.31 | -11.9785 (6/6) | -19.0665 (6/6) | -0.3 | -0.086 |
| [6 tabs, 49 s](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046/job/160850679833) | 2 | 566.95 / 548.79 / 538.44 | 449.55 / 410.87 / 376.88 | -10.5274 (5/6) | -34.6152 (6/6) | -6.9195 | -0.125 |
| [8 tabs, 24 s](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046/job/160850679868) | 2 | 722.37 / 676.06 / 650.55 | 620.74 / 521.55 / 455.46 | -25.462 (6/6) | -65.8926 (6/6) | +0.1591 | +0.0781 |
| [4 tabs, 16 s](https://github.com/gooddog594-svg/firerust/actions/runs/52022755046/job/160850679883) | 2 | 517.60 / 495.87 / 510.55 | 435.87 / 380.98 / 375.26 | +15.1758 (0/6) | -7.1406 (4/6) | -0.1601 | +0.0157 |

- At 2 MiB, four tabs used more late commit in all six pairs. Home already differed by 30.2 MiB between C and B. Eight tabs saved the most memory but cost switch CPU and slightly increased paired return time. Median first pass rose 55.4 → 57.7 ms and slowest switch rose 69.3 → 78.8 ms. Six tabs improved against B but switch CPU still exceeded standard (1.047 vs 0.898 s).
- At 3 MiB, both memory measures improved in every pair. Paired switching improved against B, but median switch CPU exceeded standard (0.859 vs 0.836 s). Median load CPU rose 4.484 → 4.570 s and revisit time rose 28.8 → 32.3 ms against B.
- Synthetic galleries, different observation windows and profile offsets limit comparisons. Small timing differences may reflect noise. Next compare standard, 5 and 3 MiB at 4, 6 and 8 tabs with identical cloned profiles, fixed 35 s windows and repeated balanced orders. Report home-adjusted commit alongside absolute memory, load and switch CPU, revisit and tail latency. Reject repeatable regressions.

### 27 Dec 2026 — shared profile cache tests

Installed 0.18.7 on Windows x64, standard / optional 5 MiB / candidate. Each measured launch restored the same warmed standard profile within its job. All five jobs passed (81 measured launches plus 15 warmups). No repeat image downloads during the gallery revisit checks. Each delta below is the median of within-block differences against 5 MiB, not a difference of independent medians.

| [3 MiB gallery run](https://github.com/gooddog594-svg/firerust/actions/runs/52113479416), 35 s | Private commit MiB | Growth from home MiB | Unique resident MiB | Load CPU s | Switch CPU s | Return ms | Slowest ms | Revisit ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 feeds | -9.49 | -10.73 | -16.24 | +0.109 | 0.000 | +1.12 | +0.13 | -2.26 |
| 6 feeds | -15.93 | -15.97 | -25.28 | -0.016 | +0.063 | +2.24 | +1.44 | +1.93 |
| 8 feeds | -20.02 | -20.08 | -40.76 | +0.250 | +0.164 | -0.30 | +0.06 | +6.22 |

- Both memory measures fell in all 18 pairs. Switch CPU rose in 5/6 pairs at both six and eight feeds. The eight-feed median resident totals were 519 / 456 / 416 MiB. These synthetic results do not establish a home idle gain.
- [4 MiB, six feeds](https://github.com/gooddog594-svg/firerust/actions/runs/52120526630) saved 8.34 MiB commit but only 3.25 MiB resident (4/6). Slowest switch increased in every pair, median +1.33 ms.
- [3 MiB, four lighter pages](https://github.com/gooddog594-svg/firerust/actions/runs/52123053646) used a shorter 12 s window and three position-balanced orders. Resident delta -4.09 MiB (2/3), commit +2.04 MiB, load CPU +0.141 s (higher 3/3). Treat as exploratory.
- Immediately after two rounds of switching, private commit differences shrank to -0.73 / -1.15 / -0.30 MiB at 3 MiB. Unique resident memory was measured before switching only. Home commit differences were +1.83 / +0.22 / -0.55 MiB. No consistent startup or idle CPU gain.
- After closing the feeds, the three-second paired private commit deltas were +0.19 / -0.44 / -0.37 MiB for 3 MiB at 4 / 6 / 8 feeds and -0.19 MiB for 4 MiB at six feeds. This measures private commit only. Replaying the logs confirmed the launch orders, paired deltas and home adjustments.
- Keep 5 MiB optional. Neither smaller limit passed the regression checks. Next measure unique resident memory after switching and after a second idle interval, alongside redraw CPU and back-navigation latency.

### 27 Dec 2026 — memory after switching and Back

Installed 0.18.7, same warmed seed per job, six balanced blocks. Median paired changes in unique resident MiB vs the optional 5 MiB setting. One feed remained visible during the second idle period.

| Trial | Before switching | After two rounds | After idle | After Back |
|---|---:|---:|---:|---:|
| [4 feeds, 3 MiB, 18 s idle](https://github.com/gooddog594-svg/firerust/actions/runs/52133676379/job/161206182726) | -29.2 | -10.7 | +0.03 | unavailable |
| [8 feeds, 3 MiB, 18 s idle](https://github.com/gooddog594-svg/firerust/actions/runs/52133676379/job/161206183203) | -72.4 | -21.4 | -1.7 | unavailable |
| [6 feeds, 2 MiB, 12 s idle](https://github.com/gooddog594-svg/firerust/actions/runs/52139486739/job/161224823525) | -37.5 | -37.9 | -52.0 | -15.5 |
| [6 feeds, 2 MiB, cacheable HTML](https://github.com/gooddog594-svg/firerust/actions/runs/52139486739/job/161224823792) | -55.8 | -57.1 | -39.6 | -13.6 |

- The initial six-feed warmup failed image readiness after Back. Replaced title-only waiting with explicit page readiness and decoded image checks. Both six-feed repeats passed. Back followed the image revisit step and reloaded the page in all measured launches, including the [four-launch same-site control](https://github.com/gooddog594-svg/firerust/actions/runs/52143921244). No page restoration speed claim.
- Keep 5 MiB optional. At 2 MiB cacheable idle CPU rose by 0.13 percentage points in paired medians and load CPU rose 0.25 s. At 3 MiB little remained after 18 s. The idle windows differ. Next compare 2 and 3 MiB at six feeds with identical 30 s idle and multiple resident samples.

### 27–28 Dec 2026 — equal idle intervals on installed 0.18.7

[Windows gallery trials](https://github.com/gooddog594-svg/firerust/actions/runs/52182436717) used cloned warmed 5 MiB profiles and six launch orders per job. Same installed runtime, 16 s before switching, then 30 s with one feed visible. Sampled unique resident memory every 6 s. Paired median changes vs 5 MiB below. Negative values mean less memory or CPU.

| Feeds | Cache MiB | Resident MiB after switches | At 12 s | At 30 s | Load CPU s | Switch CPU s |
|---|---:|---:|---:|---:|---:|---:|
| 6 | 3 | -49.1 | -45.9 | -30.3 | +0.273 | +0.016 |
| 6 reversed | 3 | -27.0 | -40.1 | -29.0 | +0.141 | -0.227 |
| 8 | 3 | -68.0 | -38.2 | -28.3 | +0.234 | -0.203 |
| 6 | 2 | -71.9 | -52.2 | -34.4 | +0.016 | -0.039 |
| 6 reversed | 2 | -47.9 | -48.3 | -32.0 | +0.523 | +0.070 |
| 8 | 2 | -80.8 | -40.9 | -33.6 | +0.453 | -0.039 |

- Both candidates lowered resident memory at 30 s in 18/18 blocks. Pooled median reductions were 29.2 and 33.2 MiB respectively. Private commit during the idle interval differed by less than 1 MiB in pooled medians. Loading cost an extra 0.211 and 0.391 CPU seconds. Keep 5 MiB optional. No default change.
- [Initial same-site warmup](https://github.com/gooddog594-svg/firerust/actions/runs/52182023072) timed out after Back. The main comparison used about:blank. A [separate same-site link test](https://github.com/gooddog594-svg/firerust/actions/runs/52190709822) passed nine measured launches with 16 s rest, but both candidates were slower to switch in all three blocks. Back reloaded on all 63 measured launches. The original timeout cause remains unconfirmed.
- Replayed all four successful jobs to verify balanced positions and paired reporting. All 54 main trials returned every scheduled idle sample. One later 2 MiB reading after Back was missing in the first six-feed job. The reporter now flags incomplete comparisons and omits their deltas. Next test the 3 MiB candidate with mixed text and image sites and measure CPU across repeated scrolling and redraws.

### 28 Dec 2026 — mixed text and image tabs with scrolling

Installed 0.18.7 on the identical Windows x64 runtime. Half the pages have no images; half recycle 20 photos. Each launch scrolls every tab through five positions, returns to the top, checks page token, input state, images and CSS, then waits 22 seconds with one feed visible. Six balanced launch blocks per job with a shared warmed standard profile. All 72 measured launches and 12 warmups passed. No repeat slide downloads during explicit revisits.

| Candidate and workload | Private commit after loading (MiB) | Private resident after idle (MiB) | Active CPU (s) | Back reload (ms) |
|---|---:|---:|---:|---:|
| [3 MiB, 6 tabs](https://github.com/gooddog594-svg/firerust/actions/runs/52199996690/job/161419357409) | -8.58 | -10.48 | +0.070 | +12.34 |
| [3 MiB, 6 tabs reversed](https://github.com/gooddog594-svg/firerust/actions/runs/52199996690/job/161419357088) | -9.32 | -13.02 | -0.055 | +29.17 |
| [3 MiB, 8 tabs](https://github.com/gooddog594-svg/firerust/actions/runs/52199996690/job/161419357373) | -10.22 | -16.95 | +0.383 | +7.43 |
| [4 MiB, 6 tabs](https://github.com/gooddog594-svg/firerust/actions/runs/52207759653) | -0.49 | -9.03 | -0.180 | -18.74 |

Paired medians against the existing optional 5 MiB cache; active CPU sums load, switch and scroll phases, excludes intentional idle, and may miss exited process CPU. After 22 s, 3 MiB saved a pooled median 13.41 MiB resident in 17/18 comparisons. Back reload latency rose in 15/18. Loading CPU rose by 0.227 s pooled. Keep 5 MiB optional rather than adopt 3 MiB. The existing optional 5 MiB cache saved a pooled 21.14 MiB resident vs standard after idle in the three 3 MiB jobs. The 4 MiB candidate reduced active CPU in 4/6 blocks and first-pass return time in 6/6, but idle resident memory in only 4/6, and scrolling CPU rose in 5/6. No candidate promoted. Back was a reload in all measured runs.

The benchmark now reports both standard and candidate paired differences against 5 MiB and sums active CPU for scrolling trials. Replayed all four jobs locally to verify pairing and calculations, and tested mixed-page routing and headers. Added a guard against profile preferences shadowing the cache default and verified the guard with synthetic files, including injected shadow preferences at warmup and at the first and last measured launches. The original profile and installed cache were restored in every mocked fault case. The new reporting and guard were tested locally after the Windows runs; their first Windows execution is pending. Next repeat 4 MiB in reverse order with the mixed workload, use longer repeated scrolling and include a text-only control. No installer or browser configuration change.

### 28 Dec 2026 — 2.5 MiB cache and installer integration

[2.5 MiB experimental runs](https://github.com/gooddog594-svg/firerust/actions/runs/52212290211), 54 measured desktop launches with the verified 0.18.7 runtime, repeated scrolling and 22 s idle. All 18 paired comparisons reduced private commit after loading and resident RAM after idle vs 5 MiB, with no additional slide requests in explicit revisits.

| Workload | Private commit (MiB) | Resident RAM after idle (MiB) | Active CPU (s) | Back reload (ms) |
|---|---:|---:|---:|---:|
| 6 mixed | -6.87 | -15.98 | +0.109 | +7.87 |
| 6 mixed reversed | -7.68 | -10.92 | +0.250 | -17.06 |
| 8 gallery reversed | -20.28 | -20.98 | +0.086 | +27.57 |

The smaller cache was explicitly requested. Keep standard and optional 5 MiB modes unchanged, and offer 2.5 MiB as an unchecked subtask of the memory saver, with a CPU/reload trade-off label. [Windows installer 0.18.8 verification](https://github.com/gooddog594-svg/firerust/actions/runs/52335784007) passed runtime preference 2,621,440 bytes without a profile override, JS/CSS, both installed launcher names, logo, extension and Google controls, all 14 profile-preserving upgrade cases, 0.18.7 saver selection inheritance, extra mode inheritance, opt-out, switching modes and downloaded installer SHA-256 `90a52fbef2f8f1e822a01eb07c7d42defecd65bd870d5b8f7f707c873662ee69`. CI artifact only. The canonical build generates the aggressive config from the existing 5 MiB file and enables it using the ExtraCacheDefaults build define; legacy builds without the define still compile with the original options. Next compare the three actual installer-generated files on mixed, gallery and text-only tabs.

### 28 Dec 2026 — Installed 0.18.8 cache modes and surface expiry

[Mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52337669091/job/161872576850) and [gallery and text](https://github.com/gooddog594-svg/firerust/actions/runs/52342020047) used the same [published installer](https://github.com/gooddog594-svg/firerust/releases/tag/v0.18.8-preview.1) bytes. Six balanced blocks per workload, 54 measured launches across standard, 5 and 2.5 MiB. Paired median differences below compare 2.5 minus 5 MiB. Mean USS estimates private resident RAM over 22 seconds from the post-scroll sample, 6, 12, 18 seconds and the endpoint, using trapezoidal integration.

| Tabs | Mean USS (MiB) | End USS (MiB) | Idle CPU (pp of one core) | Back (ms) |
|---|---:|---:|---:|---:|
| 6 mixed | -14.70 | -11.18 | +0.071 | +15.02 |
| 8 gallery | -30.31 | -17.09 | +0.675 | +28.59 |
| 6 text | -1.18 | -0.54 | +0.355 | +5.18 |

Keep 2.5 MiB optional. Mean USS fell in all six gallery pairs but Back was slower on median and text gains were small.

[Expiry trial](https://github.com/gooddog594-svg/firerust/actions/runs/52349728637), 36 measured launches with 2.5 MiB fixed. Reject 15/20 s versus 10 s. Despite lower final USS, mean USS over 18 s rose by 16.95/13.51 MiB on six gallery tabs and 4.39/7.59 MiB on six mixed tabs. Mixed load, switch and scroll CPU rose by 0.234/0.477 s. No extra slide requests on revisit. No browser defaults changed.

Mean USS was calculated offline on all 90 records. Missing-sample handling and new revisit timings were tested locally. Next run the mixed workload on Windows with separate tab switch, decode-ready and double-frame timings plus revisit CPU. Frame callbacks approximate rendering opportunity, not screen presentation.

[Offline replay](tools/replay-installed-ram.py) reproduced all five jobs locally from their measured rows. Use one job log per invocation with `--rest 22` for cache modes or `--rest 18` for expiry. Removing one block at a time left gallery savings at 25.53–35.08 MiB and mixed savings at 12.01–17.38 MiB for 2.5 versus 5 MiB. These ranges describe sensitivity within the sample. Older logs need the correct duration supplied manually.

### 29 Dec 2026 — Shorter decoded image lifetime

[Windows trial](https://github.com/gooddog594-svg/firerust/actions/runs/52430285378) on installed 0.18.8 with 2.5 MiB selected. Six sites, six balanced three-way blocks per job, 36 measured launches, identical warmed profile seed per job. All samples complete, JS/CSS and retained state passed, no repeat image requests. Paired medians versus the released 10 s minimum.

| Workload | Minimum | Mean USS over 18 s (MiB) | Active CPU (s) | Tab switch CPU (s, part of active) |
|---|---:|---:|---:|---:|
| Gallery | 5 s | -16.57 | +0.469 | +0.594 |
| Gallery | 7.5 s | -18.51 | +0.648 | +0.695 |
| Mixed | 5 s | -9.39 | +0.328 | +0.203 |
| Mixed | 7.5 s | -10.78 | +0.336 | +0.242 |

Reject both. All 24 paired idle RAM differences favoured earlier expiry, but tab switch CPU rose in 22 of 24 comparisons. Leaving any one block out kept median active CPU higher. Next isolate JPEG downscaling at 10 s on the same installed cache mode.

### 29 Dec 2026 — JPEG scaling, CPU and rendered output

[First screen](https://github.com/gooddog594-svg/firerust/actions/runs/52436079223) on installed 0.18.8, six balanced blocks each of six gallery and six mixed tabs, 2.5 MiB cache. JPEG minimum factor 1.25 reduced active CPU by 13.7% and 5.4% respectively, but gallery post-scroll idle CPU increased by 0.217 percentage points of one core. Factor 1.75 raised mixed mean USS by 1.84 MiB. [Replay inputs](benchmarks/2026-12-29) use `--rest 18`.

[Longer paired repeat](https://github.com/gooddog594-svg/firerust/actions/runs/52569347479), 24 measured launches. Against unchanged scaling, 1.25 reduced load, switch and scroll CPU combined with 48 seconds of post-scroll idle by 1.258 s (17.3%) on galleries and 0.531 s (8.9%) on mixed tabs. Paired average private resident memory fell 0.59 and 1.95 MiB. Gallery RAM changed sign when omitting one pair. All 24 had complete samples and zero repeat slide requests on explicit revisit.

Do not adopt. The 320 and 480 px chart captures after timing differed more from a full JPEG decode with Lanczos resizing in every pair. Mean absolute RGB error rose by 1.79 and 2.94 levels out of 255. This synthetic comparison measures pixel differences, not perceived quality on real photos. Next compare nearby compressed cache sizes with normal scaling.

### 29 Dec 2026 — Compressed image cache at standard JPEG quality

[Windows cache trial](https://github.com/gooddog594-svg/firerust/actions/runs/52577052526) used the same installed 0.18.8 cache option, 36 measured launches across six balanced blocks per workload. The B arm uses the exact 2.5 MiB installer configuration. A and C vary only the compressed image limit. Paired median differences from B follow.

| Six tabs | Cache | Mean private RAM over 18 s (MiB) | Active + 18 s idle CPU (s) | Back (ms) |
|---|---:|---:|---:|---:|
| Gallery | 1.75 MiB | -12.93 | -0.055 | -6.0 |
| Mixed | 1.75 MiB | -6.30 | +0.125 | +36.7 |
| Gallery | 2.75 MiB | +1.39 | -0.383 | -4.5 |
| Mixed | 2.75 MiB | +1.15 | -0.070 | +37.1 |

The smaller cache reduced mean private RAM in all 12 pairs but did not reliably lower CPU. The larger cache raised median RAM in both workloads. Thumbnail error scores were unchanged and all explicit revisits used zero repeat slide downloads. CPU totals include load, switch, scroll and measured post-scroll idle, excluding startup, revisits and Back. Replay the [archived measurements](benchmarks/2026-12-29) with `tools/replay-installed-ram.py` using `--rest 18` for cache jobs and `--rest 48` for the JPEG repeat.

[Short ABBA repeat](https://github.com/gooddog594-svg/firerust/actions/runs/52584264318) on mixed tabs, two additional pairs, excluded from the table. At 1.75 MiB mean private RAM fell 8.05 MiB while active plus idle CPU increased 0.148 s. Both pairs showed this trade-off. Keep 2.5 MiB optional and standard scaling. Next isolate image eviction order under the existing limit with a mix of frequently revisited and one-off images, keeping image fidelity checks.


### 30 Dec 2026 — CPU and RAM experiments (in progress)

The new 90-minute session runs from 22:47 London through 00:17 on 31 Dec. The [CPU comparison](https://github.com/gooddog594-svg/firerust/actions/runs/52856289046) isolates `image.cache.timeweight` (1000 vs unchanged 500) with the installed 2.5 MiB option, standard JPEG scaling and six balanced A/B blocks each on mixed and gallery tabs. The gallery now mixes JPEG sizes and revisits two large images during the initial feed, so eviction priority is exercised. The benchmark reports download counts, decode readiness, frame wait, CPU and thumbnail fidelity along with USS. No performance result yet.

The [RAM benchmark preparation](https://github.com/gooddog594-svg/firerust/commit/e59d295d8d6ec0caa406bb8297f60dcce7ded474) isolates a 32 MiB decoded surface budget versus the installed original cap, with the compressed cache unchanged. Planned second half, 23:32–00:17, using six mixed and eight gallery tabs with 30 s idle after scrolling. Both new modes passed local Python syntax, fixture sequence and mocked warmed-profile/config restoration checks including injected shadow preferences during warmup, first and final measured launches. Windows results pending. No installer or product default changes. Do not adopt a candidate if CPU, latency, fidelity or RAM regresses.

### CPU phase completed — 30 Dec
Both jobs passed. Reject weight 1000: paired active+rest CPU increased 0.0078 s mixed and 0.2188 s gallery; mean idle USS increased 3.0905 and 1.6556 MiB. Revisit CPU fell but does not establish overall savings. Quality unchanged, no repeat downloads; warmed fixture limits network generalisation. USS is private resident memory, not private commit.

Mixed (six pairs):
```text
Idle USS coverage A 6 of 6
MEDIAN A {"activePlusRestSecCPU": 5.5156, "activeSecCPU": 5.4531, "addedMiB": 126.8106, "afterScrollMiB": 584.332, "backMs": 577.4128, "backRetained": 0.0, "backUSS": 394.6719, "closedMiB": 371.752, "decodeReadyMs": 0.0, "downloads": 0.0, "earlyCpu": 2.1465, "earlyMiB": 595.6368, "firstPassMs": 47.6981, "frameWaitMs": 27.0, "idleCpu": 2.3404, "idleMiB": 444.6875, "lateCpu": 0.5202, "lateMiB": 571.502, "loadMs": 2838.78, "loadSecCPU": 4.289, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 61.9677, "meanRestUSS": 399.3636, "openMiB": 649.1074, "paintMs": 848.475, "privateResidentMiB": 408.8574, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 0.564, "restMiB": 577.3701, "restSecCPU": 0.1016, "restSeconds": 18.0, "restUSS": 391.3984, "returnMs": 47.396, "revisitMs": 36.781, "revisitSecCPU": 0.3204, "revisitSwitchMs": 25.029, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 31.9408, "scrollSecCPU": 0.6016, "secondPassMs": 43.1479, "slowestMs": 63.1076, "switchSecCPU": 0.4688, "switchUSS": 422.0352, "switchedMiB": 571.041, "uss12": 397.5996, "uss6": 399.3418}
Idle USS coverage B 6 of 6
MEDIAN B {"activePlusRestSecCPU": 5.4531, "activeSecCPU": 5.3047, "addedMiB": 123.1758, "afterScrollMiB": 583.2149, "backMs": 580.4486, "backRetained": 0.0, "backUSS": 404.8066, "closedMiB": 370.1328, "decodeReadyMs": 0.0, "downloads": 0.0, "earlyCpu": 1.9512, "earlyMiB": 597.0625, "firstPassMs": 48.2691, "frameWaitMs": 23.0, "idleCpu": 3.1205, "idleMiB": 447.0664, "lateCpu": 0.9103, "lateMiB": 569.9659, "loadMs": 2868.9879, "loadSecCPU": 4.2188, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 61.352, "meanRestUSS": 399.6739, "openMiB": 652.0351, "paintMs": 833.49, "privateResidentMiB": 407.4199, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 0.6508, "restMiB": 576.498, "restSecCPU": 0.1172, "restSeconds": 18.0, "restUSS": 389.9512, "returnMs": 47.1707, "revisitMs": 36.404, "revisitSecCPU": 0.3594, "revisitSwitchMs": 24.8955, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 32.0887, "scrollSecCPU": 0.6875, "secondPassMs": 39.3321, "slowestMs": 70.7305, "switchSecCPU": 0.375, "switchUSS": 418.6406, "switchedMiB": 570.8926, "uss12": 396.4492, "uss6": 397.9824}
A minus B idleMiB -2.7344 lower in 5 of 6
A minus B paintMs 27.11 lower in 1 of 6
A minus B lateMiB 0.9951 lower in 1 of 6
A minus B closedMiB 2.2988 lower in 2 of 6
A minus B switchUSS 2.4394 lower in 3 of 6
A minus B uss6 2.4766 lower in 1 of 6
A minus B uss12 2.0019 lower in 2 of 6
A minus B restMiB 0.7871 lower in 3 of 6
A minus B restUSS 1.996 lower in 1 of 6
A minus B meanRestUSS 3.0905 lower in 2 of 6
A minus B restCPU -0.0868 lower in 3 of 6
A minus B backMs -6.506 lower in 3 of 6
A minus B backUSS -8.6934 lower in 5 of 6
A minus B backRetained 0.0 lower in 0 of 6
A minus B addedMiB 3.8613 lower in 1 of 6
A minus B privateResidentMiB 0.5293 lower in 3 of 6
A minus B returnMs 0.159 lower in 3 of 6
A minus B firstPassMs -0.9193 lower in 4 of 6
A minus B slowestMs -7.032 lower in 5 of 6
A minus B loadSecCPU 0.0859 lower in 2 of 6
A minus B switchSecCPU 0.0312 lower in 2 of 6
A minus B activeSecCPU 0.1797 lower in 2 of 6
A minus B activePlusRestSecCPU 0.0078 lower in 3 of 6
A minus B restSecCPU -0.0156 lower in 3 of 6
A minus B mae320 0.0 lower in 0 of 6
A minus B mae480 0.0 lower in 0 of 6
A minus B rms320 0.0 lower in 0 of 6
A minus B rms480 0.0 lower in 0 of 6
A minus B revisitMs 6.1612 lower in 2 of 6
A minus B revisitSwitchMs 0.1736 lower in 3 of 6
A minus B decodeReadyMs 0.0 lower in 0 of 6
A minus B frameWaitMs 7.0 lower in 2 of 6
A minus B revisitSecCPU -0.039 lower in 3 of 6
A minus B scrollMs -0.1201 lower in 3 of 6
A minus B maxScrollMs 0.0972 lower in 3 of 6
A minus B scrollSecCPU -0.1328 lower in 4 of 6
A minus B afterScrollMiB 1.0176 lower in 2 of 6
A minus B downloads 0.0 lower in 0 of 6
A minus B repeatDownloads 0.0 lower in 0 of 6
PASS installed RAM trials, retained state, JS/CSS, images, launcher and runtime
```


Gallery (six pairs):
```text
Idle USS coverage A 6 of 6
MEDIAN A {"activePlusRestSecCPU": 7.5547, "activeSecCPU": 7.4375, "addedMiB": 141.5977, "afterScrollMiB": 599.2754, "backMs": 603.1932, "backRetained": 0.0, "backUSS": 412.8711, "closedMiB": 371.9453, "decodeReadyMs": 0.0, "downloads": 6.0, "earlyCpu": 1.1708, "earlyMiB": 611.1553, "firstPassMs": 47.6267, "frameWaitMs": 23.0, "idleCpu": 2.4964, "idleMiB": 444.5273, "lateCpu": 0.5202, "lateMiB": 586.3593, "loadMs": 4100.5873, "loadSecCPU": 6.2422, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 62.6157, "meanRestUSS": 423.9876, "openMiB": 644.9668, "paintMs": 831.755, "privateResidentMiB": 445.3125, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 0.781, "restMiB": 592.6524, "restSecCPU": 0.1406, "restSeconds": 18.0, "restUSS": 410.4648, "returnMs": 46.9775, "revisitMs": 36.0594, "revisitSecCPU": 0.6484, "revisitSwitchMs": 25.3567, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 31.952, "scrollSecCPU": 0.6562, "secondPassMs": 39.5159, "slowestMs": 60.0819, "switchSecCPU": 0.3281, "switchUSS": 456.2012, "switchedMiB": 585.6328, "uss12": 419.0235, "uss6": 419.6191}
Idle USS coverage B 6 of 6
MEDIAN B {"activePlusRestSecCPU": 7.336, "activeSecCPU": 7.1797, "addedMiB": 141.4531, "afterScrollMiB": 600.1426, "backMs": 572.2826, "backRetained": 0.0, "backUSS": 409.461, "closedMiB": 370.9356, "decodeReadyMs": 0.0, "downloads": 6.0, "earlyCpu": 1.1709, "earlyMiB": 610.8886, "firstPassMs": 47.024, "frameWaitMs": 21.75, "idleCpu": 1.8723, "idleMiB": 445.7402, "lateCpu": 1.0403, "lateMiB": 586.7236, "loadMs": 4097.154, "loadSecCPU": 6.0469, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 60.751, "meanRestUSS": 421.57, "openMiB": 647.3262, "paintMs": 841.59, "privateResidentMiB": 438.7636, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 0.5207, "restMiB": 593.2129, "restSecCPU": 0.0938, "restSeconds": 18.0, "restUSS": 408.6231, "returnMs": 46.5211, "revisitMs": 37.1608, "revisitSecCPU": 0.7578, "revisitSwitchMs": 25.4451, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 32.3251, "scrollSecCPU": 0.7188, "secondPassMs": 39.5477, "slowestMs": 63.5636, "switchSecCPU": 0.4062, "switchUSS": 448.7227, "switchedMiB": 586.043, "uss12": 417.0918, "uss6": 418.5176}
A minus B idleMiB -1.2129 lower in 3 of 6
A minus B paintMs -8.085 lower in 4 of 6
A minus B lateMiB -0.8614 lower in 5 of 6
A minus B closedMiB 0.5254 lower in 3 of 6
A minus B switchUSS 3.2403 lower in 2 of 6
A minus B uss6 0.8223 lower in 1 of 6
A minus B uss12 2.4511 lower in 1 of 6
A minus B restMiB -1.2665 lower in 5 of 6
A minus B restUSS 1.2246 lower in 0 of 6
A minus B meanRestUSS 1.6556 lower in 1 of 6
A minus B restCPU 0.2603 lower in 2 of 6
A minus B backMs 6.6008 lower in 3 of 6
A minus B backUSS 7.2403 lower in 2 of 6
A minus B backRetained 0.0 lower in 0 of 6
A minus B addedMiB -0.795 lower in 3 of 6
A minus B privateResidentMiB 0.5429 lower in 3 of 6
A minus B returnMs 0.6015 lower in 0 of 6
A minus B firstPassMs 0.4997 lower in 1 of 6
A minus B slowestMs -9.8222 lower in 5 of 6
A minus B loadSecCPU 0.1641 lower in 2 of 6
A minus B switchSecCPU -0.0156 lower in 3 of 6
A minus B activeSecCPU 0.2031 lower in 2 of 6
A minus B activePlusRestSecCPU 0.2188 lower in 2 of 6
A minus B restSecCPU 0.0469 lower in 2 of 6
A minus B mae320 0.0 lower in 0 of 6
A minus B mae480 0.0 lower in 0 of 6
A minus B rms320 0.0 lower in 0 of 6
A minus B rms480 0.0 lower in 0 of 6
A minus B revisitMs -0.7195 lower in 3 of 6
A minus B revisitSwitchMs -0.2323 lower in 3 of 6
A minus B decodeReadyMs 0.0 lower in 0 of 6
A minus B frameWaitMs 1.25 lower in 1 of 6
A minus B revisitSecCPU -0.1094 lower in 3 of 6
A minus B scrollMs -0.0896 lower in 3 of 6
A minus B maxScrollMs 0.4574 lower in 2 of 6
A minus B scrollSecCPU -0.0077 lower in 3 of 6
A minus B afterScrollMiB -1.9277 lower in 5 of 6
A minus B downloads 0.0 lower in 0 of 6
A minus B repeatDownloads 0.0 lower in 0 of 6
PASS installed RAM trials, retained state, JS/CSS, images, launcher and runtime
```

### RAM phase launch record
Workflow commit [26dfa06](https://github.com/gooddog594-svg/firerust/commit/26dfa06101614f31087c9071c8eb645dec25b230), 32 MiB decoded cap, 30 s rest, six mixed/eight gallery tabs. All checked CI active-status queries returned zero before launch. Parallel matrix of two chosen to fit remaining window. Run 52863359638: completed successfully (see closure below).
No product defaults changed or release published.

### Session closed — 31 Dec 2026 00:17 London

RAM run [52863359638](https://github.com/gooddog594-svg/firerust/actions/runs/52863359638) completed successfully before cutoff. Verified installed 0.18.8, fixed 2.5 MiB compressed cache; A=32 MiB decoded cap, B=installed default. Six balanced pairs per job, 30 s rest. Full paired results below.

[Mixed six tabs](https://github.com/gooddog594-svg/firerust/actions/runs/52863359638/job/163650235295)

```text
Decoded surface cap A=32 MiB B=installed default; fixed installed 2.5 MiB
CONFIG {'A': {}, 'B': {}} ['AB', 'BA', 'BA', 'AB', 'AB', 'BA'] 6 6 14
Idle USS coverage A 6 of 6
MEDIAN A {"activePlusRestSecCPU": 4.3828, "activeSecCPU": 4.0391, "addedMiB": 125.3516, "afterScrollMiB": 589.1348, "backMs": 471.4788, "backRetained": 0.0, "backUSS": 385.8672, "closedMiB": 374.7676, "decodeReadyMs": 0.0, "downloads": 6.0, "earlyCpu": 1.7569, "earlyMiB": 599.8379, "first18SecCPU": 0.0859, "firstPassMs": 39.8299, "frameWaitMs": 19.5, "idleCpu": 1.5613, "idleMiB": 454.5684, "lateCpu": 0.5204, "lateMiB": 578.6055, "loadMs": 2393.1515, "loadSecCPU": 2.9609, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 62.4228, "meanRestUSS": 396.4635, "openMiB": 659.6368, "paintMs": 661.385, "privateResidentMiB": 401.2031, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 1.0415, "restMiB": 567.1904, "restSecCPU": 0.3125, "restSeconds": 30.0, "restUSS": 375.0156, "returnMs": 36.74, "revisitMs": 27.2829, "revisitSecCPU": 0.2422, "revisitSwitchMs": 20.6598, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 31.983, "scrollSecCPU": 0.5703, "secondPassMs": 38.8407, "slowestMs": 67.1246, "switchSecCPU": 0.3516, "switchUSS": 416.0762, "switchedMiB": 576.7285, "tailSecCPU": 0.2266, "uss12": 400.4472, "uss18": 392.7364, "uss24": 392.0312, "uss6": 401.8184}
Idle USS coverage B 6 of 6
MEDIAN B {"activePlusRestSecCPU": 4.2344, "activeSecCPU": 3.9766, "addedMiB": 125.3291, "afterScrollMiB": 589.9472, "backMs": 468.0542, "backRetained": 0.0, "backUSS": 385.7031, "closedMiB": 375.0273, "decodeReadyMs": 0.0, "downloads": 6.0, "earlyCpu": 1.7569, "earlyMiB": 600.9472, "first18SecCPU": 0.0938, "firstPassMs": 37.0648, "frameWaitMs": 27.5, "idleCpu": 2.3418, "idleMiB": 454.7735, "lateCpu": 0.5205, "lateMiB": 579.5371, "loadMs": 2256.822, "loadSecCPU": 3.125, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 62.4799, "meanRestUSS": 397.2971, "openMiB": 656.8164, "paintMs": 628.675, "privateResidentMiB": 407.2168, "processes": 13.0, "repeatDownloads": 0.0, "restCPU": 1.0415, "restMiB": 568.4111, "restSecCPU": 0.3125, "restSeconds": 30.0, "restUSS": 374.3086, "returnMs": 33.7359, "revisitMs": 36.1898, "revisitSecCPU": 0.3203, "revisitSwitchMs": 21.116, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 32.3385, "scrollSecCPU": 0.5312, "secondPassMs": 31.9523, "slowestMs": 47.7934, "switchSecCPU": 0.375, "switchUSS": 422.5762, "switchedMiB": 576.0293, "tailSecCPU": 0.2031, "uss12": 400.6211, "uss18": 393.1464, "uss24": 392.3945, "uss6": 401.8223}
A minus B idleMiB 0.6036 lower in 2 of 6
A minus B paintMs -3.1 lower in 3 of 6
A minus B lateMiB -0.334 lower in 3 of 6
A minus B closedMiB -0.7129 lower in 3 of 6
A minus B switchUSS -6.6719 lower in 4 of 6
A minus B uss6 -0.2539 lower in 3 of 6
A minus B uss12 -0.2734 lower in 3 of 6
A minus B uss18 -0.498 lower in 5 of 6
A minus B uss24 -0.4218 lower in 4 of 6
A minus B restMiB -1.4609 lower in 4 of 6
A minus B restUSS 0.5703 lower in 3 of 6
A minus B meanRestUSS -0.9723 lower in 4 of 6
A minus B restCPU -0.1302 lower in 4 of 6
A minus B backMs -6.157 lower in 3 of 6
A minus B backUSS 0.5567 lower in 3 of 6
A minus B backRetained 0.0 lower in 0 of 6
A minus B addedMiB -0.6661 lower in 3 of 6
A minus B privateResidentMiB -4.0215 lower in 4 of 6
A minus B returnMs 3.0579 lower in 1 of 6
A minus B firstPassMs 4.141 lower in 2 of 6
A minus B slowestMs 15.3154 lower in 0 of 6
A minus B loadSecCPU -0.1797 lower in 4 of 6
A minus B switchSecCPU -0.0703 lower in 3 of 6
A minus B activeSecCPU -0.1172 lower in 3 of 6
A minus B activePlusRestSecCPU -0.1406 lower in 3 of 6
A minus B restSecCPU -0.039 lower in 4 of 6
A minus B first18SecCPU -0.0078 lower in 3 of 6
A minus B tailSecCPU 0.0235 lower in 2 of 6
A minus B mae320 0.0 lower in 0 of 6
A minus B mae480 0.0 lower in 0 of 6
A minus B rms320 0.0 lower in 0 of 6
A minus B rms480 0.0 lower in 0 of 6
A minus B revisitMs -13.2995 lower in 5 of 6
A minus B revisitSwitchMs -0.6395 lower in 4 of 6
A minus B decodeReadyMs 0.0 lower in 1 of 6
A minus B frameWaitMs -8.5 lower in 5 of 6
A minus B revisitSecCPU -0.0156 lower in 4 of 6
A minus B scrollMs -0.701 lower in 5 of 6
A minus B maxScrollMs -0.1123 lower in 3 of 6
A minus B scrollSecCPU 0.0468 lower in 2 of 6
A minus B afterScrollMiB 0.0137 lower in 2 of 6
A minus B downloads 0.0 lower in 0 of 6
A minus B repeatDownloads 0.0 lower in 0 of 6
PASS installed RAM trials, retained state, JS/CSS, images, launcher and runtime
```

[Gallery eight tabs reversed](https://github.com/gooddog594-svg/firerust/actions/runs/52863359638/job/163650235172)

```text
Decoded surface cap A=32 MiB B=installed default; fixed installed 2.5 MiB
CONFIG {'A': {}, 'B': {}} ['BA', 'AB', 'AB', 'BA', 'BA', 'AB'] 8 8 14
Idle USS coverage A 6 of 6
MEDIAN A {"activePlusRestSecCPU": 10.9297, "activeSecCPU": 10.2188, "addedMiB": 213.0323, "afterScrollMiB": 670.9414, "backMs": 605.631, "backRetained": 0.0, "backUSS": 439.3867, "closedMiB": 376.2911, "decodeReadyMs": 0.0, "downloads": 0.0, "earlyCpu": 2.0488, "earlyMiB": 686.8593, "first18SecCPU": 0.0625, "firstPassMs": 47.529, "frameWaitMs": 26.75, "idleCpu": 2.1843, "idleMiB": 446.0293, "lateCpu": 0.0, "lateMiB": 659.5615, "loadMs": 5491.8592, "loadSecCPU": 8.5157, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 62.1252, "meanRestUSS": 457.9861, "openMiB": 724.8496, "paintMs": 849.35, "privateResidentMiB": 479.1778, "processes": 15.0, "repeatDownloads": 0.0, "restCPU": 1.9787, "restMiB": 642.1943, "restSecCPU": 0.5938, "restSeconds": 30.0, "restUSS": 430.959, "returnMs": 46.8265, "revisitMs": 38.156, "revisitSecCPU": 1.1172, "revisitSwitchMs": 27.434, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 32.5024, "scrollSecCPU": 0.8359, "secondPassMs": 42.5465, "slowestMs": 63.1081, "switchSecCPU": 0.6719, "switchUSS": 479.6348, "switchedMiB": 657.2285, "tailSecCPU": 0.5156, "uss12": 463.8809, "uss18": 451.8184, "uss24": 453.2305, "uss6": 466.6171}
Idle USS coverage B 6 of 6
MEDIAN B {"activePlusRestSecCPU": 10.4375, "activeSecCPU": 9.8985, "addedMiB": 213.7822, "afterScrollMiB": 670.7422, "backMs": 592.7558, "backRetained": 0.0, "backUSS": 443.9062, "closedMiB": 376.1152, "decodeReadyMs": 0.0, "downloads": 0.0, "earlyCpu": 1.7558, "earlyMiB": 687.4013, "first18SecCPU": 0.0625, "firstPassMs": 47.4129, "frameWaitMs": 22.25, "idleCpu": 2.1843, "idleMiB": 444.5, "lateCpu": 0.3901, "lateMiB": 659.2149, "loadMs": 5575.8443, "loadSecCPU": 8.2421, "mae320": 0.0072, "mae480": 0.0122, "maxScrollMs": 62.4736, "meanRestUSS": 459.3229, "openMiB": 723.9864, "paintMs": 832.96, "privateResidentMiB": 491.7969, "processes": 15.0, "repeatDownloads": 0.0, "restCPU": 1.8745, "restMiB": 641.2529, "restSecCPU": 0.5625, "restSeconds": 30.0, "restUSS": 431.2246, "returnMs": 47.2201, "revisitMs": 38.0388, "revisitSecCPU": 1.0938, "revisitSwitchMs": 25.0878, "rms320": 0.0849, "rms480": 0.1105, "scrollMs": 32.512, "scrollSecCPU": 1.0078, "secondPassMs": 39.252, "slowestMs": 63.0613, "switchSecCPU": 0.4765, "switchUSS": 488.2403, "switchedMiB": 656.1562, "tailSecCPU": 0.5078, "uss12": 464.0957, "uss18": 451.8711, "uss24": 452.1992, "uss6": 466.9922}
A minus B idleMiB 1.541 lower in 2 of 6
A minus B paintMs 30.895 lower in 2 of 6
A minus B lateMiB 1.1787 lower in 1 of 6
A minus B closedMiB 0.3712 lower in 2 of 6
A minus B switchUSS -10.8399 lower in 5 of 6
A minus B uss6 -0.1699 lower in 3 of 6
A minus B uss12 1.2773 lower in 2 of 6
A minus B uss18 0.6211 lower in 2 of 6
A minus B uss24 0.3008 lower in 3 of 6
A minus B restMiB 0.8096 lower in 3 of 6
A minus B restUSS 0.4141 lower in 2 of 6
A minus B meanRestUSS -0.4748 lower in 3 of 6
A minus B restCPU 0.2604 lower in 2 of 6
A minus B backMs 12.75 lower in 2 of 6
A minus B backUSS -1.5195 lower in 5 of 6
A minus B backRetained 0.0 lower in 0 of 6
A minus B addedMiB -0.3623 lower in 4 of 6
A minus B privateResidentMiB -4.0156 lower in 3 of 6
A minus B returnMs -0.4166 lower in 5 of 6
A minus B firstPassMs 0.1144 lower in 2 of 6
A minus B slowestMs -0.14 lower in 4 of 6
A minus B loadSecCPU 0.3125 lower in 1 of 6
A minus B switchSecCPU 0.1875 lower in 2 of 6
A minus B activeSecCPU 0.3828 lower in 1 of 6
A minus B activePlusRestSecCPU 0.5 lower in 1 of 6
A minus B restSecCPU 0.0781 lower in 2 of 6
A minus B first18SecCPU -0.0078 lower in 3 of 6
A minus B tailSecCPU 0.0469 lower in 2 of 6
A minus B mae320 0.0 lower in 0 of 6
A minus B mae480 0.0 lower in 0 of 6
A minus B rms320 0.0 lower in 0 of 6
A minus B rms480 0.0 lower in 0 of 6
A minus B revisitMs 0.6591 lower in 3 of 6
A minus B revisitSwitchMs 0.8761 lower in 2 of 6
A minus B decodeReadyMs 0.0 lower in 2 of 6
A minus B frameWaitMs 3.0 lower in 1 of 6
A minus B revisitSecCPU 0.0234 lower in 2 of 6
A minus B scrollMs -0.2207 lower in 3 of 6
A minus B maxScrollMs -0.1342 lower in 4 of 6
A minus B scrollSecCPU -0.1328 lower in 3 of 6
A minus B afterScrollMiB 2.4277 lower in 2 of 6
A minus B downloads 0.0 lower in 0 of 6
A minus B repeatDownloads 0.0 lower in 0 of 6
PASS installed RAM trials, retained state, JS/CSS, images, launcher and runtime
```

Reject decoded cap: mixed/gallery paired mean USS -0.9723/-0.4748 MiB, but endpoint +0.5703/+0.4141 MiB; active+rest CPU -0.1406/+0.5000 s, separate revisit CPU -0.0156/+0.0234 s. Mixed worst return latency +15.3154 ms (0/6 lower). Both jobs passed functional checks, all USS samples present, no repeat slide requests, unchanged thumbnail MAE/RMS. Back reloaded, not restored. CPU phase already recorded above; reject weight 1000. Across both phases 48 measured launches, 24 pairs, four successful jobs, no incomplete jobs reported. No cumulative shipped savings: independent candidates cannot be added and neither is adopted. CPU counters can miss exited processes; active+rest excludes startup, pre-switch idle, revisit and Back. USS is unique resident memory, private commit is distinct; warmed synthetic local fixtures and frame callbacks do not establish real-world network, physical presentation or perceived quality. Next experiment: isolate an intermediate decoded cap (64 MiB) versus unchanged default, balanced mixed/gallery plus text control, same compressed cache and quality checks; require repeatable mean and endpoint USS reduction without CPU or latency regression. Proposal only; no new jobs or release. All product defaults unchanged.


### 31 Dec 2026 — three-hour RAM session (00:19–03:19 London)

[First Windows screen](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557) compares the JavaScript nursery cap at 32 MiB (Gecko source default 64 MiB) and GC allocation threshold at 16 MiB (source default 27 MiB), independently against the unchanged installed 0.18.8 extra cache configuration. Six text or mixed tabs, each processing four batches of 180,000 structured JS records and retaining 4,000 at a time. The checksum and retained state are verified before and after tab switching and Back. Each job is six balanced A/B pairs and a 30 s idle window. Mixed includes gallery images and fidelity checks. CPU time and allocation duration, worst tab return, memory samples and image downloads are recorded. The [harness](https://github.com/gooddog594-svg/firerust/commit/4209e1189a8556b959268ebd26e963a2f83dad71) passed Python syntax, Node fixture checksum and local mocked six-pair config/profile restoration with injected faults. Windows results pending.

[Next harness preparation](https://github.com/gooddog594-svg/firerust/commit/d4aa3348c09d6c59868511feffbd8c35c9cda02d) adds the option of lighter allocation pressure (two 45,000-record batches, 1,000 retained), verified in Node, and further isolated GC options. Planned 01:19–02:19 screen nursery cap 16 MiB and zero retained empty GC chunks; 02:19–03:19 replicate whichever candidate has repeatable RAM savings without functional, CPU, latency, or image-quality regression, or screen low-frequency heap growth 120% and malloc threshold base 24 MiB if none qualifies. These are benchmark-only preferences. No product defaults changed; no release or publication.


**First completed candidate — 32 MiB nursery cap.** Both Windows jobs passed and the verifier reproduced all 24 measured rows and 81 paired metrics. Candidate minus B:

| Workload | Mean idle USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Back (ms) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557/job/163671639838) | -1.74 (5/6 lower) | +1.33 (2/6) | -0.03 | -0.125 | +14.47 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557/job/163671640265) | +2.48 (1/6 lower) | +1.78 (2/6) | +0.43 | -0.133 | +0.63 |

Reject nursery32 for RAM. In mixed tabs it reduced post-scroll private resident by 9.79 MiB but the end of 30 s had increased, and Back was slower. In text tabs mean RAM was higher in 5/6 pairs. CPU improvement does not justify the memory tradeoff; text max heap work latency increased 5.5 ms, and gallery revisit CPU was unavailable in two paired blocks. No image-quality or request-count change. [Archived data](benchmarks/2026-12-31). The checker now verifies logged paired/arm medians, detects corrupted values, and can explicitly skip incomplete optional revisit/role CPU or RAM counters with no inferred deltas. Four earlier jobs (48 rows) independently verified as well. Future heap runs report parent, content and other endpoint USS from one consistent process sample; mocked unstable-process and role sum checks passed, Windows verification pending.


**First screen completed at 00:55.** GC allocation threshold 16 MiB vs source default 27 MiB on installed 0.18.8, six pairs per job. Both jobs passed and all 24 measured rows and 82 paired metrics independently reproduced.

| Workload | Mean idle USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Heap work latency (ms) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557/job/163671640248) | +237.80 (1/6 lower) | +81.54 (0/6) | +261.00 | -0.180 | +4.5 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557/job/163671640104) | +248.04 (0/6 lower) | +69.59 (0/6) | +272.55 | +0.305 | +9.5 |

Reject gc16, a substantial RAM regression. In both workloads private commit stayed elevated even when resident memory fell late in the idle window, consistent with a difference in reclamation timing. This is an observation, not a demonstrated GC mechanism. The mixed median active+rest CPU was lower but Back/revisit slowed, text CPU increased in every pair, and thumbnail errors were unchanged. No new shipped gains. [Archived raw measurement rows](benchmarks/2026-12-31).

**Second round launched immediately, 00:56** [Run 52874530630](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630) compares nursery16 and empty0, each on six mixed and six text tabs. No other CI active before launch. Same installed compressed cache, checksum, balanced pairs and 30 s rest. New endpoint process buckets pending Windows validation. [Additional worker benchmark preparation](https://github.com/gooddog594-svg/firerust/commit/e40b7949d4f1b1b84de080470a288f3b94ac955a) supports worker16 and worker32, with a dedicated worker retaining a verifiable subset of allocated objects; local worker checksum and state-message mock passed. Use as a follow-up if time allows. No product defaults changed.


**Second round partial — 16 MiB nursery cap.** Both jobs passed. All 24 measured rows and 88 reported deltas reproduced, with complete end-of-window role USS. Candidate minus B:

| Workload | Mean 30 s USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | End content USS (MiB) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630/job/163687936796) | -11.98 (6/6 lower) | +5.32 (0/6) | -30.17 (6/6) | -0.766 | +6.93 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630/job/163687936616) | -10.91 (6/6 lower) | +4.65 (1/6) | -22.59 (6/6) | -0.008 | +4.59 |

Strong transient reductions, but final resident content memory increases. Mixed heap work median fell 7.75 ms and Back fell 21.82 ms. Text scroll CPU increased 0.25 s and max allocation latency increased 4.5 ms; total active+rest CPU nearly unchanged. Hold for replication, no adoption. The next experiment will use a longer 60 s observation window and an intermediate 24 MiB nursery. The benchmark and replay checker now report and independently verify the first and subsequent 30 s resident means (synthetic linear samples passed). This will distinguish sustained improvement from differences in the time at which memory is reclaimed.


**Second round completed 01:29 — zero retained empty GC chunks.** Both jobs passed; 24 rows and 89 reported paired metrics independently verified.

| Workload | Mean USS (MiB) | Endpoint USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Back (ms) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630/job/163687936627) | +0.68 (1/6 lower) | +1.03 | -6.53 | -0.570 | +19.67 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630/job/163687936707) | +1.26 (3/6 lower) | +1.74 | -9.20 | +0.141 | -5.42 |

Reject empty0. Commit savings did not translate into resident RAM savings. Mixed CPU dropped in all pairs but Back was slower in five; text active+rest CPU increased in five. No image quality or repeat request change.

**Third round launched 01:30** [Run 52879033151](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151) tests the intermediate 24 MiB nursery on six mixed/text tabs with 30 s rest and replicates the 16 MiB nursery on the same workloads with 60 s rest. Same 2.5 MiB compressed image cache and six pairs per job; separate first/second 30 s means identify whether memory savings persist. Queue was clear before launch. No product defaults changed.


**Third round partial — 24 MiB nursery.** Both jobs passed, 24 rows and 89 paired metrics verified.

| Workload | Mean 30 s USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Back (ms) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151/job/163702956501) | -5.77 (5/6 lower) | +1.05 (2/6) | -23.79 | +0.336 | +14.64 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151/job/163702956850) | -8.18 (6/6 lower) | -1.18 (6/6) | -23.70 | +0.297 | -1.91 |

Reject 24 MiB for now. Text end USS is consistently smaller, but active+rest CPU rose in five pairs and maximum allocation latency rose 11 ms in all six. Mixed CPU rose in four pairs and Back slowed in four. Image quality/request checks passed. The two 60 s nursery16 checks remain running. Added finer 12 and 20 MiB nursery trial options for follow-up, no product preference change.


**Third round completed 02:11 — 60 s nursery16 replication.** Both Windows jobs passed, all 24 measured rows and 103 paired deltas independently verified including separate idle means.

| Workload | First 30 s mean USS (MiB) | Last 30 s mean USS (MiB) | Full mean USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) |
|---|---:|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151/job/163702956867) | -8.90 (5/6 lower) | +9.99 (2/6) | -1.61 | +10.01 | -26.58 | -0.039 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151/job/163702956769) | -5.23 (5/6 lower) | +6.04 (0/6) | +0.51 | +5.63 | -24.10 | -0.039 |

Reject nursery16 for general deployment. Its transient commit and USS savings repeated, but the resident RAM regression after 30 s also repeated and is attributable to the content process bucket (paired endpoint +11.05 MiB mixed, +5.36 MiB text). Mixed revisit +6.60 ms and switch CPU +0.094 s; text overall active+rest CPU nearly unchanged. Neither the 16 nor 24 nor 32 MiB nursery has established a sustained, regression-free gain. Raw rows saved in [benchmark archive](benchmarks/2026-12-31). Previously archived 14 jobs (168 measured rows, 593 paired metrics) were refetched from GitHub and replayed successfully; one incomplete optional mixed revisit CPU counter was explicitly omitted.

**Fourth round launched 02:11** [Run 52884374523](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523) tests a dedicated Worker nursery cap of 16 MiB (source default 64 MiB) and low-frequency JS heap growth 120% (source default 150%), each against the unchanged 0.18.8 config on six mixed/text tabs with 30 s rest. Worker fixture verifies actual retained selection by messages on return and Back. CI queue clear before launch. No defaults changed.


**Fourth round partial — 16 MiB dedicated Worker nursery.** Both jobs passed, Worker retained state verified across tab changes and Back, 24 measured rows and 89 deltas independently reproduced.

| Workload | Mean 30 s USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Scroll CPU (s) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523/job/163720668357) | -1.97 (4/6 lower) | +0.79 (1/6) | -0.04 | -0.070 | +0.336 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523/job/163720667996) | -1.51 (4/6 lower) | -3.77 (6/6) | +2.53 | +0.039 | +0.242 |

Do not adopt. Small mean improvements but mixed endpoint higher, text Back +6.80 ms, and scroll CPU rose in five of six pairs in each workload. The text endpoint saving primarily appeared in the parent/helper buckets rather than content, so the result does not establish a general per-Worker saving. No image quality or request-count change. The two low-frequency growth trials are running.


**Fourth round completed 02:44 — low-frequency heap growth 120%.** Both jobs passed; 24 measured rows and 89 reported paired metrics reproduced. The candidate substantially increased resident RAM and commit.

| Workload | Mean USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Max heap work (ms) |
|---|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523/job/163720668534) | +406.47 (0/6 lower) | +32.78 | +448.02 | -0.563 | +9.5 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523/job/163720668491) | +402.70 (1/6 lower) | +24.19 | +450.49 | +0.430 | +10.5 |

Reject growth120. Mixed CPU improvement and faster Back do not outweigh the memory regression; text CPU and max allocation latency rose. Strongly elevated private commit and resident memory during the initial 30 s are measured, not a proven explanation of the GC behavior. No repeat slide requests or image error changes.

**Fifth and final round launched immediately 02:45** [Run 52888699094](https://github.com/gooddog594-svg/firerust/actions/runs/52888699094), 20 MiB nursery versus unchanged default, mixed and text six-tab workloads with 60 s rest and six pairs per job. Tests have 29-minute limits with hard 03:19 London cutoff and no other CI active at launch. The intermediate cap is tested because 16 and 24 MiB produced meaningful early savings but both had regressions. No product defaults changed or release published.


**Fifth round completed — 20 MiB nursery, 60 s idle.** Both jobs passed. Paired candidate-minus-baseline medians:

| Workload | First 30 s mean USS (MiB) | Last 30 s mean USS (MiB) | Full mean USS (MiB) | End USS (MiB) | Late commit (MiB) | Active+rest CPU (s) | Back (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| [6 mixed](https://github.com/gooddog594-svg/firerust/actions/runs/52888699094/job/163735155673) | unavailable | unavailable | unavailable | +1.90 (2/6 lower) | -2.03 (5/6 lower) | -0.109 | -37.67 |
| [6 text](https://github.com/gooddog594-svg/firerust/actions/runs/52888699094/job/163735155121) | -2.50 (5/6 lower) | +2.18 (1/6 lower) | +0.0002 (effectively zero) | +2.45 (2/6 lower) | +1.17 (1/6 lower) | -0.188 | +23.11 |

Three baseline mixed launches lacked the 30-second USS sample needed for the time-window means; no incomplete-pair averages or imputed values are reported. The cause of the missing measurements is not established. Both jobs' 24 records and 99 reported paired metrics were independently rechecked. Text max heap-work latency increased 8 ms and worst tab latency increased 4.40 ms. Mixed endpoint content USS increased 0.64 MiB and text increased 2.75 MiB. Neither workload showed extra gallery requests on revisit or changed thumbnail error. Reject nursery20: no established sustained memory gain and text navigation regressions.

### 180-minute RAM optimisation session — final results (31 Dec 2026, London)

Window 00:19–03:19. Five sequential Actions runs, 18 successful Windows benchmark jobs, 216 measured launches (108 A/B pairs), plus 36 warm-up launches. Every comparison is against the unchanged installed 0.18.8 baseline, including its 2.5 MiB compressed image cache. Values below are separate paired median candidate-minus-baseline differences, not additive or shipped improvements.

| Candidate | Mixed / text mean USS (MiB) | Mixed / text end USS (MiB) | Decision |
|---|---:|---:|---|
| nursery32 (30 s) | -1.74 / +2.48 | +1.33 / +1.78 | Reject |
| gc16 (30 s) | +237.80 / +248.04 | +81.54 / +69.59 | Reject |
| nursery16 (30 s) | -11.98 / -10.91 | +5.32 / +4.65 | Reject after replication |
| empty0 (30 s) | +0.68 / +1.26 | +1.03 / +1.74 | Reject |
| nursery24 (30 s) | -5.77 / -8.18 | +1.05 / -1.18 | Reject (CPU and heap latency) |
| nursery16 (60 s) | -1.61 / +0.51 | +10.01 / +5.63 | Reject (late resident regression) |
| worker16 (30 s) | -1.97 / -1.51 | +0.79 / -3.77 | Reject (scroll CPU) |
| growth120 (30 s) | +406.47 / +402.70 | +32.78 / +24.19 | Reject |
| nursery20 (60 s) | unavailable / +0.0002 | +1.90 / +2.45 | Reject |

Largest early average resident saving was 11.98 MiB mixed and 10.91 MiB text with nursery16 (all six pairs in each job); private commit also fell 30.17/22.59 MiB. The longer repeat established a late resident regression, so none of this is a verified product saving. No candidate adopted. Installed defaults, security behavior, cache budget and release remain unchanged; no publication. Benchmark tooling and measurement/replay checks are retained on windows-preview.

**Limitations and next experiment.** Windows hosted runners and synthetic six-tab fixtures measure relative behavior rather than absolute RAM on users' hardware. Six independent pairs per job, 30/60 s observation, CPU and navigation noise, and missing optional sample counters limit generalisation. More aggressive GC settings produced counterintuitive increases rather than reliable savings. First improve USS sampling at process-tree turnover: retry consistent snapshots within a bounded sampling slot, retain actual timestamps and reason codes, verify timestamp-weighted means and role sums, and omit incomplete pairs without imputation. Then re-run the unchanged baseline against itself to establish measurement noise before screening another isolated, non-security-related memory optimisation on longer mixed/text and realistic browsing workloads. Require sustained resident and peak-memory improvement with no material CPU, latency, state-retention or image-quality regression. No further jobs launched for this session.

All five runs: [1](https://github.com/gooddog594-svg/firerust/actions/runs/52869666557), [2](https://github.com/gooddog594-svg/firerust/actions/runs/52874530630), [3](https://github.com/gooddog594-svg/firerust/actions/runs/52879033151), [4](https://github.com/gooddog594-svg/firerust/actions/runs/52884374523), [5](https://github.com/gooddog594-svg/firerust/actions/runs/52888699094). [Archived measurement rows and paired deltas](benchmarks/2026-12-31).

**Final archive audit (03:16).** Re-fetched all 18 current-session logs from the branch and independently recomputed 809 reported paired medians and lower-pair counts from 216 measured rows; no mismatches. All 18 job statuses were independently rechecked as completed/success. Three incomplete idle sample series in nursery20 mixed are retained and excluded from unsupported mean comparisons. No extra Windows trial is scheduled in the remaining session window.

For absolute context, in the 60 s nursery16 repetition, marginal medians of the unchanged six-tab baseline were 497.86/478.06 MiB mean USS and 387.48/373.31 MiB endpoint USS (mixed/text); candidate endpoints were 394.97/379.53 MiB. The final nursery20 unchanged baseline endpoints were 390.50/374.30 MiB and candidate endpoints 391.81/376.83 MiB. These separate group medians are not the median of paired differences; use the paired table for decisions. Hosted-runner USS is private resident process-tree RAM, not a universal Task Manager total.
