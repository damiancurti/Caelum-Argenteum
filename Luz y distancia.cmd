@echo off
setlocal
cd /d "%~dp0"
title Caelum Argenteum - Luz y distancia
echo.
echo   CAELUM ARGENTEUM    /    LUZ Y DISTANCIA
echo   -----------------------------------------------------------------
echo   C                 Galeria, cueva, agua y exterior
echo   W / S             Alejar o acercar al objetivo de 5 a 100 m
echo   Q / E             Cambiar enemigo. B elige uno oculto y R lo revela
echo   F                 Iniciar o detener combate real. Cambia la distancia
echo   K / L             Proyectil de fuego o luz. X alterna luces dinamicas
echo   Arriba / abajo    Nivel de luz. Re Pag y Av Pag ajustan de a uno
echo   Izq. / derecha    Perspicacia. 1 a 5 elige 0, 25, 50, 75 o 100
echo   Espacio           Alternar con Perspicacia cero
echo   Z / A / T         Sin adaptacion, completa o con reloj real
echo   6                 Iniciar inmersion de dia, sin compensacion
echo   U / J             Bajar o subir en el agua
echo   7                 Sol del mediodia
echo   V / N / M         Exterior, Sol o Luna. Y alterna el aumento x8
echo   D / O / P         Fecha siguiente, media hora antes o despues
echo   G                 Avance acelerado del cielo. 0 abre el eclipse lunar
echo   I / H             Ayuda u ocultar panel. Inicio vuelve al principio
echo.
echo   Para probar la cueva a oscuras, pulsa 1 y Z. Para ver el eclipse,
echo   pulsa 0. Si estas a ciegas, R conserva al enemigo y revela su nombre.
echo.
python -B assets\validation_1161\light.py %*
if errorlevel 1 pause
