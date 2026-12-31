#!/usr/bin/env bash
# Debian 13 amd64, optional local lab dependencies. No root access required.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/activate
test "$(uname -m)" = x86_64
dir=$(mktemp -d)
trap 'rm -f "$dir"/*.deb; rmdir "$dir"' EXIT
mkdir -p "$PCB_HOME/toolchains"
while read -r digest path; do
  file="$dir/${path##*/}"
  curl -fsSL --retry 3 "https://deb.debian.org/debian/pool/main/$path" -o "$file"
  echo "$digest  $file" | sha256sum -c -
  dpkg-deb -x "$file" "$PCB_HOME/toolchains"
done <<'PACKAGES'
febe027d2d3f5a7e570844d55758339ab5490acc09f404f214a8719d89d07056 i/iverilog/iverilog_12.0-2+b1_amd64.deb
7a5574cd3dad522d72de1304c4e9c15b730b217a7d6a5182c2d7e296ba6b528f a/avr-libc/avr-libc_2.2.1-1_all.deb
d1b81c9a828371037a22a6daa75d1c88ac22941df2f9d729b2305b57cc940854 b/binutils-avr/binutils-avr_2.43.50.20250108-1_amd64.deb
e1c9985199b9329bcb3efd7a720e9f0b82b8705e80efc883945e0f4be6a915fd g/gcc-avr/gcc-avr_14.2.0-2_amd64.deb
c950e58a1f554546a91602e5124eb05019a92040e57b0aaa43cf33b032ee9c40 y/yosys/yosys_0.52-2_amd64.deb
PACKAGES
"$PCB_HOME/toolchains/usr/bin/avr-gcc" --version
"$PCB_HOME/toolchains/usr/bin/yosys" -V
