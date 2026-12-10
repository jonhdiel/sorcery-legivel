@echo off
rem Cria o ambiente Python na primeira vez. Usado pelos outros .bat.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto :eof
echo Preparando o ambiente Python (so na primeira vez)...
py -m venv .venv || (echo Nao achei o Python. Instale em https://www.python.org/downloads/ & exit /b 1)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || exit /b 1
