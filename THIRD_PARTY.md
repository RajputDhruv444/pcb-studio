# Third-party notices

**Native integration in progress.** See the [current checkpoint](NATIVE_INTEGRATION.md) and [distribution review](REDISTRIBUTION.md). The 0.3.0 instructions and downloads below refer to the earlier preview. This branch has no approved 1.0 installer.

Original PCB Studio code retains the repository MIT license. Dependencies have independent licenses. Setup obtains tools separately. No permission to relicense those tools is implied.

| Dependency | Terms and use |
| --- | --- |
| KiCad 9 and pcbnew | GPL family, see Debian /usr/share/doc/kicad/copyright. The Python worker imports GPL bindings. Review GPL source and notice obligations for any combined distribution. |
| KiCad libraries | CC BY-SA 4.0 with the [KiCad design exception](https://www.kicad.org/libraries/license/). The example embeds upstream footprints. Standalone libraries retain their terms. |
| [Freerouting](https://github.com/freerouting/freerouting/tree/v2.6.0) | GPL-3.0, invoked as an external program. Keep license and corresponding source obligations when redistributing binaries. |
| React, React DOM, Three.js, Vite, Prettier and associated type packages | MIT. Retain copyright and license notices in distributions. |
| TypeScript and Playwright | Apache-2.0, build and browser tests |
| FastAPI, pytest | MIT |
| Uvicorn, HTTPX, ReportLab, pypdf | BSD family |
| PyMuPDF | AGPL-3.0 or commercial, development PDF measurements only |
| libseccomp | LGPL-2.1 family, system library |

Inspect installed package metadata and all transitive notices before shipping a bundled installer. This repository does not supply one.

## Windows engineering preview

This unsigned review build uses the official KiCad 9.0.2 Windows installation payload (without the optional 3D pack), including its CPython interpreter, wxPython, native libraries and KiCad libraries. See the shipped notices, https://www.kicad.org/about/licenses/ and https://www.kicad.org/libraries/license/. The main GPL sources are supplied beside the packages as KiCad-9.0.2-source.tar.gz and Freerouting-v2.6.0-source.tar.gz. The packaging scripts are in the PCB Studio source archive. Upstream build projects include https://gitlab.com/kicad/packaging/kicad-win-builder and https://github.com/freerouting/freerouting/tree/v2.6.0. The Freerouting native image needs no separate Java installation. ngspice is an optional shared library under its upstream mixed free software licenses. See https://ngspice.sourceforge.io/ for sources and notices.

The host is built with .NET 8 (MIT, see https://github.com/dotnet/runtime) and uses Microsoft's WebView2 SDK under the Microsoft WebView2 license. Windows provides the Evergreen WebView2 runtime. The installer uses Inno Setup under its own license. ReportLab and pypdf are BSD licensed, Pillow uses the HPND license. Other Python wheel notices are retained with their dist-info records. This review package is unsigned. Recheck all binary dependency licenses and corresponding sources before any public release or downstream repackaging.

### Firmware Lab

[AVR8js 0.21.2](https://github.com/wokwi/avr8js) is MIT licensed. The desktop notice collector includes its license. The repository examples in firmware/lab.c are compiled for ATmega328P using Debian gcc-avr 14.2 and avr-libc. See [AVR libc notices](firmware/avr-libc-notices.txt), including BSD terms, and the [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html). Verify linked objects and exception applicability before distribution. Rebuild with bash firmware/build.sh. The AVR toolchain and Icarus Verilog are development tools and are not shipped.

### Development and milling tools

Pyclipper 1.3.0.post6 uses MIT terms for the Python wrapper and Boost Software License 1.0 for Clipper. Retain both sets of notices and verify the wheel contents before conveyance. The Debian development script installs SHA-256 pinned upstream Debian packages for Yosys, avr-libc, binutils-avr and gcc-avr locally. These executables are outside the Windows payload. Studio provides no hosted compiler service. Compilation is restricted to trusted local lessons.

## Development toolchains

The Debian lab provisions Yosys, AVR GCC and supporting packages via scripts/lab-tools.sh. scripts/xtensa-tools.sh pins the official [Espressif QEMU](https://github.com/espressif/qemu) and [Xtensa toolchain](https://github.com/espressif/crosstool-NG) archives by SHA-256. These tools are external to the Windows payload. Before redistributing them, inventory each included binary, runtime and ROM, preserve notices and satisfy applicable source obligations. Toolchain licenses do not automatically cover bundled firmware or ROM images.
