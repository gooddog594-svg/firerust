$ErrorActionPreference = 'Stop'
$stage = (Get-Location).ProviderPath
$target = Join-Path $env:LOCALAPPDATA 'FireRust Preview'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'FireRust Preview.lnk'
if ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $shortcut)) {
    throw 'FireRust Preview already exists. Setup stopped to protect your profile.'
}

Write-Host 'Downloading the Windows x64 runtime from Mozilla...'
$installer = Join-Path $stage 'MozillaSetup.exe'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Invoke-WebRequest -UseBasicParsing -Uri 'https://download.mozilla.org/?product=firefox-latest&os=win64&lang=en-GB' -OutFile $installer
$signature = Get-AuthenticodeSignature -LiteralPath $installer
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne 'Mozilla Corporation') {
    throw 'Could not verify the Mozilla Corporation signature.'
}
Write-Host 'Extracting verified browser files...'
$extracted = Join-Path $stage 'extracted'
$process = Start-Process -FilePath $installer -ArgumentList ('/ExtractDir="{0}"' -f $extracted) -Wait -PassThru -WindowStyle Hidden
if ($process.ExitCode -ne 0) { throw "Extraction failed with code $($process.ExitCode)." }
$core = Join-Path $extracted 'core'
if (!(Test-Path -LiteralPath $core)) { $core = $extracted }
foreach ($file in 'firefox.exe','xul.dll','mozglue.dll','nss3.dll','browser/omni.ja','omni.ja','application.ini') {
    if (!(Test-Path -LiteralPath (Join-Path $core $file) -PathType Leaf)) { throw "Missing $file." }
}
Copy-Item -LiteralPath (Join-Path $stage 'gecko-portable.exe') -Destination $core
$profile = New-Item -ItemType Directory -Path (Join-Path $core 'profile')
$defaults = Get-Content -LiteralPath (Join-Path $stage 'browser-defaults.js') -Raw
$prefs = $defaults -replace '(?m)^pref\(', 'user_pref('
[IO.File]::WriteAllText((Join-Path $profile.FullName 'prefs.js'), $prefs)
$link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $stage 'FireRust Preview.lnk'))
$link.TargetPath = Join-Path $target 'gecko-portable.exe'
$link.WorkingDirectory = $target
$link.IconLocation = (Join-Path $target 'firefox.exe') + ',0'
$link.Save()
[IO.Directory]::Move($core, $target)
try {
    [IO.File]::Move($link.FullName, $shortcut)
} catch {
    [IO.Directory]::Move($target, $core)
    throw
}
