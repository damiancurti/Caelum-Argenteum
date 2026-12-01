@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
title Caelum Argenteum - Taller de modelos y sprites
python assets\validation_model_sprites\review.py %*
if errorlevel 1 pause
