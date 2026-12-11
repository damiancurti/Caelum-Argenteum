@echo off
chcp 65001 >nul
title Caelum Argenteum - Armas en mano
echo Espacio pausa o reanuda el recorrido. A y D cambian de arma. T cambia de nivel.
echo Las flechas giran al personaje. Z acerca la vista. F4 cambia el rostro.
python -X utf8 "%~dp0fitting_room.py" --weapons %*
if errorlevel 1 pause
