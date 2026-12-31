#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
source scripts/activate
for exe in node npm kicad-cli curl sha256sum /usr/bin/python3; do
 command -v "$exe" || { echo "Install $exe per WINDOWS.md"; exit 1; }
done
mkdir -p "$PCB_HOME"/{bin,state,data,cache,config/kicad/9.0}
test "$(uname -m)" = x86_64
test "$(kicad-cli version)" = 9.0.2 || { echo "Use Debian 13 KiCad 9.0.2"; exit 1; }
node -e 'if(+process.versions.node.split(".")[0]<22)throw Error("Install Node 24 LTS")'
/usr/bin/python3 -c 'import pcbnew;print(pcbnew.GetBuildVersion())'
test -d /usr/share/kicad/footprints/TestPoint.pretty
cp -n /usr/share/kicad/template/fp-lib-table "$XDG_CONFIG_HOME/kicad/9.0/"
cp -n /usr/share/kicad/template/sym-lib-table "$XDG_CONFIG_HOME/kicad/9.0/"
sed -i -E 's/("check_for_(kicad_)?updates": )true/\1false/g' "$XDG_CONFIG_HOME/kicad/9.0/kicad.json"
(
cd "$PCB_HOME"
if [ ! -f fr.tgz ]; then
 curl -fsSL --retry 2 https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-cli-2.6.0-linux-x64.tar.gz -o fr.part
 mv fr.part fr.tgz
fi
echo 'dafccebde17577c6752e755eaba40504a6b37df03842b57be8b1bc9d17132445  fr.tgz' | sha256sum -c -
tar xzf fr.tgz freerouting-cli
)
install -m755 scripts/freerouting "$PCB_HOME/bin/"
freerouting -h >"$PCB_HOME/help.log" 2>&1
grep 'Freerouting CLI v2.6.0' "$PCB_HOME/help.log"
sed -i -e 's/"allow_telemetry": true/"allow_telemetry": false/' -e 's/"allow_contact": true/"allow_contact": false/' -e 's/"disable_analytics": false/"disable_analytics": true/' "$XDG_CONFIG_HOME/freerouting/freerouting.json"
grep -q '"disable_analytics": true' "$XDG_CONFIG_HOME/freerouting/freerouting.json"
if command -v uv >/dev/null; then
 uv venv --allow-existing --system-site-packages --python /usr/bin/python3 .venv
 uv pip install -r requirements.txt
else
 /usr/bin/python3 -m venv --system-site-packages .venv
 .venv/bin/python -m pip install -r requirements.txt
fi
.venv/bin/python catalog.py
npm ci
npm run build
