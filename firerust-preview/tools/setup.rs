use std::{env, fs, io, process::Command};

fn install() -> io::Result<()> {
    let root =
        env::var_os("LOCALAPPDATA").ok_or_else(|| io::Error::other("Missing LOCALAPPDATA"))?;
    let staging =
        std::path::PathBuf::from(root).join(format!("FireRust-setup-{}", std::process::id()));
    fs::create_dir(&staging)?;
    let result = (|| {
        fs::write(
            staging.join("gecko-portable.exe"),
            include_bytes!("../gecko-portable.exe"),
        )?;
        fs::write(
            staging.join("browser-defaults.js"),
            include_bytes!("../browser-defaults.js"),
        )?;
        let windows =
            env::var_os("SystemRoot").ok_or_else(|| io::Error::other("Missing SystemRoot"))?;
        let shell = std::path::PathBuf::from(windows)
            .join(r"System32\WindowsPowerShell\v1.0\powershell.exe");
        let status = Command::new(shell)
            .current_dir(&staging)
            .args([
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                include_str!("setup.ps1"),
            ])
            .status()?;
        if !status.success() {
            return Err(io::Error::other("Setup failed. See the message above."));
        }
        Ok(())
    })();
    if let Err(error) = fs::remove_dir_all(&staging) {
        eprintln!("Could not clear {}: {error}", staging.display());
    }
    result
}

fn main() -> io::Result<()> {
    println!("FireRust Preview | Windows x64");
    println!(
        "Download Firefox from Mozilla and install a separate browser and profile in LocalAppData."
    );
    println!("A FireRust Preview shortcut will appear in Start. Press Enter to install or close to cancel.");
    if io::stdin().read_line(&mut String::new())? == 0 {
        return Ok(());
    }
    if let Err(error) = install() {
        eprintln!("{error} Press Enter to close.");
        let _ = io::stdin().read_line(&mut String::new());
        std::process::exit(1);
    }
    println!("Installed. Open FireRust Preview from Start. Press Enter to close.");
    io::stdin().read_line(&mut String::new())?;
    Ok(())
}
