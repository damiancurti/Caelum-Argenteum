@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Vida cotidiana
echo.
echo   CAELUM ARGENTEUM    /    VIDA COTIDIANA
echo   ----------------------------------------
echo   1   Truco                 2   Chinchon
echo   3   Escoba de 15          4   Casita robada
echo   B   Acelerar hasta el resultado de la partida
echo   N   Siguiente muestra de clima, lugar, precios o noticias
echo       Las muestras son ejemplos privados y no cambian la partida.
echo.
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
