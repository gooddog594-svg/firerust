# FireRust optimisation log

## 18 December 2026, 00:37 London

[Windows package checks](https://github.com/gooddog594-svg/firerust/actions/runs/50183850652) passed before this change. [Portable comparison](https://github.com/gooddog594-svg/firerust/actions/runs/50193798223) ran six headless launches on the same SHA-256 checked v0.18.1-preview.1 ZIP, swapping only the Rust launcher. Both followed the bundled homepage after copying to a path containing spaces. The old launcher reset a chosen about:blank after another copy. The candidate preserved it and skips rewriting preferences for custom homepages. No RAM or CPU claim.

Next, benchmark the resident launcher cost on the same ZIP using alternating trial order and total process private bytes. Keep release checks separate.
