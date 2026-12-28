@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Selene
echo.
echo   CAELUM ARGENTEUM    /    SELENE    /    SALA DE LA REINA
echo   -----------------------------------------------------------
echo   Espacio             Ataque giratorio
echo   G                   Repetir el ataque
echo   P                   Pausa
echo   F                   Avanzar un paso
echo   Enter               Escala, manto, rostro, arma, vista superior y manos
echo   Flechas izq./der.   Girar el modelo
echo   H                   Ocultar los controles
echo   Inicio              Volver a la vista inicial
echo.
echo   Se compara a Selene con una Caelith adulta de pie.
echo   La escena usa un perfil separado de tus partidas.
echo.
python -B assets\validation_1158\gallery.py %*
if errorlevel 1 pause
