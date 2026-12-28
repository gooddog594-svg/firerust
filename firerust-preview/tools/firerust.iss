[Setup]
AppId=FireRust.Desktop
AppName=FireRust
#ifdef ExtraCacheDefaults
AppVersion=0.18.8
#else
AppVersion=0.18.7
#endif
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

[Tasks]
Name: "memorysaver"; Description: "Use less memory for image-heavy tabs (5 MiB cache; may use more CPU)"; Flags: unchecked checkablealone
#ifdef ExtraCacheDefaults
Name: "memorysaver\extra"; Description: "Use a 2.5 MiB cache (may use more CPU and reload more slowly)"; Flags: unchecked dontinheritcheck
#endif

[Files]
Source: "policies.json"; DestDir: "{app}\runtime\distribution"; Flags: ignoreversion
Source: "menu.css"; Flags: dontcopy
Source: "settings.css"; Flags: dontcopy
Source: "userContent.css"; Flags: dontcopy
Source: "previous-tab.css"; Flags: dontcopy
Source: "previous-v2-tab.css"; Flags: dontcopy
Source: "home.html"; DestDir: "{app}\home"; Flags: ignoreversion
Source: "firefox.png"; DestDir: "{app}\home"; Flags: ignoreversion
Source: "userChrome.css"; DestDir: "{localappdata}\FireRust\profile\chrome"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "FireRust.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "core\*"; DestDir: "{app}\runtime"; Excludes: "onnxruntime.dll,mozinference.dll"; Flags: recursesubdirs ignoreversion createallsubdirs
Source: "standard-defaults.js"; DestDir: "{app}\runtime\defaults\pref"; DestName: "firerust.js"; Flags: ignoreversion; Tasks: not memorysaver
#ifdef ExtraCacheDefaults
Source: "browser-defaults.js"; DestDir: "{app}\runtime\defaults\pref"; DestName: "firerust.js"; Flags: ignoreversion; Tasks: memorysaver and not memorysaver\extra
Source: "aggressive-defaults.js"; DestDir: "{app}\runtime\defaults\pref"; DestName: "firerust.js"; Flags: ignoreversion; Tasks: memorysaver\extra
#else
Source: "browser-defaults.js"; DestDir: "{app}\runtime\defaults\pref"; DestName: "firerust.js"; Flags: ignoreversion; Tasks: memorysaver
#endif
#ifdef PreparedProfile
Source: "installed-prefs.js"; DestName: "prefs.js"; DestDir: "{localappdata}\FireRust\profile"; Flags: onlyifdoesntexist uninsneveruninstall
#else
Source: "prefs.js"; DestDir: "{localappdata}\FireRust\profile"; Flags: onlyifdoesntexist uninsneveruninstall
#endif

[InstallDelete]
Type: files; Name: "{app}\runtime\onnxruntime.dll"
Type: files; Name: "{app}\runtime\mozinference.dll"

[Icons]
Name: "{userprograms}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"
Name: "{userdesktop}\FireRust"; Filename: "{app}\FireRust.exe"; AppUserModelID: "FireRust.Desktop"

[Run]
Filename: "{app}\FireRust.exe"; Description: "Open FireRust"; Flags: postinstall nowait skipifsilent

[Code]
#ifndef PreparedProfile
var
  SeedProfile: Boolean;
#endif

function UpgradeTabRules(const Stylesheet, SourceName: String;
                         const Existing, Rules: AnsiString): Boolean;
var
  Previous, Updated: AnsiString;
  Offset: Integer;
begin
  Result := False;
  ExtractTemporaryFile(SourceName);
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + SourceName, Previous) then
    RaiseException('Could not read the old tab style.');
  if Length(Previous) = 0 then Exit;
  Offset := Pos(String(Previous), String(Existing));
  if (Offset = 0) or (Copy(Existing, Offset, Length(Previous)) <> Previous) then Exit;
  { Replace only the exact old block. Preserve user rules on either side. }
  Updated := Copy(Existing, 1, Offset - 1) + Rules +
    Copy(Existing, Offset + Length(Previous), Length(Existing));
  if not SaveStringToFile(Stylesheet, Updated, False) then
    RaiseException('Could not upgrade the tab style.');
  Result := True;
end;

procedure AppendStyles(Target, SourceName, Marker: String);
var
  Stylesheet: String;
  Existing, Rules: AnsiString;
  HasMarker: Boolean;
begin
  Stylesheet := ExpandConstant('{localappdata}\FireRust\profile\chrome\') + Target;
  if FileExists(Stylesheet) and not LoadStringFromFile(Stylesheet, Existing) then
    RaiseException('Could not read the FireRust toolbar stylesheet.');
  HasMarker := Pos(Marker, String(Existing)) > 0;
  { Existing menu/settings blocks need no extraction. Only gradient versions
    of the generated tab style can match the two historical upgrades. }
  if HasMarker then begin
    if SourceName <> 'userContent.css' then Exit;
    if Pos('linear-gradient(to right,', String(Existing)) = 0 then Exit;
  end;
  ExtractTemporaryFile(SourceName);
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + SourceName, Rules) then
    RaiseException('Could not read the FireRust menu styles.');
  if (SourceName = 'userContent.css') and (Length(Existing) > 0) then begin
    if Pos(String(Rules), String(Existing)) > 0 then Exit;
    if UpgradeTabRules(Stylesheet, 'previous-v2-tab.css', Existing, Rules) then Exit;
    if UpgradeTabRules(Stylesheet, 'previous-tab.css', Existing, Rules) then Exit;
  end;
  if not HasMarker then
    if not SaveStringToFile(Stylesheet, #13#10 + Rules, True) then
      RaiseException('Could not update the FireRust menu styles.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
#ifndef PreparedProfile
var
  Status: Integer;
#endif
begin
#ifndef PreparedProfile
  { Compatibility with builds that supply only an uninitialised prefs.js. }
  if CurStep = ssInstall then
    SeedProfile := not FileExists(ExpandConstant('{localappdata}\FireRust\profile\prefs.js'));
  if (CurStep = ssPostInstall) and SeedProfile then begin
    if not Exec(ExpandConstant('{app}\FireRust.exe'), '--initialize-homepage', '',
                SW_HIDE, ewWaitUntilTerminated, Status) or (Status <> 0) then
      RaiseException('FireRust could not initialise the new profile.');
  end;
#endif
  if CurStep <> ssPostInstall then Exit;
  AppendStyles('userChrome.css', 'menu.css', 'FireRust minimal menus v2');
  AppendStyles('userContent.css', 'userContent.css', 'FireRust blank tab v2');
  AppendStyles('userContent.css', 'settings.css', 'FireRust settings v2');
end;
