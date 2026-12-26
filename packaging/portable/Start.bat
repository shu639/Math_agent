@echo off
REM ============================================================
REM  MathModelAgent Portable Launcher (Windows)
REM
REM  Keep this file pure ASCII (no Chinese text) and keep nothing
REM  after the python call except exit+EOF. All logic lives in
REM  launcher.py.
REM ============================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "%~dp0python\python.exe" goto missing
if not exist "%~dp0launcher.py" goto missing
goto run

:missing
echo [ERROR] Portable package is incomplete.
echo         Please extract the full zip file before running Start.bat.
set /p "=Press Enter to exit . . . "
exit /b 1

:run
"%~dp0python\python.exe" "%~dp0launcher.py" %*
exit /b %errorlevel%
