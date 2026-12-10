@echo off
rem Gera imagens de comparacao (antes/depois) na pasta "previa", sem mexer no jogo.
call "%~dp0_ambiente.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel previa %*
start "" "%~dp0previa"
