$ErrorActionPreference='Stop'
function Get-Verified($url,$file,$hash) {
  curl.exe --fail --location --silent --show-error --retry 3 $url -o $file
  if ($LASTEXITCODE -or (Get-FileHash $file).Hash -ne $hash) {throw "Download or SHA256 failed for $file"}
}
Get-Verified 'https://github.com/KiCad/kicad-source-mirror/releases/download/9.0.2/kicad-9.0.2-x86_64.exe' 'cad.exe' '9BC40BCD596DAC78ACC46833D65F29495C9D1645E9342E14EBABAC8DAFF97F5B'
Get-Verified 'https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-cli-2.6.0-windows-x64.zip' 'router.zip' '2a93b1521468a2c8f27dadd2ac891b831448968e1ab8d5d3cf390d73b7fec263'
7z x cad.exe -ocad -y '-xr!3dmodels' -bso0
if ($LASTEXITCODE) {throw "KiCad extraction failed"}
Expand-Archive router.zip -DestinationPath router
Get-ChildItem cad
Get-ChildItem -Recurse cad -Include python.exe,pcbnew.py,kicad-cli.exe,_pcbnew.pyd,fp-lib-table,Device.kicad_sym | Select-Object -ExpandProperty FullName
Get-ChildItem -Recurse router | Select-Object -ExpandProperty FullName
& .\cad\bin\python.exe -c "import sys,pcbnew; print(sys.version,sys.path,pcbnew.GetBuildVersion())"
if ($LASTEXITCODE) {throw "KiCad Python unavailable"}
