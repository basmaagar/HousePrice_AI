@echo off
chcp 65001 >nul
cd /d "%~dp0"
title HousePrice_AI - Atelier 9
echo Lancement de l'atelier 9 : Ruff, Pytest, evaluation de Qwen, API et Docker.
echo Cela peut prendre 10 a 20 minutes. Ne fermez pas cette fenetre.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_atelier9.ps1"
pause
