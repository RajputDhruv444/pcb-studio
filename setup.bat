@echo off
cd /d "%~dp0"
where wsl.exe >nul || goto fail
wsl.exe -d Debian -- bash scripts/setup.sh
if errorlevel 1 goto fail
echo Setup complete. Run start.bat.
exit /b 0
:fail
echo Install WSL Debian 13 and prerequisites from WINDOWS.md, then retry.
pause
exit /b 1
