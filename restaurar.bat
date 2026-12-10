@echo off
rem Volta as fontes originais do Sorcery!. Feche o jogo antes.
call "%~dp0_ambiente.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel restaurar
pause
