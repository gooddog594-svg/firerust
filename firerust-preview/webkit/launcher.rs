#![windows_subsystem = "windows"]

use std::{env, io, process::Command};

fn destination(input: &str) -> String {
    let input = input.trim();
    if input.is_empty() {
        return "https://www.google.com/".into();
    }
    if input.starts_with("https://") || input.starts_with("http://") {
        return input.into();
    }
    let mut url = String::from("https://www.google.com/search?q=");
    for byte in input.bytes() {
        if byte.is_ascii_alphanumeric() {
            url.push(byte as char);
        } else {
            use std::fmt::Write;
            write!(url, "%{byte:02X}").unwrap();
        }
    }
    url
}

fn start() -> io::Result<()> {
    let executable = env::current_exe()?;
    let runtime = executable.parent().unwrap().join("runtime");
    let input = env::args().skip(1).collect::<Vec<_>>().join(" ");
    Command::new(runtime.join("Playwright.exe"))
        .current_dir(runtime)
        .arg(destination(&input))
        .spawn()?;
    Ok(())
}

#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(window: usize, message: *const u16, title: *const u16, flags: u32) -> i32;
}

fn main() {
    if let Err(error) = start() {
        let message: Vec<_> = format!("WebKit could not start.\n{error}\0").encode_utf16().collect();
        let title: Vec<_> = "FireRust WebKit\0".encode_utf16().collect();
        unsafe { MessageBoxW(0, message.as_ptr(), title.as_ptr(), 16) };
        std::process::exit(1);
    }
}

