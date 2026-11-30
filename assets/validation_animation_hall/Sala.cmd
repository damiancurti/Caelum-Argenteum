@echo off
setlocal
title Caelum Argenteum - Sala de animaciones
chcp 65001 >nul
cd /d "%~dp0..\.."
python -X utf8 assets\validation_v5_18_22\review_atlas.py --sala %*
if errorlevel 1 pause
