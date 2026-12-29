[Setup]
AppId=PCBStudioMD06DD057C
AppName=PCB Studio
AppVersion=0.3.0
DefaultDirName={localappdata}\Programs\PCB Studio
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=no
OutputDir=..\out
#ifdef UpdateOnly
OutputBaseFilename=PCB-Studio-Update-x64
#else
OutputBaseFilename=PCB-Studio-Setup-x64
#endif
SetupIconFile=studio.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\PCB-Studio.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
[Files]
#ifdef UpdateOnly
Source: "..\bundle\*"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\bundle\ui\*"; DestDir: "{app}\ui"; Flags: recursesubdirs ignoreversion
Source: "..\bundle\Notices\*"; DestDir: "{app}\Notices"; Flags: recursesubdirs ignoreversion
Source: "..\bundle\cad\share\kicad\3dmodels\*"; DestDir: "{app}\cad\share\kicad\3dmodels"; Flags: recursesubdirs onlyifdoesntexist
Source: "..\bundle\worker\*.py"; DestDir: "{app}\worker"; Flags: ignoreversion
#else
Source: "..\bundle\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
#endif
[Icons]
Name: "{autoprograms}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
Name: "{autodesktop}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
[Run]
Filename: "{app}\PCB-Studio.exe"; Description: "Start PCB Studio"; Flags: nowait postinstall skipifsilent

#ifdef UpdateOnly
[Code]
function MatchesFile(Name, Digest: String): Boolean;
var Target: String;
begin
  Target := ExpandConstant('{app}\') + Name;
  Result := FileExists(Target);
  if Result then Result := CompareText(GetSHA256OfFile(Target), Digest) = 0;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var Version: String;
begin
  Result := 'Use the full installer. An installed PCB Studio 0.2.0 or 0.3.0 with matching engines is required.';
  if not FileExists(ExpandConstant('{app}\unins000.exe')) then exit;
  if not GetVersionNumbersString(ExpandConstant('{app}\PCB-Studio.exe'), Version) then exit;
  if (Version <> '0.2.0.0') and (Version <> '0.3.0.0') then exit;
  if not FileExists(ExpandConstant('{app}\worker\libraries.sqlite')) then exit;
  if not MatchesFile('cad\bin\kicad-cli.exe', '{#CadHash}') then exit;
  if not MatchesFile('cad\bin\python.exe', '{#PyHash}') then exit;
  if not MatchesFile('router\freerouting-cli.exe', '{#RouteHash}') then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\kicad.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\eeschema.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\pcbnew.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\gerbview.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\pcb_calculator.exe')) then exit;
  Result := '';
end;
#endif
