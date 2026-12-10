@echo off
rem Creates before/after comparison images in the "preview" folder, without touching the game.
call "%~dp0_setup.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel preview %*
start "" "%~dp0preview"
