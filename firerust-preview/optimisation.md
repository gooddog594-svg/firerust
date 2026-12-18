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
