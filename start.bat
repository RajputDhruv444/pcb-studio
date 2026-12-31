@echo off
cd /d "%~dp0"
start "" /b powershell.exe -NoProfile -Command "1..30 | ForEach-Object {try {if ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8766/).Content.Contains('PCB Studio')) { Start-Process http://127.0.0.1:8766/; exit }} catch {}; Start-Sleep 1}"
wsl.exe -d Debian -- bash scripts/start.sh
if errorlevel 1 (
 echo Check WSL Debian, run setup.bat and check that port 8766 is free.
 pause
 exit /b 1
)
