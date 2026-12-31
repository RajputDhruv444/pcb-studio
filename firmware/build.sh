#!/bin/bash
set -eu
cd "$(dirname "$0")"
elf=$(mktemp)
trap 'unlink "$elf"' EXIT
for example in 1 2 3 4 5 6; do
 avr-gcc -Os -mmcu=atmega328p -DEXAMPLE="$example" lab.c -o "$elf"
 avr-objcopy -O ihex -R .eeprom "$elf" "$example.hex"
 sed -i "s/\\r$//" "$example.hex"
done
