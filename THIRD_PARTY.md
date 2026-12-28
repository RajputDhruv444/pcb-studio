# Third-party notices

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
