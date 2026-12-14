@echo off
chcp 65001 >nul
title Caelum Argenteum - Acabados del equipo
echo X alterna entre el original y la propuesta. Z acerca la pieza. T cambia el nivel.
echo A y D cambian de arma, E de escudo, H de casco, V de coraza, M de guantes y B de botas.
echo C cambia entre el conjunto y la pieza sola. Las flechas giran la vista. F2 y F3 cambian de personaje.
python -X utf8 "%~dp0..\validation_v5_18_15\fitting_room.py" --equipment-trial --output "%~dp0..\..\build\probador-1050" %*
if errorlevel 1 pause
