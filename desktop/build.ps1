$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$root=$PWD.Path
$bundle="$root\bundle"
New-Item -ItemType Directory -Path out,bundle,bundle/worker | Out-Null
dotnet publish desktop/Studio.csproj -c Release -r win-x64 --self-contained true -o bundle -p:DebugType=None
npm ci --no-audit --no-fund
npm run build
Move-Item dist bundle/ui
New-Item -ItemType Directory bundle/ui/examples | Out-Null
Copy-Item examples/*.kicad_pcb bundle/ui/examples
Copy-Item *.py bundle/worker
New-Item -ItemType Directory bundle/worker/firmware | Out-Null
Copy-Item firmware/uart.c bundle/worker/firmware
Copy-Item LICENSE,THIRD_PARTY.md,WINDOWS.md bundle
Move-Item cad,router bundle
$env:KICAD9_DATA="$bundle\cad\share\kicad"
$env:PCB_HOME="$bundle\worker"
$env:FREEROUTING__USER_DATA_PATH="$root\router-settings"
$py="$bundle\cad\bin\python.exe"
$ver=(& $py -c 'import sys; print("%d.%d"%sys.version_info[:2])').Trim()
Write-Output "::notice::KiCad Python $ver"
python -m pip install --disable-pip-version-check --python-version $ver --only-binary=:all: --target bundle/worker reportlab==4.4.1 pypdf==7.4.2 pyclipper==1.3.0.post6
& $py -X utf8 bundle/worker/catalog.py

$models="$bundle/cad/share/kicad/3dmodels"
New-Item -ItemType Directory -Force $models | Out-Null
Copy-Item models/* $models -Recurse -Force
foreach($line in Get-Content models/SHA256SUMS.txt){
 if($line -notmatch '^([0-9a-f]{64})  (.+)$'){throw 'Invalid model manifest'}
 $expected=$Matches[1]
 $file=Join-Path $models $Matches[2]
 if((Get-FileHash -LiteralPath $file).Hash -ne $expected){throw "Model mismatch $file"}
}
