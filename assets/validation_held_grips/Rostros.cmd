@echo off
chcp 65001 >nul
echo F7 muestra los rostros. Z acerca los ojos. F9 muestra los guanteletes gigantes. Espacio inicia o pausa el recorrido.
title Caelum Argenteum - Cabello y rostros
echo F5 cambia el peinado. P cambia el color del cabello. R alterna entre humanos, Caelith y goblins.
echo F4 cambia de rostro. F6 cambia el tono de piel. F2 y F3 cambian de personaje.
echo Las flechas giran el modelo. F8 muestra la escopeta. F7 vuelve a los rostros.
python -X utf8 "%~dp0..\validation_v5_18_15\fitting_room.py" --portraits --material-trial --output "%~dp0..\..\build\probador-rostros" %*
if errorlevel 1 pause
