$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
function Invoke-Checked($exe,$options,$seconds=120) {
 $proc=Start-Process $exe -ArgumentList $options -PassThru
 if(!$proc.WaitForExit($seconds*1000)){ $proc.Kill($true);throw "Timeout $exe" }
 if($proc.ExitCode){throw "$exe failed ($($proc.ExitCode))"}
}
function Test-Window($exe){
 $original=$env:Path
 try {
  $env:Path="$env:SystemRoot\System32;$env:SystemRoot"
  Invoke-Checked $exe '--verify'
 } finally {$env:Path=$original}
}
if ($env:STUDIO_TEST_LAUNCH -eq '1') {
 Test-Window "$pwd\bundle\PCB-Studio.exe"
 return
}
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /Qp desktop/setup.iss
$cad=(Get-FileHash bundle/cad/bin/kicad-cli.exe).Hash
$py=(Get-FileHash bundle/cad/bin/python.exe).Hash
$route=(Get-FileHash bundle/router/freerouting-cli.exe).Hash
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /Qp /DUpdateOnly "/DCadHash=$cad" "/DPyHash=$py" "/DRouteHash=$route" desktop/setup.iss
7z a -tzip -mx=3 out/PCB-Studio-Portable-x64.zip .\bundle\* -bso0
7z x out/PCB-Studio-Portable-x64.zip -oportable -bso0
Test-Window "$pwd\portable\PCB-Studio.exe"
$dir="$pwd\Installed"
$update="$pwd\out\PCB-Studio-Update-x64.exe"
$bad=Start-Process $update -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=$dir" -PassThru -Wait
if(!$bad.ExitCode -or (Test-Path "$dir\PCB-Studio.exe")){throw "Update accepted missing installation"}
git archive --format zip -o previous.zip fb0e074cd434fda88cb26fde2245b39a74170c12
Expand-Archive previous.zip -DestinationPath previous
Push-Location previous
try {
 Move-Item ../bundle/cad,../bundle/router .
 ./desktop/build.ps1
 & "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /Qp desktop/setup.iss
 Move-Item bundle/cad,bundle/router ../bundle
} finally {Pop-Location}
Invoke-Checked "$pwd\previous\out\PCB-Studio-Setup-x64.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=$dir" 300
if((Get-Item "$dir/PCB-Studio.exe").VersionInfo.FileVersion -notlike '0.2.0*'){throw "Missing old host"}
Test-Window "$dir\PCB-Studio.exe"
$profile="$env:LOCALAPPDATA\PCB Studio\Profile"
New-Item -ItemType Directory -Force "$profile\Nested" | Out-Null
Set-Content "$profile\Nested\probe.txt" 'retained'
$env:STUDIO_EXPECT_RECOVERY="1"
foreach($iteration in 1,2){
 if($iteration -eq 1){
   Invoke-Checked "$pwd\out\PCB-Studio-Setup-x64.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=$pwd\migration.log" 300
   if(!(Select-String -Path migration.log -SimpleMatch "Detected PCB Studio 0.2.0.0 at $dir")){throw "Version detection failed"}
   if((Get-FileHash "$dir/PCB-Studio.dll").Hash -ne (Get-FileHash bundle/PCB-Studio.dll).Hash){throw "Previous location missed"}
   if((Get-Content "$profile\Nested\probe.txt") -ne 'retained'){throw "Profile lost"}
   if((Get-Content "$env:LOCALAPPDATA\PCB Studio backups\*\Profile\Nested\probe.txt") -ne 'retained'){throw "Backup failed"}
 } else {
   $index=(Get-FileHash "$dir/worker/libraries.sqlite").Hash
   Invoke-Checked $update "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=$dir" 300
   $env:STUDIO_EXPECT_RECOVERY="1"
   foreach($file in 'PCB-Studio.exe','PCB-Studio.dll','ui/index.html','worker/engine.py','worker/sheet.py'){
     if((Get-FileHash "$dir/$file").Hash -ne (Get-FileHash "bundle/$file").Hash){throw "Update mismatch $file"}
   }
   if((Get-FileHash "$dir/worker/libraries.sqlite").Hash -ne $index){throw "Library changed"}
 }
 $shortcut=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'PCB Studio.lnk'
 $target=(New-Object -ComObject WScript.Shell).CreateShortcut($shortcut).TargetPath
 if($target -ne "$dir\PCB-Studio.exe"){throw "Invalid shortcut $target"}
 $start=Join-Path ([Environment]::GetFolderPath('Programs')) 'PCB Studio.lnk'
 if((New-Object -ComObject WScript.Shell).CreateShortcut($start).TargetPath -ne $target){throw "Invalid Start shortcut"}
 Test-Window $target
}
Invoke-Checked "$dir\unins000.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
if(Test-Path "$dir\PCB-Studio.exe"){throw 'Uninstall failed'}
git archive --format zip -o out/PCB-Studio-source.zip HEAD
Copy-Item THIRD_PARTY.md out
Get-ChildItem out -File | ForEach-Object {"$((Get-FileHash $_).Hash)  $($_.Name)"} | Set-Content out/SHA256SUMS.txt -Encoding ascii
foreach($line in Get-Content out/SHA256SUMS.txt){
 if($line -notmatch '^([0-9A-F]{64})  (.+)$'){throw 'Invalid checksum record'}
 $expected=$Matches[1]
 $file=Join-Path 'out' $Matches[2]
 if((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected){throw "Checksum mismatch $file"}
}
