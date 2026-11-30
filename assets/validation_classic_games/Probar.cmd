@echo off
chcp 65001 >nul
title Caelum Argenteum - Mesa de naipes
pushd "%~dp0..\.."
python "%~dp0review.py"
if errorlevel 1 pause
popd
