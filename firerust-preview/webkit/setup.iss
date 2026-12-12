[Setup]
AppId=FireRust.WebKitPreview
AppName=FireRust WebKit Preview
AppVersion=0.14.0
DefaultDirName={localappdata}\Programs\FireRustWebKit
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=FireRust-WebKit-Setup-x64
OutputDir=output
Compression=lzma2/fast
SolidCompression=yes
DisableProgramGroupPage=yes

[Files]
Source: "FireRust.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#GetEnv('RUNTIME')}\*"; DestDir: "{app}\runtime"; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}\licenses\playwright"
Source: "NOTICE"; DestDir: "{app}\licenses\playwright"

[Icons]
Name: "{userprograms}\FireRust WebKit Preview"; Filename: "{app}\FireRust.exe"
Name: "{userdesktop}\FireRust WebKit Preview"; Filename: "{app}\FireRust.exe"

[Run]
Filename: "{app}\FireRust.exe"; Description: "Open FireRust WebKit"; Flags: postinstall nowait skipifsilent

