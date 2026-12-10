@echo off
rem Installs the legible fonts in Sorcery!. Close the game first.
rem Extra options can be passed, for example:  install.bat --size 115 --weight 3
call "%~dp0_setup.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel install %*
pause
