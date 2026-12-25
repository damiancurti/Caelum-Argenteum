@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Editor de dialogos
echo Deja esta ventana abierta mientras escribis. Al terminar, guarda y presiona Ctrl+C.
python -B dialogue_editor.py
if errorlevel 1 pause
