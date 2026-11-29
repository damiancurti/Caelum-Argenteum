@echo off
setlocal
title Caelum Argenteum - Barrios, agua y animaciones
chcp 65001 >nul
cd /d "%~dp0..\.."
python -X utf8 "%~dp0review_atlas.py" %*
if errorlevel 1 pause
