@echo off
setlocal
title Caelum Argenteum
pushd "%~dp0" || exit /b 1
if exist "Caelum Argenteum.exe" goto ready
echo Preparando el lanzador de Caelum Argenteum...
set "COMPILER=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%COMPILER%" goto unsupported
"%COMPILER%" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /win32icon:"Juego\Caelum Argenteum.ico" /out:"Caelum Argenteum.exe" /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll "Herramientas\Updates.cs" "Herramientas\LauncherWindow.cs" "Herramientas\CaelumLauncher.cs" "Herramientas\Runtime.cs"
if errorlevel 1 goto failed
:ready
start "" "Caelum Argenteum.exe" %*
popd
exit /b 0
:unsupported
echo Se requiere Windows de 64 bits con .NET Framework 4.8.
:failed
echo Extrae el ZIP completo en una carpeta con permiso de escritura y vuelve a intentarlo.
pause
popd
exit /b 1
