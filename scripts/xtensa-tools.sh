#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/activate
test "$(uname -m)" = x86_64
mkdir -p "$PCB_HOME/xtensa"
cd "$PCB_HOME/xtensa"
install_archive() {
  local file=$1 digest=$2 url=$3
  if ! echo "$digest  $file" | sha256sum -c --status; then
    curl -fsSL --retry 3 "$url" -o "$file.part"
    echo "$digest  $file.part" | sha256sum -c -
    mv "$file.part" "$file"
  fi
  tar xf "$file"
}
install_archive qemu.txz fbc3bffa9fa71192847969a627a584aabe2e86d85bed4902a096ff06c2b8a815 https://github.com/espressif/qemu/releases/download/esp-develop-9.2.2-20261109/qemu-xtensa-softmmu-esp_develop_9.2.2_20261109-x86_64-linux-gnu.tar.xz
install_archive gcc.txz 085098d02d56c7b2c8942ccb3c934b610adb57aa5b687e3fc1fc4e26b8f2fe40 https://github.com/espressif/crosstool-NG/releases/download/esp-16.2.0_20261109/xtensa-esp-elf-16.2.0_20261109-x86_64-linux-gnu.tar.xz
qemu/bin/qemu-system-xtensa -machine help | grep esp32
xtensa-esp-elf/bin/xtensa-esp32-elf-gcc --version
