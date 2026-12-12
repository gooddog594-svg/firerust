[Setup]
AppId=FireRust.Desktop
AppName=FireRust
AppVersion=0.2.0
DefaultDirName={localappdata}\Programs\FireRust
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=FireRust-Setup-x64
OutputDir=output
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Files]
Source: "FireRust.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "core\*"; DestDir: "{app}\runtime"; Flags: recursesubdirs ignoreversion createallsubdirs
Source: "prefs.js"; DestDir: "{localappdata}\FireRust\profile"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{userprograms}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"
Name: "{userdesktop}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"

[Run]
Filename: "{app}\FireRust.exe"; Description: "Open FireRust"; Flags: postinstall nowait skipifsilent

