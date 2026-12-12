# FireRust Preview for Windows x64

[Download the online installer](https://raw.githubusercontent.com/gooddog594-svg/firerust/windows-preview/firerust-preview/FireRust-Setup-x64.exe)

Open the unsigned EXE and press Enter to install. Setup downloads the latest en-GB Firefox x64 runtime from Mozilla, checks its Authenticode signature and extracts it to a separate folder. Open FireRust Preview from Start. The browser uses Mozilla's stock binaries and Firefox interface with a Rust launcher and 23 initial profile settings. This preview has not been built from the fork's Gecko source. Live download and first launch are unverified.

Setup refuses to overwrite an existing installation. To remove it, close the browser, back up any needed data from %LOCALAPPDATA%\FireRust Preview\profile, then remove the FireRust Preview folder and its Start menu shortcut. Removing the folder deletes the profile.

SHA-256 for FireRust-Setup-x64.exe

    FCA5388CCD230E8059913B978D2DA8D9974BDB46B6483184AA418FB6649397FA

Build from this folder using Windows x64 Rust MSVC

    rustc --edition=2021 -C opt-level=z -C strip=symbols -C panic=abort -C lto -o gecko-portable.exe tools/portable-launcher.rs
    rustc --edition=2021 -C opt-level=z -C strip=symbols -C panic=abort -C lto -o FireRust-Setup-x64.exe tools/setup.rs
