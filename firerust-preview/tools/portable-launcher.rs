#![windows_subsystem = "windows"]

use std::env;
use std::ffi::OsString;
use std::fs;
use std::io::{self, Write};
use std::process::{self, Command};

fn launch(arguments: &[OsString]) -> io::Result<i32> {
    let launcher = env::current_exe()?;
    let folder = launcher
        .parent()
        .ok_or_else(|| io::Error::other("Could not locate the browser folder"))?;
    let installed = launcher
        .file_name()
        .is_some_and(|name| name.eq_ignore_ascii_case("FireRust.exe"));
    let runtime = if installed {
        folder.join("runtime")
    } else {
        folder.to_owned()
    };
    let browser = runtime.join("firefox.exe");
    if !browser.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "Missing Firefox runtime. Reinstall FireRust or extract the entire portable ZIP.",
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
    fs::create_dir_all(&profile).map_err(|error| {
        io::Error::new(
            error.kind(),
            format!(
                "Could not create the profile at {}: {error}",
                profile.display()
            ),
        )
    })?;
    let status = Command::new(browser)
        .current_dir(runtime)
        .arg("-wait-for-browser")
        .arg("-no-remote")
        .arg("-profile")
        .arg(profile)
        .args(arguments)
        .status()?;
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
                    Some("-headless" | "--headless" | "-screenshot" | "--screenshot")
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

