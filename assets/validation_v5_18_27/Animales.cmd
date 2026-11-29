@echo off
setlocal
title Caelum Argenteum - Galeria de animales
chcp 65001 >nul
cd /d "%~dp0"
python -X utf8 "%~dp0review.py" %*
if errorlevel 1 pause
