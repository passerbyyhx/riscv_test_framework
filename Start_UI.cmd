@echo off
setlocal
cd /d "%~dp0"
echo Starting the RISC-V Test Framework console. Please wait...
echo Locating Python...
where py >nul 2>&1
if errorlevel 1 (
    python -u launch_ui.py --background %*
) else (
    py -3 -u launch_ui.py --background %*
)
set "status=%errorlevel%"
if not "%status%"=="0" (
    echo.
    echo The console could not start. Review the error above.
)
echo This startup window will close in 3 seconds.
timeout /t 3 /nobreak >nul
exit /b %status%
