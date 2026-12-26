@echo off
cls
cd /d "%~dp0"
py -3.12 flash.py
if errorlevel 1 echo Procedura interrotta. Leggi il messaggio qui sopra.
pause
