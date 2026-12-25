@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Sala de gestos
echo.
echo    CAELUM ARGENTEUM    /    SALA DE GESTOS
echo    -----------------------------------------
echo    I        Lista de los 24 gestos en el juego
echo    A / D    Gesto anterior y siguiente
echo    B        Cruzar o abrir los brazos
echo    S / N    Asentir o negar sin soltar la pose
echo    R        Repetir       Espacio   Pausar       F   Avanzar
echo.
echo    1  Cruzar brazos    2  Solo si     3  Solo no     4  Encoger hombros
echo    5  Saludar          6  Sorpresa    7  Pensar    8  Reir
echo    9  Desesperacion    0  Enojo       H  Hablar    C  Naipes    V  Susurrar
echo    P  Indicar          M  Dar mano    L  Silencio     T  Calmar    J  Nuca
echo    K  Toser            U  Estornudar   G  Golpear mesa    O  Lanzar beso
echo    Y  Festejar      X  Aplaudir
echo.
echo    Arriba / abajo    Personaje        Izquierda / derecha    Girar
echo    Enter             Acercar          Inicio                 Vista inicial
echo.
echo    Deja abierta esta ventana mientras revisas las poses.
echo.
python -B assets\validation_1147\terminal.py %*
if errorlevel 1 pause
