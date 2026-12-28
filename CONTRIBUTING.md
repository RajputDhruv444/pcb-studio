# Contributing

Use Debian 13 x86-64 with the [documented tools](WINDOWS.md) plus Chromium. From the repository root run the following in Bash.

```bash
bash scripts/setup.sh
source scripts/activate
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
bash scripts/start.sh
```

If the environment was created with uv, use `uv pip install -r requirements-dev.txt` instead of pip. In another terminal run `node tests/browser.mjs`. It uses /usr/bin/chromium or CHROME and refreshes docs/workspace.png using an isolated browser profile. Use npm run build for type checking and bundling. Regenerate the original indicator with `PYTHONPATH=. /usr/bin/python3 examples/build.py` only when intentionally changing that fixture.

Submit focused changes with small redistributable fixtures, before/after DRC and clear limitations. Check real geometry and physical units. Do not commit private designs, local profiles, dependencies or binaries. See SECURITY.md for private reports.
