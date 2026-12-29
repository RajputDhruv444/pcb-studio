# Contributing

Use Debian 13 x86-64 with the [documented tools](WINDOWS.md) plus Chromium. From the repository root run the following in Bash.

```bash
bash scripts/setup.sh
source scripts/activate
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
bash scripts/start.sh
```

If the environment was created with uv, use `uv pip install -r requirements-dev.txt` instead of pip. In another terminal run `node tests/browser.mjs && node tests/capture.mjs`. It uses /usr/bin/chromium or CHROME and refreshes docs/workspace.png using an isolated browser profile. Use npm run build for type checking and bundling. Regenerate the original indicator with `PYTHONPATH=. /usr/bin/python3 examples/build.py` only when intentionally changing that fixture.

Submit focused changes with small redistributable fixtures, before/after DRC and clear limitations. Check real geometry and physical units. Do not commit private designs, local profiles, dependencies or binaries. See SECURITY.md for private reports.

## Desktop maintainers

Use the Windows x64 workflow on a Windows 2022 runner. desktop/tools.ps1 verifies the official release hashes, extracts KiCad 9.0.2 without its full model pack and uses the Windows Freerouting CLI. desktop/build.ps1 publishes a self-contained x64 .NET host, builds the static UI, installs compatible Python wheels in the worker directory and builds the SQLite index. desktop/check.py runs the embedded interpreter under a reduced PATH against the real CAD fixture. desktop/notices.ps1 collects notices and upstream sources. desktop/run.ps1 checks startup, Inno Setup installation, migration using a reconstructed 0.2.0 application over common runtimes and removal, portable extraction and SHA-256 manifests.

Run in a disposable Windows environment with Visual Studio build tools, .NET 8, WebView2 Evergreen, Node 24, Python for build orchestration, 7-Zip and Inno Setup 6. The Windows workflows run only for trusted development branch pushes or manual dispatch. Keep release signing and publication separate. Do not reuse integration test fixtures for client designs.

For library changes rebuild the local catalogue using `source scripts/activate && .venv/bin/python catalog.py`. The ngspice tests require libngspice0 on Debian 13. Chromium checks exercise routing, recovery, search, a frequency response, local revision restoration and BOM pricing.
