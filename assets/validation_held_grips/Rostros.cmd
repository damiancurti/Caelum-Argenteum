@echo off
chcp 65001 >nul
title Caelum Argenteum - Rostros y piel
echo F4 cambia de rostro. F5 cambia el peinado. F6 cambia el tono. F2 y F3 cambian de personaje.
echo Las flechas giran el modelo. F8 muestra la escopeta. F7 vuelve a los rostros.
python -X utf8 "%~dp0..\validation_v5_18_15\fitting_room.py" --portraits --material-trial --output "%~dp0..\..\build\probador-rostros" %*
if errorlevel 1 pause
