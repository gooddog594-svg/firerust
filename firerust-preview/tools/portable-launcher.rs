#![windows_subsystem = "windows"]

use std::env;
use std::ffi::OsString;
use std::fs;
use std::io::{self, Write};
use std::process::{self, Command};

fn homepage_url(folder: &std::path::Path) -> String {
    use std::fmt::Write as _;
    let page = folder.join("home/home.html");
    let mut url = String::from("file:///");
    for byte in page
        .to_string_lossy()
        .trim_start_matches(r"\\?\")
        .replace('\\', "/")
        .bytes()
    {
        if byte.is_ascii_alphanumeric() || b"-._~/:".contains(&byte) {
            url.push(byte as char);
        } else {
            write!(url, "%{byte:02X}").unwrap();
        }
    }
    url
}

fn initialize_homepage(folder: &std::path::Path, profile: &std::path::Path) -> io::Result<()> {
    seed_homepage(folder, profile, &homepage_url(folder))
}

// The installer only initialises fresh profiles. Use the same script-free
// Gecko surface as Ctrl+T, without keeping a separate file process alive.
const INSTALLED_HOME: &str = "about:newtab";

fn seed_homepage(folder: &std::path::Path, profile: &std::path::Path, url: &str) -> io::Result<()> {
    let path = profile.join("prefs.js");
    // Leave room for defaults and the escaped homepage before reading the file.
    let mut changed = false;
    let mut prefs = match fs::File::open(&path).and_then(|mut file| {
        use std::io::Read;
        let mut data = String::new();
        let bytes = usize::try_from(file.metadata()?.len()).map_err(io::Error::other)?;
        data.try_reserve_exact(bytes.saturating_add(url.len() + 512)).map_err(io::Error::other)?;
        file.read_to_string(&mut data)?;
        // UTF-16 without a BOM can pass the UTF-8 check. Never mix binary
        // preferences with text defaults or replace the user's original.
        if data.as_bytes().contains(&0) {
            return Err(io::Error::new(io::ErrorKind::InvalidData, "NUL byte in prefs.js"));
        }
        Ok(data)
    }) {
        Ok(value) => value,
        // An incomplete portable extraction may lack the initial prefs file.
        // Keep installed profiles and unreadable files on the error path.
        Err(e) if !cfg!(installed_only)
            && e.kind() == io::ErrorKind::NotFound && profile == folder.join("profile") => {
            #[cfg(portable_defaults)]
            let seed = include_str!("prefs.js");
            #[cfg(not(portable_defaults))]
            let seed = "";
            changed = true;
            seed.to_owned()
        }
        Err(e) => return Err(e),
    };
    // Windows text editors may leave a UTF-8 BOM on the first preference.
    // Match the first line without treating the BOM as part of its key.
    let had_bom = prefs.starts_with('\u{feff}');
    if had_bom { drop(prefs.drain(..'\u{feff}'.len_utf8())); }
    changed |= replace_setting(&mut prefs,
        r#"user_pref("browser.tabs.min_inactive_duration_before_unload", 300000);"#,
        r#"user_pref("browser.tabs.min_inactive_duration_before_unload", 60000);"#,
    );
    // Seed profile preferences without overriding existing user choices.
    for (name, value) in [
        ("image.mem.surfacecache.min_expiration_ms", 10000),
        ("image.mem.surfacecache.size_factor", 8),
        ("javascript.options.compact_on_user_inactive_delay", 15000),
    ] {
        let prefix = format!("user_pref(\"{name}\",");
        if !prefs.lines().any(|line| line.trim_start().starts_with(&prefix)) {
            changed = true;
            prefs.push_str(&format!("\n{prefix} {value});\n"));
        }
    }
    let dashboard = r#"user_pref("browser.newtabpage.enabled", true);"#;
    let blank = r#"user_pref("browser.newtabpage.enabled", false);"#;
    changed |= replace_setting(&mut prefs, dashboard, blank);
    if !prefs.lines().any(|line| line.trim() == blank) {
        changed = true;
        prefs.push_str(&format!("\n{blank}\n"));
    }
    let key = "user_pref(\"browser.startup.homepage\",";
    let setting = format!("{key} \"{url}\");");
    changed |= replace_setting(&mut prefs, &format!("{key} \"about:blank\");"), &setting);
    if !prefs.lines().any(|line| line.trim_start().starts_with(key)) {
        changed = true;
        prefs.push_str(&format!("\n{setting}\n"));
    }
    if !changed { return Ok(()); }
    if had_bom {
        write_prefs(profile, &["\u{feff}", &prefs])
    } else {
        write_prefs(profile, &[&prefs])
    }
}

fn write_prefs(profile: &std::path::Path, parts: &[&str]) -> io::Result<()> {
    replace_profile_file(profile, "prefs.js", parts)
}

fn replace_profile_file(profile: &std::path::Path, name: &str, parts: &[&str]) -> io::Result<()> {
    let path = profile.join(name);
    // Never truncate an existing file left by an interrupted launch.
    for attempt in 0..16 {
        let temp = profile.join(format!("{name}-{}-{attempt}.tmp", process::id()));
        let mut file = match fs::OpenOptions::new().write(true).create_new(true).open(&temp) {
            Ok(file) => file,
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        };
        let written = parts.iter().try_for_each(|part| file.write_all(part.as_bytes()));
        drop(file);
        let result = written.and_then(|_| fs::rename(&temp, &path));
        if result.is_err() {
            let _ = fs::remove_file(&temp);
        }
        return result;
    }
    Err(io::Error::new(io::ErrorKind::AlreadyExists, "Profile temporary files busy"))
}

// An existing installed profile only needs a directory check. Keep the
// recursive creation path for first launch, missing parents and errors.
fn ensure_profile(profile: &std::path::Path) -> io::Result<()> {
    if cfg!(installed_only) && profile.is_dir() {
        return Ok(());
    }
    fs::create_dir_all(profile)
}

fn launch(arguments: &[OsString]) -> io::Result<i32> {
    let launcher = env::current_exe()?;
    let folder = launcher
        .parent()
        .ok_or_else(|| io::Error::other("Could not locate the browser folder"))?;
    // Pin the installer build to the per-user profile even if the EXE is renamed.
    // The compiler can then discard the relocation and filename selection paths.
    let installed = cfg!(installed_only)
        || launcher.file_name().is_some_and(|name| name.eq_ignore_ascii_case("FireRust.exe"));
    let portable = !installed && launcher.file_name().is_some_and(|name|
        name.eq_ignore_ascii_case("FireRust-Portable.exe"));
    let runtime = if installed || portable {
        folder.join("runtime")
    } else {
        folder.to_owned()
    };
    let browser = runtime.join("firefox.exe");
    if !browser.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            if installed {
                "Missing Firefox runtime. Reinstall FireRust."
            } else {
                "Missing Firefox runtime. Reinstall FireRust or extract the entire portable ZIP."
            },
        ));
    }

    let profile = if installed {
        let local =
            env::var_os("LOCALAPPDATA").ok_or_else(|| io::Error::other("Missing LOCALAPPDATA"))?;
        std::path::PathBuf::from(local)
            .join("FireRust")
            .join("profile")
    } else {
        folder.join("profile")
    };
    ensure_profile(&profile).map_err(|error| {
        io::Error::new(
            error.kind(),
            format!(
                "Could not create the profile at {}: {error}",
                profile.display()
            ),
        )
    })?;
    if portable {
        // Track the bundled page when the extracted directory moves.
        // Do not reset a custom homepage or rewrite prefs on every launch.
        let marker = profile.join("firerust-home.txt");
        let location = folder.to_string_lossy();
        let previous = match read_location(&marker) {
            Ok(value) => value,
            Err(error) if error.kind() == io::ErrorKind::NotFound => String::new(),
            // Preserve preferences if the marker was damaged. Repair it below.
            Err(error) if error.kind() == io::ErrorKind::InvalidData => String::new(),
            Err(error) => return Err(error),
        };
        if previous != location {
            // Windows editors can add a UTF-8 BOM and a final newline.
            // Keep spaces and all other path characters intact.
            let previous = previous.strip_prefix('\u{feff}').unwrap_or(&previous)
                .trim_end_matches(['\r', '\n']);
            if previous.is_empty() {
                // Gecko creates these files on first use. Losing the location
                // marker later must not reapply the packaged preferences.
                if !marker.try_exists()?
                    && !profile.join("places.sqlite").try_exists()?
                    && !profile.join("compatibility.ini").try_exists()?
                {
                    initialize_homepage(folder, &profile)?;
                }
            } else {
                // A move is not an installation. Only relocate the bundled URL.
                let prefs = match fs::read_to_string(profile.join("prefs.js")) {
                    Ok(value) => value,
                    // Gecko can regenerate missing prefs. Never seed a moved profile.
                    Err(error) if error.kind() == io::ErrorKind::NotFound => String::new(),
                    Err(error) => return Err(error),
                };
                let setting = |url: String| format!("user_pref(\"browser.startup.homepage\", \"{url}\");");
                let old = setting(homepage_url(std::path::Path::new(previous)));
                // Only rewrite the matching preference line, never a commented copy.
                let mut offset = 0;
                for line in prefs.split_inclusive('\n') {
                    if line.trim_end_matches(['\r', '\n']) == old {
                        // Avoid reallocating the file when the new path is longer.
                        write_prefs(&profile, &[
                            &prefs[..offset],
                            &setting(homepage_url(folder)),
                            &prefs[offset + old.len()..],
                        ])?;
                        break;
                    }
                    offset += line.len();
                }
            }
            replace_profile_file(&profile, "firerust-home.txt", &[&location])?;
        }
    }
    if installed && arguments.len() == 1 && arguments[0] == "--initialize-homepage" {
        return seed_homepage(folder, &profile, INSTALLED_HOME).map(|()| 0);
    }
    let desktop = (installed || portable) && arguments.is_empty();
    // The installed desktop shortcut returns immediately. Let Mozilla's
    // launcher exit too; CLI invocations still need the browser exit status.
    let mut command = Command::new(browser);
    if !installed || !desktop {
        command.arg("-wait-for-browser");
    }
    let mut child = command
        .current_dir(runtime)
        .arg("-no-remote")
        .arg("-profile")
        .arg(profile)
        .args(arguments)
        .spawn()?;
    // Desktop shortcuts need no resident launcher. Command-line tests need the exit code.
    if desktop {
        return Ok(0);
    }
    let status = child.wait()?;
    Ok(status.code().unwrap_or(1))
}

#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(
        window: *mut std::ffi::c_void,
        text: *const u16,
        title: *const u16,
        flags: u32,
    ) -> i32;
}

fn main() {
    let arguments: Vec<OsString> = env::args_os().skip(1).collect();
    match launch(&arguments) {
        Ok(code) => process::exit(code),
        Err(error) => {
            let message = format!("Could not launch FireRust.\n\n{error}");
            let unattended = arguments.iter().any(|argument| {
                matches!(
                    argument.to_str(),
                    Some("--initialize-homepage" | "-headless" | "--headless" | "-screenshot" | "--screenshot")
                )
            });
            if unattended {
                let _ = writeln!(io::stderr().lock(), "{message}");
                process::exit(1);
            }

            let text: Vec<u16> = message.encode_utf16().chain([0]).collect();
            let title: Vec<u16> = "FireRust".encode_utf16().chain([0]).collect();
            // Both UTF-16 strings are NUL-terminated and live through the call.
            unsafe { MessageBoxW(std::ptr::null_mut(), text.as_ptr(), title.as_ptr(), 0x10) };
            process::exit(1);
        }
    }
}


// Compare whole preference lines so comments and embedded examples survive.
// Keep the original allocation when no migration is needed.
fn replace_setting(prefs: &mut String, old: &str, new: &str) -> bool {
    let mut offset = 0;
    for line in prefs.split_inclusive('\n') {
        if line.trim() == old {
            let start = offset + line.len() - line.trim_start().len();
            prefs.replace_range(start..start + old.len(), new);
            return true;
        }
        offset += line.len();
    }
    false
}

#[test]
fn preserves_examples_and_windows_line_endings() {
    let mut data = String::from("// old\r\né\r\n\told  \r\n");
    assert!(replace_setting(&mut data, "old", "longer"));
    assert_eq!(data, "// old\r\né\r\n\tlonger  \r\n");
    assert!(!replace_setting(&mut data, "old", "ignored"));
}

#[test]
fn handles_final_line_without_newline() {
    let mut data = String::from("older\nold");
    assert!(replace_setting(&mut data, "old", "x"));
    assert_eq!(data, "older\nx");
}

// A Windows folder path fits comfortably in 128 KiB of UTF-8.
// Read one extra byte to distinguish overflow without trusting file metadata.
fn read_location(path: &std::path::Path) -> io::Result<String> {
    use std::io::Read;
    const LIMIT: usize = 128 * 1024;
    let mut location = String::with_capacity(256);
    fs::File::open(path)?.take((LIMIT + 1) as u64).read_to_string(&mut location)?;
    if location.len() > LIMIT || location.contains('\0') {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "Invalid portable location"));
    }
    Ok(location)
}

#[test]
fn location_boundaries() {
    let path = env::temp_dir().join(format!("firerust-marker-{}", process::id()));
    for size in [511, 512, 513, 131072, 131073] {
        let value = "a".repeat(size);
        fs::write(&path, &value).unwrap();
        let result = read_location(&path);
        if size > 131072 {
            assert_eq!(result.unwrap_err().kind(), io::ErrorKind::InvalidData);
        } else {
            let location = result.unwrap();
            assert_eq!(location, value);
        }
    }
    let split = format!("{}日", "x".repeat(511));
    fs::write(&path, &split).unwrap();
    assert_eq!(read_location(&path).unwrap(), split);
    fs::remove_file(path).unwrap();
}


#[test]
fn installed_homepage_migration_preserves_utf8_bom() {
    let folder = env::temp_dir().join(format!("firerust-installed-bom-{}", process::id()));
    fs::create_dir(&folder).unwrap();
    let profile = folder.join("installed-profile");
    fs::create_dir(&profile).unwrap();
    let prefs = profile.join("prefs.js");
    assert_eq!(
        seed_homepage(&folder, &profile, INSTALLED_HOME).unwrap_err().kind(),
        io::ErrorKind::NotFound
    );
    assert!(!prefs.exists());
    let required = concat!(
        "\r\nuser_pref(\"browser.tabs.min_inactive_duration_before_unload\", 60000);\r\n",
        "user_pref(\"image.mem.surfacecache.min_expiration_ms\", 10000);\r\n",
        "user_pref(\"image.mem.surfacecache.size_factor\", 8);\r\n",
        "user_pref(\"javascript.options.compact_on_user_inactive_delay\", 15000);\r\n",
        "user_pref(\"browser.newtabpage.enabled\", false);\r\n",
    );
    let custom = format!("\u{feff}user_pref(\"browser.startup.homepage\", \"about:robots\");{required}");
    fs::write(&prefs, &custom).unwrap();
    seed_homepage(&folder, &profile, INSTALLED_HOME).unwrap();
    assert_eq!(fs::read_to_string(&prefs).unwrap(), custom);
    let blank = format!("\u{feff}user_pref(\"browser.startup.homepage\", \"about:blank\");{required}");
    fs::write(&prefs, &blank).unwrap();
    seed_homepage(&folder, &profile, INSTALLED_HOME).unwrap();
    let expected = format!("\u{feff}user_pref(\"browser.startup.homepage\", \"about:newtab\");{required}");
    assert_eq!(fs::read_to_string(&prefs).unwrap(), expected);
    seed_homepage(&folder, &profile, INSTALLED_HOME).unwrap();
    assert_eq!(fs::read_to_string(&prefs).unwrap(), expected);
    fs::remove_dir_all(folder).unwrap();
}

#[test]
fn installed_profile_rejects_embedded_nuls() {
    let folder = env::temp_dir().join(format!("firerust-installed-nul-{}", process::id()));
    let profile = folder.join("installed-profile");
    fs::create_dir_all(&profile).unwrap();
    let prefs = profile.join("prefs.js");
    let text = "user_pref(\"browser.startup.homepage\", \"about:robots\");\r\n";
    let utf16: Vec<u8> = text.encode_utf16().flat_map(u16::to_le_bytes).collect();
    for bytes in [utf16, format!("{text}\0trailing").into_bytes()] {
        fs::write(&prefs, &bytes).unwrap();
        let err = seed_homepage(&folder, &profile, INSTALLED_HOME).unwrap_err();
        assert_eq!(err.kind(), io::ErrorKind::InvalidData);
        assert_eq!(fs::read(&prefs).unwrap(), bytes);
        assert_eq!(fs::read_dir(&profile).unwrap().count(), 1);
    }
    fs::remove_dir_all(folder).unwrap();
}

#[cfg(installed_only)]
#[test]
fn installed_profile_directory_reuse() {
    let root = env::temp_dir().join(format!("firerust-profile-{}-é", process::id()));
    let path = root.join("FireRust").join("profile");
    fs::create_dir(&root).unwrap();
    ensure_profile(&path).unwrap();
    let file = path.join("prefs.js");
    fs::write(&file, b"keep").unwrap();
    ensure_profile(&path).unwrap();
    assert_eq!(fs::read(&file).unwrap(), b"keep");
    assert!(ensure_profile(&file).is_err());
    assert!(ensure_profile(&file.join("child")).is_err());
    assert_eq!(fs::read(&file).unwrap(), b"keep");
    fs::remove_dir_all(root).unwrap();
}
