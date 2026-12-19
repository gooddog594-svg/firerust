[Setup]
AppId=FireRust.Desktop
AppName=FireRust
AppVersion=0.18.3
DefaultDirName={localappdata}\Programs\FireRust
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=FireRust-Setup-x64
OutputDir=output
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Files]
Source: "policies.json"; DestDir: "{app}\runtime\distribution"; Flags: ignoreversion
Source: "menu.css"; Flags: dontcopy
Source: "settings.css"; Flags: dontcopy
Source: "userContent.css"; Flags: dontcopy
Source: "previous-tab.css"; Flags: dontcopy
Source: "home.html"; DestDir: "{app}\home"; Flags: ignoreversion
Source: "firefox.png"; DestDir: "{app}\home"; Flags: ignoreversion
Source: "userChrome.css"; DestDir: "{localappdata}\FireRust\profile\chrome"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "FireRust.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "core\*"; DestDir: "{app}\runtime"; Excludes: "onnxruntime.dll,mozinference.dll"; Flags: recursesubdirs ignoreversion createallsubdirs
Source: "browser-defaults.js"; DestDir: "{app}\runtime\defaults\pref"; DestName: "firerust.js"; Flags: ignoreversion
Source: "prefs.js"; DestDir: "{localappdata}\FireRust\profile"; Flags: onlyifdoesntexist uninsneveruninstall

[InstallDelete]
Type: files; Name: "{app}\runtime\onnxruntime.dll"
Type: files; Name: "{app}\runtime\mozinference.dll"

[Icons]
Name: "{userprograms}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"
Name: "{userdesktop}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"

[Run]
Filename: "{app}\FireRust.exe"; Description: "Open FireRust"; Flags: postinstall nowait skipifsilent

[Code]
var
  SeedProfile: Boolean;

procedure AppendStyles(Target, SourceName, Marker: String);
var
  Stylesheet: String;
  Existing, Rules, Previous: AnsiString;
  Offset: Integer;
begin
  Stylesheet := ExpandConstant('{localappdata}\FireRust\profile\chrome\') + Target;
  ExtractTemporaryFile(SourceName);
  if FileExists(Stylesheet) and not LoadStringFromFile(Stylesheet, Existing) then
    RaiseException('Could not read the FireRust toolbar stylesheet.');
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + SourceName, Rules) then
    RaiseException('Could not read the FireRust menu styles.');
  if SourceName = 'userContent.css' then begin
    ExtractTemporaryFile('previous-tab.css');
    if not LoadStringFromFile(ExpandConstant('{tmp}\previous-tab.css'), Previous) then
      RaiseException('Could not read the old tab style.');
    Offset := Pos(String(Previous), String(Existing));
    if (Length(Previous) > 0) and (Offset > 0) and
       (Copy(Existing, Offset, Length(Previous)) = Previous) then begin
      Existing := Copy(Existing, 1, Offset - 1) + Rules +
        Copy(Existing, Offset + Length(Previous), Length(Existing));
      if not SaveStringToFile(Stylesheet, Existing, False) then
        RaiseException('Could not upgrade the tab style.');
      Exit;
    end;
  end;
  if Pos(Marker, String(Existing)) = 0 then
    if not SaveStringToFile(Stylesheet, #13#10 + Rules, True) then
      RaiseException('Could not update the FireRust menu styles.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Status: Integer;
begin
  if CurStep = ssInstall then
    SeedProfile := not FileExists(ExpandConstant('{localappdata}\FireRust\profile\prefs.js'));
  if CurStep <> ssPostInstall then Exit;
  if SeedProfile then begin
    if not Exec(ExpandConstant('{app}\FireRust.exe'), '--initialize-homepage', '',
                SW_HIDE, ewWaitUntilTerminated, Status) or (Status <> 0) then
      RaiseException('FireRust could not initialise the new profile.');
  end;
  AppendStyles('userChrome.css', 'menu.css', 'FireRust minimal menus v2');
  AppendStyles('userContent.css', 'userContent.css', 'FireRust blank tab v2');
  AppendStyles('userContent.css', 'settings.css', 'FireRust settings v2');
end;
