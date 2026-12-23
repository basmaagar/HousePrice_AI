@echo off
chcp 65001 >nul
cd /d "%~dp0"
title HousePrice_AI - Atelier 9 - Docker et CI
echo Atelier 9 (suite) : image Docker, smoke test du conteneur, envoi des corrections sur GitHub.
echo Cela peut prendre 5 a 10 minutes. Ne fermez pas cette fenetre.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_atelier9_docker.ps1"
pause
