# Windows with WSL 2

The launchers use **Debian 13 x86-64 under WSL** to keep KiCad and its system Python module matched. Windows Python and Windows KiCad are separate installations. Docker is optional. The batch files need a Windows checkout with a drive letter. Avoid OneDrive and network shares.

1. In PowerShell check `wsl -l -v`. Install Debian with `wsl --install -d Debian` if necessary. Open Debian and create your Linux account. Check `cat /etc/debian_version` for 13.x.
2. In Debian install the official distribution packages.

```bash
sudo apt update
sudo apt install ca-certificates curl git python3-venv kicad kicad-footprints kicad-symbols kicad-templates libseccomp2
```

3. Install Node 24 LTS with npm **inside Debian** following https://nodejs.org/en/download. For a system installation use the official Linux x64 archive and verify its signed checksums before installing to /usr/local. Check `wsl -d Debian -- bash -c "which node npm && node -v"` from PowerShell. Both commands should use Linux executables. Interactive-only shell version managers may need an explicit PATH.
4. Double-click **setup.bat** once. Setup checks tools, downloads the checksum-pinned native Freerouting CLI, creates a Python environment, installs npm packages and builds the interface. No extra JVM is needed. Run **start.bat** to launch the loopback service and open the browser. Stop with Ctrl+C. Port 8765 is left free.

If the drive mount disallows executable files or Python symlinks, clone inside Debian under ~/pcb-studio and run the two Bash scripts from there. If localhost forwarding fails, check WSL networking and port 8766. Do not expose the server on all interfaces. A Windows machine has not been used to validate these launchers.
