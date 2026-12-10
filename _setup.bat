@echo off
rem Creates the Python environment the first time. Used by the other .bat files.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto :eof
echo Setting up the Python environment (first time only)...
py -m venv .venv || (echo Python not found. Install it from https://www.python.org/downloads/ & exit /b 1)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || exit /b 1
