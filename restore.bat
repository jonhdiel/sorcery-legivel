@echo off
rem Puts the original Sorcery! files back. Close the game first.
call "%~dp0_setup.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel restore
pause
