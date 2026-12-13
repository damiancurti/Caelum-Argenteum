@echo off
chcp 65001 >nul
echo F7 muestra los rostros. Z acerca los ojos. F9 muestra los guanteletes gigantes. Espacio inicia o pausa el recorrido.
title Caelum Argenteum - Materiales de armas y armaduras
echo A y D cambian de arma. C muestra el conjunto equipado.
echo F2 y F3 cambian de personaje. Las flechas giran el modelo. V cambia la armadura del torso. H cambia el casco, M los guantes y B las botas.
echo T cambia el nivel, Z acerca la vista y G muestra la pieza en el suelo.
python -X utf8 "%~dp0..\validation_v5_18_15\fitting_room.py" --weapons --material-trial --output "%~dp0..\..\build\exhibicion-materiales" %*
if errorlevel 1 pause
