@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Vida cotidiana
echo.
echo   CAELUM ARGENTEUM    /    VIDA COTIDIANA
echo   ----------------------------------------
echo   G   Golpear la mesa        O   Lanzar un beso
echo   P   Charla al azar         H   Respuesta de un civil
echo   F   Tortas fritas - festejo y aplauso al caminar
echo   Y   Festejar               X   Aplaudir
echo   K   Pasear en pareja       J   Saludar al pasar
echo   V   Guardia                M   Mercader
echo   R   Dialogo de Ronnie      Esc Salir del dialogo
echo   T   Volver a la mesa
echo.
echo   Para revisar los 24 gestos por separado usa Sala de gestos.cmd
echo   Cierra el juego para terminar la prueba.
echo.
python -B assets\validation_1149\preview.py %*
if errorlevel 1 pause
