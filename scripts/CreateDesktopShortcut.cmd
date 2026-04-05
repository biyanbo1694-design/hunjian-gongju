@echo off
setlocal

set "APP_DIR=%~dp0"
set "SHORTCUT_DIR=%~1"
set "NO_PAUSE=%~2"

if "%SHORTCUT_DIR%"=="" set "SHORTCUT_DIR=%USERPROFILE%\Desktop"
if not exist "%SHORTCUT_DIR%" mkdir "%SHORTCUT_DIR%"

set "TARGET="
for %%F in ("%APP_DIR%*.exe") do (
    if /I not "%%~nxF"=="ffmpeg.exe" if /I not "%%~nxF"=="ffprobe.exe" (
        set "TARGET=%%~fF"
        goto found_target
    )
)

:found_target
if "%TARGET%"=="" (
    echo App executable not found in:
    echo %APP_DIR%
    if /I not "%NO_PAUSE%"=="nopause" pause
    exit /b 1
)

set "SHORTCUT=%SHORTCUT_DIR%\Gaojie.lnk"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$shell = New-Object -ComObject WScript.Shell; " ^
  "$shortcut = $shell.CreateShortcut('%SHORTCUT%'); " ^
  "$shortcut.TargetPath = '%TARGET%'; " ^
  "$shortcut.WorkingDirectory = '%APP_DIR%'; " ^
  "$shortcut.IconLocation = '%TARGET%,0'; " ^
  "$shortcut.Description = 'Gaojie desktop launcher'; " ^
  "$shortcut.Save()"

if errorlevel 1 (
    echo Failed to create desktop shortcut.
    if /I not "%NO_PAUSE%"=="nopause" pause
    exit /b 1
)

echo Shortcut created:
echo %SHORTCUT%
if /I not "%NO_PAUSE%"=="nopause" pause
