[Setup]
UsePreviousAppDir=yes
AppMutex=Local\PCBStudio-06dd057c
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
Source: "..\bundle\worker\firmware\uart.c"; DestDir: "{app}\worker\firmware"; Flags: ignoreversion
Source: "..\bundle\worker\pyclipper\*"; DestDir: "{app}\worker\pyclipper"; Flags: ignoreversion recursesubdirs
Source: "..\bundle\worker\pyclipper-1.3.0.post6.dist-info\*"; DestDir: "{app}\worker\pyclipper-1.3.0.post6.dist-info"; Flags: ignoreversion recursesubdirs
#else
Source: "..\bundle\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
#endif
[Icons]
Name: "{autoprograms}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
Name: "{autodesktop}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
[Run]
Filename: "{app}\PCB-Studio.exe"; Description: "Start PCB Studio"; Flags: nowait postinstall skipifsilent

[Code]
function Snapshot(Source, Destination: String): Boolean;
var Item: TFindRec; Src, Dst: String;
begin
  Result := False;
  if not ForceDirectories(Destination) then exit;
  if not FindFirst(Source + '\*', Item) then exit;
  try
    repeat
      if (Item.Name <> '.') and (Item.Name <> '..') then begin
        if (Item.Attributes and $400) <> 0 then exit;
        Src := Source + '\' + Item.Name;
        Dst := Destination + '\' + Item.Name;
        if (Item.Attributes and $10) <> 0 then begin
          if not Snapshot(Src, Dst) then exit;
        end else begin
          if not FileCopy(Src, Dst, True) then exit;
          if GetSHA256OfFile(Src) <> GetSHA256OfFile(Dst) then exit;
        end;
      end;
    until not FindNext(Item);
  finally
    FindClose(Item);
  end;
  Result := True;
end;

#ifdef UpdateOnly
function MatchesFile(Name, Digest: String): Boolean;
var Target: String;
begin
  Target := ExpandConstant('{app}\') + Name;
  Result := FileExists(Target);
  if Result then Result := CompareText(GetSHA256OfFile(Target), Digest) = 0;
end;

#endif
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Version, Home, Backup: String;
begin
  if FileExists(ExpandConstant('{app}\PCB-Studio.exe')) then begin
    Result := 'The existing application version could not be identified. Select a separate installation folder.';
    if not GetVersionNumbersString(ExpandConstant('{app}\PCB-Studio.exe'), Version) then exit;
    Log('Detected PCB Studio ' + Version + ' at ' + ExpandConstant('{app}'));
    Result := 'Unsupported version ' + Version + '. Keep your installation and contact the maintainer before migrating.';
    if (Version <> '0.2.0.0') and (Version <> '0.3.0.0') then exit;
  end;
#ifdef UpdateOnly
  Result := 'Use the full installer. An installed PCB Studio 0.2.0 or 0.3.0 with matching engines is required.';
  if Version = '' then exit;
  if not FileExists(ExpandConstant('{app}\unins000.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\worker\libraries.sqlite')) then exit;
  if not MatchesFile('cad\bin\kicad-cli.exe', '{#CadHash}') then exit;
  if not MatchesFile('cad\bin\python.exe', '{#PyHash}') then exit;
  if not MatchesFile('router\freerouting-cli.exe', '{#RouteHash}') then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\kicad.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\eeschema.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\pcbnew.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\gerbview.exe')) then exit;
  if not FileExists(ExpandConstant('{app}\cad\bin\pcb_calculator.exe')) then exit;
#endif
  Result := 'Close PCB Studio and try again.';
  if CheckForMutexes('Local\PCBStudio-06dd057c') then exit;
  Home := ExpandConstant('{localappdata}\PCB Studio\');
  Backup := ExpandConstant('{localappdata}\PCB Studio backups\') + GetDateTimeString('yyyymmdd-hhnnss', '-', '-') + '\';
  Result := 'Cannot verify the user backup. Close all editors and check disk space and permissions. ' + Backup;
  if DirExists(Backup) then exit;
  if DirExists(Home+'Profile') then
    if not Snapshot(Home+'Profile', Backup+'Profile') then exit;
  if DirExists(Home+'KiCad') then
    if not Snapshot(Home+'KiCad', Backup+'KiCad') then exit;
  if DirExists(Home+'Professional') then
    if not Snapshot(Home+'Professional', Backup+'Professional') then exit;
  Result := '';
end;
