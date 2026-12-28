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
7z a -tzip -mx=3 out/PCB-Studio-Portable-x64.zip .\bundle\* -bso0
7z x out/PCB-Studio-Portable-x64.zip -oportable -bso0
Test-Window "$pwd\portable\PCB-Studio.exe"
$dir="$pwd\Installed"
foreach($iteration in 1,2){
 Invoke-Checked "$pwd\out\PCB-Studio-Setup-x64.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=$dir" 300
 $shortcut=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'PCB Studio.lnk'
 $target=(New-Object -ComObject WScript.Shell).CreateShortcut($shortcut).TargetPath
 if($target -ne "$dir\PCB-Studio.exe"){throw "Invalid shortcut $target"}
 Test-Window $target
}
Invoke-Checked "$dir\unins000.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
if(Test-Path "$dir\PCB-Studio.exe"){throw 'Uninstall failed'}
git archive --format zip -o out/PCB-Studio-source.zip HEAD
Copy-Item THIRD_PARTY.md out
Get-ChildItem out -File | ForEach-Object {"$((Get-FileHash $_).Hash)  $($_.Name)"} | Set-Content out/SHA256SUMS.txt -Encoding ascii
