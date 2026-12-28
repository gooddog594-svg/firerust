# FireRust Preview for Windows x64

Download **FireRust-Setup-x64.exe** from the [releases page](https://github.com/gooddog594-svg/firerust/releases) and run it. The installer is unsigned, installs per-user to `%LOCALAPPDATA%\Programs\FireRust`, and adds Start menu and desktop shortcuts. It bundles Mozilla's stock Gecko runtime with a Rust launcher and FireRust profile defaults (`browser-defaults.js`); it is not built from this fork's Gecko source.

Fresh installations use the logo-only new tab for Home. Upgrades preserve your existing profile at `%LOCALAPPDATA%\FireRust\profile`, including homepage choices and custom styles. Uninstalling removes the program but leaves the profile in place; delete that folder yourself if you want the profile gone too, after backing up anything you need.

### Optional image cache setting

In 0.18.7, select **Use less memory for image-heavy tabs** during setup to lower the cache for unused compressed images from 20 MiB to 5 MiB. It starts unchecked on a new install. This can reduce memory while browsing photo feeds and cost additional CPU when returning to tabs. It leaves live tabs and their form data in place.

The verified [0.18.8 Windows candidate](https://github.com/gooddog594-svg/firerust/actions/runs/52335784007) adds an unchecked **Use a 2.5 MiB cache** choice under the memory saver. It is a CI installer artifact, not a published release. Select the parent option alone for 5 MiB, or both for 2.5 MiB. The smaller setting may require additional CPU when loading images or reloading pages. These sizes refer to the unused compressed image cache, not the browser's total RAM.

To switch modes, close FireRust and run the installer again. Clear the parent checkbox to restore standard settings. Keep the parent checked and clear the child to restore 5 MiB. Existing task selections and profiles are preserved on upgrade. Each mode changes an application default; an explicit profile preference for `image.cache.size` still takes priority.

The 0.18.8 candidate's downloaded installer SHA-256 is `90a52fbef2f8f1e822a01eb07c7d42defecd65bd870d5b8f7f707c873662ee69`.

Performance work is evidence-led and logged in [optimisation.md](optimisation.md), including rejected experiments. Release notes state measured results and their limits; check the SHA-256 in the release notes against your download.

## Legacy online installer

The `FireRust-Setup-x64.exe` committed in this folder is an older, separate online installer, not the release installer above. It downloads the latest en-GB Firefox x64 runtime from Mozilla, checks its Authenticode signature, installs to `%LOCALAPPDATA%\FireRust Preview`, and refuses to overwrite an existing installation. Removing that folder deletes its profile, so back up `%LOCALAPPDATA%\FireRust Preview\profile` first.

SHA-256 for the committed legacy installer:

    FCA5388CCD230E8059913B978D2DA8D9974BDB46B6483184AA418FB6649397FA

Build the launcher and legacy setup from this folder using Windows x64 Rust MSVC:

    rustc --edition=2021 -C opt-level=z -C strip=symbols -C panic=abort -C lto -o gecko-portable.exe tools/portable-launcher.rs
    rustc --edition=2021 -C opt-level=z -C strip=symbols -C panic=abort -C lto -o FireRust-Setup-x64.exe tools/setup.rs
