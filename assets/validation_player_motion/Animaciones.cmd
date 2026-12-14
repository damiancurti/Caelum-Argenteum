@echo off
setlocal
chcp 65001 >nul
title Caelum Argenteum - Animaciones del jugador
cd /d "%~dp0"
:inicio
cls
echo.
echo   CAELUM ARGENTEUM    /    Animaciones del jugador
echo   -------------------------------------------------------------
echo   La sesión se abre en GZDoom. Usá las teclas en esa ventana.
echo   Empieza el recorrido automático por las cuatro secciones.
echo.
echo     1    Cuerpo de los 14 personajes y poses de campaña
echo     2    Doce gestos. V cambia a la vista de las manos
echo     3    Secuencias completas en el personaje elegido
echo     4    Equipo en primera persona, con sus ciclos de muestra
echo.
echo     5    Alternar entre tu personaje y Domingo en la sección 3
echo     B    Alternar armadura
echo.
echo     A y D o RePág y AvPág    Elegir una secuencia y repetirla
echo     Espacio                  Pausar o continuar
echo     R                        Volver al recorrido automático
echo     F2 y F3                  Cambiar de personaje modular
echo     Izquierda y derecha       Girar la cámara
echo     Arriba y abajo            Avanzar o retroceder en pausa
echo     Z     Acercar o alejar         S     Cámara lenta
echo     T     Nivel del equipo         H     Ocultar los rótulos
echo.
echo   Se muestran los fotogramas existentes con tiempos de exhibición.
echo   Esta sala no carga ni modifica tus partidas.
echo.
python -X utf8 -u review.py
if errorlevel 1 echo GZDoom no terminó normalmente. Revisá el registro de la sala.
echo.
choice /c SN /m "¿Querés volver a abrir la sala? "
if errorlevel 2 exit /b 0
goto inicio
