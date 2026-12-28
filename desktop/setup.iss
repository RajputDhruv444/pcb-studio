[Setup]
AppId=PCBStudioMD06DD057C
AppName=PCB Studio
AppVersion=0.2.0
DefaultDirName={localappdata}\Programs\PCB Studio
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=no
OutputDir=..\out
OutputBaseFilename=PCB-Studio-Setup-x64
SetupIconFile=studio.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\PCB-Studio.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "..\bundle\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{autoprograms}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
Name: "{autodesktop}\PCB Studio"; Filename: "{app}\PCB-Studio.exe"
[Run]
Filename: "{app}\PCB-Studio.exe"; Description: "Start PCB Studio"; Flags: nowait postinstall skipifsilent
