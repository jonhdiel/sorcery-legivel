@echo off
rem Instala as fontes legiveis no Sorcery!. Feche o jogo antes.
rem Opcoes extras podem ser passadas, por exemplo:  instalar.bat --tamanho 115 --peso 3
call "%~dp0_ambiente.bat" || (pause & exit /b 1)
cd /d "%~dp0"
".venv\Scripts\python.exe" -m sorcery_legivel instalar %*
pause
