# Windows desktop preview

**Current [development report and upgrade guidance](DELIVERY.md).** Distribution is on hold. Older preview downloads do not contain this work.

**Native integration in progress.** See the [current checkpoint](NATIVE_INTEGRATION.md) and [distribution review](REDISTRIBUTION.md). The 0.3.0 instructions and downloads below refer to the earlier preview. This branch has no approved 1.0 installer.

Use the **Windows x64** workflow on dev/pcb-studio-mvp. Select a successful run in the [Actions list](https://github.com/RajputDhruv444/pcb-studio/actions/workflows/windows.yml) and download **PCB-Studio-Setup-x64**, **PCB-Studio-Update-x64** or **PCB-Studio-Portable-x64**, plus **PCB-Studio-checksums-notices** from Artifacts while signed in. These are temporary unsigned test builds. Do not bypass SmartScreen, Defender or organizational controls. Obtain a trusted build if your system blocks it.

## 0.3.0 manual preview upgrade

1. Keep your previous installer and export the working board and each important revision. Exit Studio. Back up your project files and the closed app’s entire `%LOCALAPPDATA%\PCB Studio` folder, including Profile. Store backups outside the installation directory.
2. For a matching installed 0.2.0 preview, extract **PCB-Studio-Update-x64** and run PCB-Studio-Update-x64.exe only if you trust the build provenance. Choose the existing installation directory. No uninstall is needed. The updater checks the installed version, uninstaller and library index presence and hashes the CLI, Python executable and router against the build baseline. It reuses the CAD tree, router, installed Python dependencies and library index. These checks cannot authenticate the update or validate all dependencies.
3. Launch from the existing shortcut. Check the title for 0.3.0, confirm the recovered board, revisions and inventory, then save a separate project copy. If the update is rejected or interrupted, close Studio and repair using a trusted full installer in the same directory. For rollback use the previous full installer in a clean program directory and restore a copy of your backup with Studio closed. Preserve any newer projects separately. Automatic rollback and interrupted-update recovery are unverified. Portable users should extract a fresh portable build in a separate folder.
4. **Check for updates** requests public stable release metadata from GitHub only after confirmation. It sends no project content. Offline use needs no check. Release notes are untrusted text. No signed manifest or trusted update key is configured. There is no executable download, automatic install or restart. CI artifacts are temporary review builds, separate from public releases.

## Installation

1. Use a supported x64 Windows environment with Microsoft Edge WebView2 Evergreen installed. This system component normally ships on Windows 11. It is not included in this preview. If absent, use the official Microsoft WebView2 installer before going offline.
2. Extract the outer Actions archive into a short local path. Check SHA256SUMS.txt against PowerShell's `Get-FileHash .\PCB-Studio-Setup-x64.exe`. Hashes detect corruption. They do not authenticate the publisher.
3. Run PCB-Studio-Setup-x64.exe. Choose a per-user folder and open **PCB Studio** from the desktop or Start menu. For portable use, extract PCB-Studio-Portable-x64.zip fully and open PCB-Studio.exe. Keep the folder structure intact. Both editions store user data under the same local Windows account.
4. Open Signal bridge. In Route, select Front only and route. Confirm zero open connections. Use Save PCB to choose a local destination. The desktop host opens no HTTP port and does not start a separate browser.
5. Before updating, export important boards to a folder outside the application tree. Close the window before upgrading. Uninstall through Installed apps. Local logs and the WebView profile remain under %LOCALAPPDATA%\PCB Studio. Removing that folder deletes recovery data, inventory and revisions.

The desktop worker runs KiCad's own Python and pcbnew with local PDF dependencies. The host includes .NET and starts a worker only for requested operations. No developer installation of Python, Node.js, Java, Git, WSL or Docker is needed for the desktop target.

## Troubleshooting

- If a second window fails to appear, check for an existing instance. See %LOCALAPPDATA%\PCB Studio\studio.log for startup errors.
- If the library is missing, check that worker\libraries.sqlite and cad\share\kicad were extracted. If a tool is missing, re-extract the complete verified archive. Do not copy arbitrary DLLs into the installation.
- A failed board read may indicate a newer KiCad format, missing outline or an unsupported object. Keep the original and check it with the corresponding KiCad version.
- These instructions describe the intended desktop workflow. Check the Actions run and [status matrix](docs/STATUS.md) for test scope. Hosted runner checks cannot certify a clean consumer laptop or a physical PCB.

## Developer fallback with WSL 2

The remaining steps are for developing the HTTP version only.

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
