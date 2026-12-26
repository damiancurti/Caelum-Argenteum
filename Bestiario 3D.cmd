@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Bestiario 3D
echo.
echo   CAELUM ARGENTEUM    /    BESTIARIO 3D    /    58 FICHAS
echo   --------------------------------------------------------
echo   Arriba y abajo     Ficha anterior o siguiente
echo   Re Pag y Av Pag    Retroceder o avanzar diez fichas
echo   Izq. y derecha     Girar el modelo
echo   T                  Iniciar o detener el giro continuo
echo   Enter              Cuerpo, parte alta, centro, pies, lejos
echo   Espacio            Reposo, marcha o ataque
echo   P                  Probar la pipa y repetir el gesto
echo   B                  Comparar siete parejas de personajes
echo   A                  Alternar ropa y armaduras en las parejas
echo   S                  Probar el gesto sentados
echo   M                  Ir al Mikilo
echo   V                  Alternar el Mikilo nuevo y el anterior
echo   H                  Mostrar u ocultar la ficha
echo   R                  Restablecer la vista
echo.
echo   La sala adapta la escala de cada figura al encuadre.
echo   Los efectos de combate se ven en la partida.
echo   Podes anotar el numero de ficha y el detalle que cambiarias.
echo   Para volver a una ficha, por ejemplo, "Bestiario 3D.cmd" 27
echo.
python -B assets\validation_1153\gallery.py %*
if errorlevel 1 pause
